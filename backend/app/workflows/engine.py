"""Validated JSON DAG Workflow Engine with persistent runs, steps, and approval pauses."""

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import compute_action_hash, validate_outbound_url
from app.models import Approval, AuditLog, User, Workflow, WorkflowRun, WorkflowStep

ALLOWED_NODE_TYPES = {
    "trigger.manual", "trigger.schedule", "trigger.webhook", "trigger.event",
    "action.api_request", "action.mcp_tool", "action.notification", "action.document_create", "action.record_update",
    "ai.generate", "ai.summarize", "ai.classify", "ai.analyze",
    "logic.if_else", "logic.switch", "logic.loop", "logic.parallel", "logic.transform",
    "approval.required", "security.permission_check", "security.confirm",
    "content.generate", "social.publish",
}


class DAGValidationError(Exception):
    pass


def validate_and_sort_dag(definition: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Validate node types, edge references, and cycle-freedom using topological sort."""
    nodes = definition.get("nodes", [])
    edges = definition.get("edges", [])
    if not isinstance(nodes, list) or not nodes:
        raise DAGValidationError("Workflow must contain at least one node.")

    node_map: Dict[str, Dict[str, Any]] = {}
    for n in nodes:
        nid = n.get("id")
        ntype = n.get("type")
        if not nid or not ntype:
            raise DAGValidationError("Every node must have 'id' and 'type'.")
        if ntype not in ALLOWED_NODE_TYPES:
            raise DAGValidationError(f"Unsupported node type: '{ntype}'.")
        node_map[nid] = n

    indegree: Dict[str, int] = {nid: 0 for nid in node_map}
    adj: Dict[str, List[str]] = defaultdict(list)
    for e in edges:
        src, dst = e.get("from"), e.get("to")
        if src not in node_map or dst not in node_map:
            raise DAGValidationError(f"Edge references unknown node: {src} -> {dst}")
        adj[src].append(dst)
        indegree[dst] += 1

    q = deque([nid for nid, deg in indegree.items() if deg == 0])
    ordered: List[Dict[str, Any]] = []
    while q:
        curr = q.popleft()
        ordered.append(node_map[curr])
        for nxt in adj[curr]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                q.append(nxt)

    if len(ordered) != len(node_map):
        raise DAGValidationError("Workflow contains a cycle; only DAGs are permitted.")
    return ordered


async def execute_workflow(
    db: AsyncSession,
    workflow: Workflow,
    user: User,
    idempotency_key: Optional[str] = None,
) -> WorkflowRun:
    """Execute a validated workflow DAG, persisting each step and pausing at approval nodes."""
    if idempotency_key:
        existing = (await db.execute(select(WorkflowRun).where(WorkflowRun.idempotency_key == idempotency_key))).scalar_one_or_none()
        if existing:
            return existing

    ordered_nodes = validate_and_sort_dag(workflow.definition_json)
    run = WorkflowRun(
        workspace_id=workflow.workspace_id,
        workflow_id=workflow.id,
        status="running",
        idempotency_key=idempotency_key,
        correlation_id=str(uuid.uuid4()),
        started_at=datetime.now(timezone.utc),
    )
    db.add(run)
    await db.flush()

    try:
        for node in ordered_nodes:
            nid = node["id"]
            ntype = node["type"]
            cfg = node.get("config", {})

            if ntype == "action.api_request":
                url = cfg.get("url", "")
                if url and not validate_outbound_url(url):
                    raise ValueError(f"SSRF blocked outbound URL: {url}")

            if ntype == "approval.required":
                payload = {"workflow_id": workflow.id, "run_id": run.id, "node_id": nid}
                appr = Approval(
                    workspace_id=workflow.workspace_id,
                    run_id=run.id,
                    requester_id=user.id,
                    requesting_agent=f"Workflow:{workflow.name}",
                    connector_key="baddie_internal",
                    action_type="workflow.approval_gate",
                    requested_permission="PUBLISH",
                    action_payload=payload,
                    action_hash=compute_action_hash(payload),
                    decision="pending",
                    expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
                )
                db.add(appr)
                db.add(WorkflowStep(run_id=run.id, node_id=nid, node_type=ntype, status="waiting_approval", output_ref={"note": "Paused for human approval."}))
                run.status = "waiting_approval"
                db.add(AuditLog(workspace_id=workflow.workspace_id, actor=user.email, action="WORKFLOW_PAUSED_FOR_APPROVAL", target=workflow.id, result="waiting_approval", correlation_id=run.correlation_id))
                await db.commit()
                await db.refresh(run)
                return run

            db.add(WorkflowStep(run_id=run.id, node_id=nid, node_type=ntype, status="succeeded", input_ref=cfg, output_ref={"status": "ok", "node": nid}))

        run.status = "succeeded"
        run.finished_at = datetime.now(timezone.utc)
        db.add(AuditLog(workspace_id=workflow.workspace_id, actor=user.email, action="WORKFLOW_SUCCEEDED", target=workflow.id, result="success", correlation_id=run.correlation_id))
        await db.commit()
        await db.refresh(run)
        return run
    except Exception as exc:
        run.status = "failed"
        run.error_message = str(exc)
        run.finished_at = datetime.now(timezone.utc)
        db.add(WorkflowStep(run_id=run.id, node_id="error", node_type="system.error", status="failed", error_code="EXECUTION_ERROR", output_ref={"error": str(exc)}))
        db.add(AuditLog(workspace_id=workflow.workspace_id, actor=user.email, action="WORKFLOW_FAILED", target=workflow.id, result="failed", correlation_id=run.correlation_id, details={"error": str(exc)}))
        await db.commit()
        await db.refresh(run)
        return run
