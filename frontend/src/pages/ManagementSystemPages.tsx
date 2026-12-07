import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, KeyRound, Plus, Shield, Trash2, Webhook as WebhookIcon, XCircle } from 'lucide-react';
import { apiFetch } from '../services/api';
import { Badge, Banner, Button, Card, EmptyState } from '../components/common/UI';

export const ApprovalsPage: React.FC<{ workspaceId: string }> = ({ workspaceId }) => {
  const qc = useQueryClient();
  const [reason, setReason] = useState('');
  const { data: approvals = [] } = useQuery({
    queryKey: ['approvals', workspaceId],
    queryFn: () => apiFetch<any[]>(`/api/v1/approvals?workspace_id=${workspaceId}`),
    enabled: Boolean(workspaceId),
  });

  const decide = async (id: string, decision: 'approved' | 'rejected') => {
    await apiFetch(`/api/v1/approvals/${id}/decision`, {
      method: 'POST',
      body: JSON.stringify({ decision, reason }),
    });
    setReason('');
    qc.invalidateQueries({ queryKey: ['approvals', workspaceId] });
    qc.invalidateQueries({ queryKey: ['dashboard', workspaceId] });
  };

  return approvals.length === 0 ? (
    <EmptyState title="No approval requests" description="Sensitive actions (WRITE, PUBLISH, DELETE) or approval nodes in workflows appear here for explicit authorization." />
  ) : (
    <div className="space-y-4">
      {approvals.map((a) => (
        <Card key={a.id} className="space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-sm font-semibold">{a.action_type} · {a.connector_key}</div>
              <div className="text-xs text-zinc-400">
                Requester: {a.requesting_agent || a.requester_id} · Permission: {a.requested_permission} · {new Date(a.created_at).toLocaleString()}
              </div>
            </div>
            <Badge label={a.decision} tone={a.decision === 'approved' || a.decision === 'used' ? 'success' : a.decision === 'rejected' ? 'danger' : 'warning'} />
          </div>
          <pre className="p-2.5 rounded-lg bg-[#09090F] text-xs text-zinc-300 border border-[#29263A] overflow-x-auto">
            {JSON.stringify(a.action_payload, null, 2)}
          </pre>
          {a.decision === 'pending' && (
            <div className="flex flex-wrap gap-2 items-center">
              <input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Optional decision note" className="baddie-input px-3 py-1.5 text-xs flex-1 min-w-[180px]" />
              <Button size="sm" onClick={() => decide(a.id, 'approved')}><CheckCircle2 className="h-3.5 w-3.5" /> Approve</Button>
              <Button size="sm" variant="danger" onClick={() => decide(a.id, 'rejected')}><XCircle className="h-3.5 w-3.5" /> Reject</Button>
            </div>
          )}
        </Card>
      ))}
    </div>
  );
};

export const ExecutionHistoryPage: React.FC<{ workspaceId: string }> = ({ workspaceId }) => {
  const { data: runs = [] } = useQuery({
    queryKey: ['workflow-runs', workspaceId],
    queryFn: () => apiFetch<any[]>(`/api/v1/workflow-runs?workspace_id=${workspaceId}`),
    enabled: Boolean(workspaceId),
  });

  return runs.length === 0 ? (
    <EmptyState title="No workflow executions yet" description="Run a workflow in Workflow Studio to inspect step-by-step execution logs." />
  ) : (
    <div className="space-y-4">
      {runs.map(({ run, steps }) => (
        <Card key={run.id} className="space-y-2.5">
          <div className="flex items-center justify-between">
            <div className="text-sm font-semibold">Run {run.id.slice(0, 8)} · Correlation {run.correlation_id.slice(0, 8)}</div>
            <Badge label={run.status} tone={run.status === 'succeeded' ? 'success' : run.status === 'failed' ? 'danger' : 'warning'} />
          </div>
          <div className="space-y-1.5">
            {steps.map((s: any) => (
              <div key={s.id} className="text-xs flex items-center justify-between p-2 rounded bg-zinc-900/50">
                <span>{s.node_id} ({s.node_type})</span>
                <Badge label={s.status} tone={s.status === 'succeeded' ? 'success' : 'warning'} />
              </div>
            ))}
          </div>
        </Card>
      ))}
    </div>
  );
};

