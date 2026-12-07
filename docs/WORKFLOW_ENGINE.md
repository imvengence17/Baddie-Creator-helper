# BADDIE — Workflow DAG Engine

Workflows are stored as versioned JSON Directed Acyclic Graphs (DAGs):
- **Validation**: `WorkflowEngine.validate_dag()` verifies cycle-freedom (topological sort), valid node IDs, and registered node types before saving or running.
- **Node Categories**:
  - Triggers: `trigger.manual`, `trigger.schedule`, `trigger.webhook`, `trigger.event`
  - Actions: `action.api_request`, `action.mcp_tool`, `action.notification`, `action.document_create`, `action.record_update`
  - AI: `ai.generate`, `ai.summarize`, `ai.classify`, `ai.analyze`
  - Logic: `logic.if_else`, `logic.switch`, `logic.loop`, `logic.parallel`, `logic.transform`
  - Security: `approval.required`, `security.permission_check`, `security.confirm`
- **Execution**: Runs persist `WorkflowRun` and per-node `WorkflowStep` records. Any `approval.required` node pauses the run in `waiting_approval` until an authorized user approves or rejects in the Approval Centre.
