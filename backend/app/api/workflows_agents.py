"""Workflows and Agent Hub endpoints (/api/v1)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.runtime import AGENT_TEMPLATES, run_agent
from app.api.deps import get_current_user, require_workspace_member
from app.core.database import get_db
from app.models import Agent, User, Workflow, WorkflowRun, WorkflowStep
from app.schemas.v1 import AgentCreate, AgentExecuteRequest, WorkflowCreate, WorkflowRunRequest
from app.workflows.engine import DAGValidationError, execute_workflow, validate_and_sort_dag

workflows_router = APIRouter(prefix="/api/v1/workflows", tags=["workflows"])
runs_router = APIRouter(prefix="/api/v1/workflow-runs", tags=["workflow-runs"])
agents_router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


@workflows_router.get("")
async def list_workflows(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(workspace_id, current_user, db)
    return list((await db.execute(select(Workflow).where(Workflow.workspace_id == workspace_id).order_by(Workflow.created_at.desc()))).scalars().all())


@workflows_router.post("", status_code=status.HTTP_201_CREATED)
async def create_workflow(
    payload: WorkflowCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(payload.workspace_id, current_user, db, allowed_roles=("owner", "admin", "builder"))
    try:
        validate_and_sort_dag(payload.definition_json)
    except DAGValidationError as exc:
        raise HTTPException(status_code=400, detail={"code": "INVALID_DAG", "message": str(exc)})

    wf = Workflow(**payload.model_dump())
    db.add(wf)
    await db.commit()
    await db.refresh(wf)
    return wf


@workflows_router.post("/{workflow_id}/validate")
async def validate_workflow(
    workflow_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    wf = (await db.execute(select(Workflow).where(Workflow.id == workflow_id))).scalar_one_or_none()
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found.")
    await require_workspace_member(wf.workspace_id, current_user, db)
    try:
        ordered = validate_and_sort_dag(wf.definition_json)
        return {"valid": True, "execution_order": [n["id"] for n in ordered]}
    except DAGValidationError as exc:
        return {"valid": False, "error": str(exc)}


@workflows_router.post("/{workflow_id}/run")
async def start_workflow_run(
    workflow_id: str,
    payload: WorkflowRunRequest = WorkflowRunRequest(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    wf = (await db.execute(select(Workflow).where(Workflow.id == workflow_id))).scalar_one_or_none()
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found.")
    await require_workspace_member(wf.workspace_id, current_user, db, allowed_roles=("owner", "admin", "builder", "operator"))
    run = await execute_workflow(db=db, workflow=wf, user=current_user, idempotency_key=payload.idempotency_key)
    steps = (await db.execute(select(WorkflowStep).where(WorkflowStep.run_id == run.id))).scalars().all()
    return {"run": run, "steps": list(steps)}


@runs_router.get("")
async def list_workflow_runs(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(workspace_id, current_user, db)
    runs = (await db.execute(select(WorkflowRun).where(WorkflowRun.workspace_id == workspace_id).order_by(WorkflowRun.created_at.desc()).limit(30))).scalars().all()
    out = []
    for r in runs:
        steps = list((await db.execute(select(WorkflowStep).where(WorkflowStep.run_id == r.id))).scalars().all())
        out.append({"run": r, "steps": steps})
    return out


@runs_router.post("/{run_id}/cancel")
async def cancel_workflow_run(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    run = (await db.execute(select(WorkflowRun).where(WorkflowRun.id == run_id))).scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Workflow run not found.")
    await require_workspace_member(run.workspace_id, current_user, db, allowed_roles=("owner", "admin", "operator"))
    run.status = "cancelled"
    await db.commit()
    return run


@agents_router.get("/templates")
async def get_agent_templates(current_user: User = Depends(get_current_user)):
    return {"templates": AGENT_TEMPLATES}


@agents_router.get("")
async def list_agents(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(workspace_id, current_user, db)
    return list((await db.execute(select(Agent).where(Agent.workspace_id == workspace_id).order_by(Agent.created_at.desc()))).scalars().all())


@agents_router.post("", status_code=status.HTTP_201_CREATED)
async def create_agent(
    payload: AgentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_workspace_member(payload.workspace_id, current_user, db, allowed_roles=("owner", "admin", "builder"))
    agent = Agent(**payload.model_dump())
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    return agent


@agents_router.post("/{agent_id}/execute")
async def execute_agent(
    agent_id: str,
    payload: AgentExecuteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    agent = (await db.execute(select(Agent).where(Agent.id == agent_id))).scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found.")
    await require_workspace_member(agent.workspace_id, current_user, db)
    return await run_agent(db=db, agent=agent, user=current_user, prompt=payload.prompt)