export const MonitoringPage: React.FC<{ workspaceId: string }> = ({ workspaceId }) => {
  const { data: health } = useQuery({
    queryKey: ['health'],
    queryFn: () => apiFetch<any>('/api/v1/monitoring/health'),
  });
  const { data: audits = [] } = useQuery({
    queryKey: ['audit-logs', workspaceId],
    queryFn: () => apiFetch<any[]>(`/api/v1/audit-logs?workspace_id=${workspaceId}`),
    enabled: Boolean(workspaceId),
  });

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {Object.entries(health || {}).map(([k, v]) => (
          <Card key={k}>
            <div className="text-xs uppercase text-zinc-400">{k}</div>
            <div className="text-sm font-semibold text-emerald-400 mt-1">{String(v)}</div>
          </Card>
        ))}
      </div>
      <Card>
        <h2 className="text-sm font-semibold mb-3">Audit Logs ({audits.length})</h2>
        <div className="space-y-2 max-h-96 overflow-y-auto">
          {audits.map((a) => (
            <div key={a.id} className="text-xs p-2.5 rounded-lg border border-[var(--border-subtle)] flex items-center justify-between">
              <div>
                <span className="font-semibold text-[#A78BFA]">{a.action}</span>
                <span className="text-zinc-400"> · {a.actor} → {a.target}</span>
              </div>
              <Badge label={a.result} tone={a.result === 'success' ? 'success' : a.result === 'denied' ? 'danger' : 'warning'} />
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
};

export const APIWebhooksPage: React.FC<{ workspaceId: string }> = ({ workspaceId }) => {
  const qc = useQueryClient();
  const [keyName, setKeyName] = useState('');
  const [createdSecret, setCreatedSecret] = useState<string | null>(null);
  const [endpoint, setEndpoint] = useState('');

  const { data: keys = [] } = useQuery({
    queryKey: ['api-keys', workspaceId],
    queryFn: () => apiFetch<any[]>(`/api/v1/api-keys?workspace_id=${workspaceId}`),
    enabled: Boolean(workspaceId),
  });
  const { data: webhooks = [] } = useQuery({
    queryKey: ['webhooks', workspaceId],
    queryFn: () => apiFetch<any[]>(`/api/v1/webhooks?workspace_id=${workspaceId}`),
    enabled: Boolean(workspaceId),
  });

  const createKey = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiFetch<any>('/api/v1/api-keys', {
      method: 'POST',
      body: JSON.stringify({ workspace_id: workspaceId, name: keyName }),
    });
    setCreatedSecret(res.plaintext_key_once);
    setKeyName('');
    qc.invalidateQueries({ queryKey: ['api-keys', workspaceId] });
  };

  const revokeKey = async (id: string) => {
    await apiFetch(`/api/v1/api-keys/${id}`, { method: 'DELETE' });
    qc.invalidateQueries({ queryKey: ['api-keys', workspaceId] });
  };

  const addWebhook = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch('/api/v1/webhooks', {
      method: 'POST',
      body: JSON.stringify({ workspace_id: workspaceId, endpoint }),
    });
    setEndpoint('');
    qc.invalidateQueries({ queryKey: ['webhooks', workspaceId] });
  };

  return (
    <div className="space-y-6">
      {createdSecret && (
        <Banner type="success" message={`Copy this API key now (shown once only): ${createdSecret}`} />
      )}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="space-y-4">
          <h2 className="text-sm font-semibold">Workspace API Keys (Hashed at Rest)</h2>
          <form onSubmit={createKey} className="flex gap-2">
            <input required value={keyName} onChange={(e) => setKeyName(e.target.value)} placeholder="Key label (e.g., Antigravity)" className="baddie-input flex-1 px-3 py-1.5 text-xs" />
            <Button size="sm" type="submit"><KeyRound className="h-3.5 w-3.5" /> Generate</Button>
          </form>
          <div className="space-y-2">
            {keys.map((k) => (
              <div key={k.id} className="p-2.5 rounded-lg border border-[var(--border-subtle)] flex items-center justify-between text-xs">
                <div>
                  <div className="font-medium">{k.name}</div>
                  <div className="text-zinc-400 font-mono">{k.key_prefix}...</div>
                </div>
                <Button size="sm" variant="danger" onClick={() => revokeKey(k.id)}><Trash2 className="h-3.5 w-3.5" /></Button>
              </div>
            ))}
          </div>
        </Card>

        <Card className="space-y-4">
          <h2 className="text-sm font-semibold">Signed Webhooks (SSRF-Protected)</h2>
          <form onSubmit={addWebhook} className="flex gap-2">
            <input required value={endpoint} onChange={(e) => setEndpoint(e.target.value)} placeholder="https://example.com/webhook" className="baddie-input flex-1 px-3 py-1.5 text-xs" />
            <Button size="sm" type="submit"><Plus className="h-3.5 w-3.5" /> Add</Button>
          </form>
          <div className="space-y-2">
            {webhooks.map((w) => (
              <div key={w.id} className="p-2.5 rounded-lg border border-[var(--border-subtle)] flex items-center justify-between text-xs">
                <div className="flex items-center gap-2 truncate">
                  <WebhookIcon className="h-3.5 w-3.5 text-[#A78BFA]" />
                  <span className="truncate">{w.endpoint}</span>
                </div>
                <Badge label={w.status} tone="success" />
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
};

export const SettingsPage: React.FC<{
  user: any;
  theme: 'dark' | 'light';
  onToggleTheme: () => void;
  onWorkspaceCreated: () => void;
}> = ({ user, theme, onToggleTheme, onWorkspaceCreated }) => {
  const [wsName, setWsName] = useState('');
  const createWs = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch('/api/v1/workspaces', { method: 'POST', body: JSON.stringify({ name: wsName }) });
    setWsName('');
    onWorkspaceCreated();
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <Card className="space-y-3">
        <h2 className="text-sm font-semibold">Profile & Appearance</h2>
        <div className="text-xs text-zinc-400">Signed in as <strong className="text-zinc-200">{user.full_name}</strong> ({user.email})</div>
        <Button size="sm" variant="secondary" onClick={onToggleTheme}>
          Switch to {theme === 'dark' ? 'Light' : 'Dark'} Mode
        </Button>
      </Card>
      <Card className="space-y-3">
        <h2 className="text-sm font-semibold">Create New Workspace</h2>
        <form onSubmit={createWs} className="flex gap-2">
          <input required value={wsName} onChange={(e) => setWsName(e.target.value)} placeholder="Workspace name" className="baddie-input flex-1 px-3 py-2 text-sm" />
          <Button type="submit">Create Workspace</Button>
        </form>
      </Card>
    </div>
  );
};

export const SystemInfoPage: React.FC<{ section: 'docs' | 'security' | 'help' }> = ({ section }) => (
  <Card className="max-w-3xl space-y-3">
    <div className="flex items-center gap-2">
      <Shield className="h-4 w-4 text-[#A78BFA]" />
      <h2 className="text-sm font-semibold capitalize">{section === 'docs' ? 'Documentation' : section === 'security' ? 'Security Posture' : 'Help & Support'}</h2>
    </div>
    {section === 'docs' && (
      <p className="text-xs text-zinc-400 leading-relaxed">
        OpenAPI documentation is served at <code>/docs</code> on the FastAPI backend. Full guides for MCP setup, Google Antigravity, Connector Development, and the Workflow Engine are located in the repository&apos;s <code>docs/</code> folder.
      </p>
    )}
    {section === 'security' && (
      <p className="text-xs text-zinc-400 leading-relaxed">
        Secrets are encrypted at rest with Fernet, API keys are SHA-256 hashed, outbound webhooks/HTTP requests enforce SSRF blocking, and all WRITE/PUBLISH/DELETE MCP tools require single-use payload-hashed approvals.
      </p>
    )}
    {section === 'help' && (
      <p className="text-xs text-zinc-400 leading-relaxed">
        To connect Google Antigravity, open <strong>MCP Manager</strong>, select <strong>Google Antigravity</strong>, and paste the generated <code>mcpServers</code> configuration into <code>~/.gemini/antigravity/mcp_config.json</code>.
      </p>
    )}
  </Card>
);
