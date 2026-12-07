import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Background, Controls, MiniMap, ReactFlow, addEdge, useEdgesState, useNodesState } from '@xyflow/react';
import { Bot, Play, Plus, Save } from 'lucide-react';
import { apiFetch } from '../services/api';
import { Badge, Banner, Button, Card } from '../components/common/UI';

const INITIAL_NODES = [
  { id: 'trigger', position: { x: 40, y: 80 }, data: { label: 'Trigger: Manual', nodeType: 'trigger.manual' } },
  { id: 'draft', position: { x: 260, y: 80 }, data: { label: 'AI: Generate Draft', nodeType: 'ai.generate' } },
  { id: 'approval', position: { x: 490, y: 80 }, data: { label: 'Security: Approval Gate', nodeType: 'approval.required' } },
  { id: 'publish', position: { x: 730, y: 80 }, data: { label: 'Action: Social Publish', nodeType: 'social.publish' } },
];

const INITIAL_EDGES = [
  { id: 'e1', source: 'trigger', target: 'draft' },
  { id: 'e2', source: 'draft', target: 'approval' },
  { id: 'e3', source: 'approval', target: 'publish' },
];

export const WorkflowStudioPage: React.FC<{ workspaceId: string }> = ({ workspaceId }) => {
  const qc = useQueryClient();
  const [nodes, setNodes, onNodesChange] = useNodesState(INITIAL_NODES);
  const [edges, setEdges, onEdgesChange] = useEdgesState(INITIAL_EDGES);
  const [name, setName] = useState('Approved Publishing Pipeline');
  const [msg, setMsg] = useState<string | null>(null);

  const { data: workflows = [] } = useQuery({
    queryKey: ['workflows', workspaceId],
    queryFn: () => apiFetch<any[]>(`/api/v1/workflows?workspace_id=${workspaceId}`),
    enabled: Boolean(workspaceId),
  });

  const addNode = (nodeType: string, label: string) => {
    const id = `n_${Date.now()}`;
    setNodes((nds) => [...nds, { id, position: { x: 140 + nds.length * 40, y: 180 }, data: { label, nodeType } }]);
  };

  const saveWorkflow = async () => {
    setMsg(null);
    const definition_json = {
      version: 1,
      nodes: nodes.map((n) => ({ id: n.id, type: (n.data as any).nodeType || 'action.mcp_tool', config: {} })),
      edges: edges.map((e) => ({ from: e.source, to: e.target })),
    };
    await apiFetch('/api/v1/workflows', {
      method: 'POST',
      body: JSON.stringify({ workspace_id: workspaceId, name, definition_json }),
    });
    qc.invalidateQueries({ queryKey: ['workflows', workspaceId] });
    setMsg(`Saved validated DAG workflow "${name}".`);
  };

  const runWorkflow = async (id: string) => {
    const res = await apiFetch<any>(`/api/v1/workflows/${id}/run`, { method: 'POST', body: JSON.stringify({}) });
    qc.invalidateQueries({ queryKey: ['dashboard', workspaceId] });
    setMsg(`Workflow run '${res.run.id.slice(0, 8)}' status: ${res.run.status}`);
  };

  return (
    <div className="space-y-6">
      {msg && <Banner type="info" message={msg} />}
      <Card className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <input value={name} onChange={(e) => setName(e.target.value)} className="baddie-input px-3 py-1.5 text-sm font-medium w-72" />
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant="secondary" onClick={() => addNode('ai.summarize', 'AI: Summarize')}><Plus className="h-3.5 w-3.5" /> AI Node</Button>
            <Button size="sm" variant="secondary" onClick={() => addNode('action.mcp_tool', 'Action: MCP Tool')}><Plus className="h-3.5 w-3.5" /> MCP Node</Button>
            <Button size="sm" variant="secondary" onClick={() => addNode('approval.required', 'Security: Approval')}><Plus className="h-3.5 w-3.5" /> Approval Node</Button>
            <Button size="sm" onClick={saveWorkflow}><Save className="h-3.5 w-3.5" /> Save DAG</Button>
          </div>
        </div>

        <div className="h-[360px] rounded-xl overflow-hidden border border-[var(--border-subtle)] bg-[#09090F]">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={(params) => setEdges((eds) => addEdge(params, eds))}
            fitView
          >
            <Background />
            <Controls />
            <MiniMap />
          </ReactFlow>
        </div>
      </Card>

      <Card>
        <h2 className="text-sm font-semibold mb-3">Saved Workflows ({workflows.length})</h2>
        <div className="space-y-2.5">
          {workflows.map((wf) => (
            <div key={wf.id} className="p-3 rounded-lg border border-[var(--border-subtle)] flex items-center justify-between">
              <div>
                <div className="text-sm font-medium">{wf.name}</div>
                <div className="text-xs text-zinc-400">v{wf.version} · {wf.definition_json?.nodes?.length || 0} nodes</div>
              </div>
              <Button size="sm" onClick={() => runWorkflow(wf.id)}><Play className="h-3.5 w-3.5" /> Run</Button>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
};

export const AgentHubPage: React.FC<{ workspaceId: string }> = ({ workspaceId }) => {
  const qc = useQueryClient();
  const [name, setName] = useState('');
  const [instructions, setInstructions] = useState('');
  const [allowlist, setAllowlist] = useState('baddie_get_status,baddie_list_connections');
  const [execOut, setExecOut] = useState<string | null>(null);

  const { data: templatesData } = useQuery({
    queryKey: ['agent-templates'],
    queryFn: () => apiFetch<{ templates: any[] }>('/api/v1/agents/templates'),
  });
  const { data: agents = [] } = useQuery({
    queryKey: ['agents', workspaceId],
    queryFn: () => apiFetch<any[]>(`/api/v1/agents?workspace_id=${workspaceId}`),
    enabled: Boolean(workspaceId),
  });

  const createAgent = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch('/api/v1/agents', {
      method: 'POST',
      body: JSON.stringify({
        workspace_id: workspaceId,
        name,
        instructions,
        tool_allowlist: allowlist.split(',').map((s) => s.trim()).filter(Boolean),
      }),
    });
    setName('');
    setInstructions('');
    qc.invalidateQueries({ queryKey: ['agents', workspaceId] });
  };

  const applyTemplate = (tpl: any) => {
    setName(tpl.name);
    setInstructions(tpl.instructions);
    setAllowlist((tpl.tool_allowlist || []).join(','));
  };

  const execute = async (id: string) => {
    const res = await apiFetch<any>(`/api/v1/agents/${id}/execute`, {
      method: 'POST',
      body: JSON.stringify({ prompt: 'Inspect workspace status and summarize.' }),
    });
    setExecOut(JSON.stringify(res, null, 2));
  };

  return (
    <div className="space-y-6">
      <Card className="space-y-4">
        <h2 className="text-sm font-semibold">Create Task-Specific Agent</h2>
        <div className="flex flex-wrap gap-2">
          {(templatesData?.templates || []).map((t) => (
            <button key={t.template_type} onClick={() => applyTemplate(t)} className="text-xs px-2.5 py-1 rounded-full border border-[var(--border-subtle)] hover:border-[#8B5CF6] cursor-pointer">
              Template: {t.name}
            </button>
          ))}
        </div>
        <form onSubmit={createAgent} className="space-y-3">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <input required value={name} onChange={(e) => setName(e.target.value)} placeholder="Agent name" className="baddie-input px-3 py-2 text-sm" />
            <input value={allowlist} onChange={(e) => setAllowlist(e.target.value)} placeholder="Comma-separated tool allowlist" className="baddie-input px-3 py-2 text-sm" />
          </div>
          <textarea rows={2} value={instructions} onChange={(e) => setInstructions(e.target.value)} placeholder="Agent instructions..." className="baddie-input w-full p-3 text-sm" />
          <Button type="submit"><Bot className="h-4 w-4" /> Create Agent</Button>
        </form>
      </Card>

      {execOut && <pre className="p-4 rounded-xl bg-[#09090F] text-xs text-emerald-300 border border-[#29263A] overflow-x-auto">{execOut}</pre>}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {agents.map((a) => (
          <Card key={a.id} className="space-y-2.5">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold">{a.name}</h3>
              <Badge label={a.provider} tone="purple" />
            </div>
            <p className="text-xs text-zinc-400">{a.instructions || 'No custom instructions'}</p>
            <div className="text-[11px] text-zinc-500">Allowlist: {(a.tool_allowlist || []).join(', ')}</div>
            <Button size="sm" variant="secondary" onClick={() => execute(a.id)}>
              <Play className="h-3.5 w-3.5" /> Execute Agent
            </Button>
          </Card>
        ))}
      </div>
    </div>
  );
};
