import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Copy, Play, Plug, RefreshCw, Search, Server, ShieldCheck, Trash2 } from 'lucide-react';
import { apiFetch } from '../services/api';
import { Badge, Banner, Button, Card, EmptyState, Skeleton } from '../components/common/UI';

export const OverviewPage: React.FC<{ workspaceId: string; onNavigate: (p: any) => void }> = ({ workspaceId, onNavigate }) => {
  const { data, isLoading, error } = useQuery({
    queryKey: ['dashboard', workspaceId],
    queryFn: () => apiFetch<any>(`/api/v1/dashboard?workspace_id=${workspaceId}`),
    enabled: Boolean(workspaceId),
  });

  if (isLoading) return <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">{[1, 2, 3, 4].map((i) => <Skeleton key={i} />)}</div>;
  if (error) return <Banner type="error" message={(error as Error).message} />;

  const c = data?.counts || {};
  const stats = [
    { label: 'Total Integrations', val: c.total_integrations ?? 0 },
    { label: 'Active Connections', val: c.active_connections ?? 0 },
    { label: 'Connected AI Clients', val: c.connected_ai_clients ?? 0 },
    { label: 'Active MCP Servers', val: c.active_mcp_servers ?? 0 },
    { label: 'Active Workflows', val: c.active_workflows ?? 0 },
    { label: 'Successful Executions', val: c.successful_executions ?? 0 },
    { label: 'Failed Executions', val: c.failed_executions ?? 0 },
    { label: 'Pending Approvals', val: c.pending_approvals ?? 0 },
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((s) => (
          <Card key={s.label}>
            <div className="text-xs text-zinc-400">{s.label}</div>
            <div className="text-2xl font-bold mt-1.5">{s.val}</div>
          </Card>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold">MCP Server Health</h2>
            <Button size="sm" variant="secondary" onClick={() => onNavigate('mcp')}>Open MCP Manager</Button>
          </div>
          <div className="space-y-2.5">
            {(data?.mcp_servers || []).map((srv: any) => (
              <div key={srv.id} className="p-3 rounded-lg border border-[var(--border-subtle)] flex items-center justify-between">
                <div>
                  <div className="text-xs font-semibold">{srv.name}</div>
                  <div className="text-[11px] text-zinc-400">{srv.transport} · {srv.endpoint_or_command}</div>
                </div>
                <Badge label={srv.status} tone={srv.enabled ? 'success' : 'default'} />
              </div>
            ))}
          </div>
        </Card>

        <Card>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold">Recent Activity & Audit Feed</h2>
            <Button size="sm" variant="secondary" onClick={() => onNavigate('approvals')}>
              <ShieldCheck className="h-3.5 w-3.5" /> Approvals ({c.pending_approvals ?? 0})
            </Button>
          </div>
          <div className="space-y-2">
            {(data?.recent_activity || []).map((a: any) => (
              <div key={a.id} className="text-xs p-2.5 rounded-lg border border-[var(--border-subtle)] flex items-center justify-between">
                <div>
                  <span className="font-semibold text-[#A78BFA]">{a.action}</span>
                  <span className="text-zinc-400"> · {a.target}</span>
                </div>
                <Badge label={a.result} tone={a.result === 'success' ? 'success' : a.result === 'denied' ? 'danger' : 'warning'} />
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
};

export const ConnectPage: React.FC<{ workspaceId: string }> = ({ workspaceId }) => {
  const qc = useQueryClient();
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('all');
  const [msg, setMsg] = useState<string | null>(null);

  const { data: integrations = [] } = useQuery({
    queryKey: ['integrations'],
    queryFn: () => apiFetch<any[]>('/api/v1/integrations'),
  });
  const { data: connections = [] } = useQuery({
    queryKey: ['connections', workspaceId],
    queryFn: () => apiFetch<any[]>(`/api/v1/connections?workspace_id=${workspaceId}`),
    enabled: Boolean(workspaceId),
  });

  const connect = async (providerKey: string, simulated: boolean) => {
    setMsg(null);
    await apiFetch('/api/v1/connections', {
      method: 'POST',
      body: JSON.stringify({ workspace_id: workspaceId, provider_key: providerKey, use_simulated: simulated }),
    });
    qc.invalidateQueries({ queryKey: ['connections', workspaceId] });
    qc.invalidateQueries({ queryKey: ['dashboard', workspaceId] });
    setMsg(`Connected '${providerKey}' in ${simulated ? 'Simulated' : 'Live'} mode.`);
  };

  const testConn = async (id: string) => {
    const res = await apiFetch<any>(`/api/v1/connections/${id}/test`, { method: 'POST' });
    setMsg(`Health check: ${res.status} — ${res.detail}`);
  };

  const disconnect = async (id: string) => {
    await apiFetch(`/api/v1/connections/${id}`, { method: 'DELETE' });
    qc.invalidateQueries({ queryKey: ['connections', workspaceId] });
  };

  const filtered = integrations.filter((i) => {
    const matchCat = category === 'all' || i.category === category;
    const matchQ = i.name.toLowerCase().includes(search.toLowerCase()) || i.description.toLowerCase().includes(search.toLowerCase());
    return matchCat && matchQ;
  });

  return (
    <div className="space-y-6">
      {msg && <Banner type="info" message={msg} />}
      <div className="flex flex-wrap gap-3 items-center justify-between">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="h-4 w-4 text-zinc-400 absolute left-3 top-2.5" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search connectors (GitHub, Drive, YouTube, Antigravity...)"
            className="baddie-input w-full pl-9 pr-3 py-2 text-sm"
          />
        </div>
        <div className="flex flex-wrap gap-1.5">
          {['all', 'ai', 'developer', 'productivity', 'social', 'communication', 'storage'].map((cat) => (
            <button
              key={cat}
              onClick={() => setCategory(cat)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium capitalize cursor-pointer ${
                category === cat ? 'bg-[#8B5CF6] text-white' : 'border border-[var(--border-subtle)] text-zinc-400'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filtered.map((integ) => {
          const activeConn = connections.find((c) => c.provider_key === integ.provider_key);
          return (
            <Card key={integ.id} className="flex flex-col justify-between space-y-4">
              <div>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Plug className="h-4 w-4 text-[#A78BFA]" />
                    <h3 className="text-sm font-semibold">{integ.name}</h3>
                  </div>
                  <Badge
                    label={activeConn ? (activeConn.is_simulated ? 'simulated' : activeConn.status) : 'disconnected'}
                    tone={activeConn ? (activeConn.is_simulated ? 'warning' : 'success') : 'default'}
                  />
                </div>
                <p className="text-xs text-zinc-400 mt-2">{integ.description}</p>
                <div className="text-[11px] text-zinc-500 mt-2">
                  Scopes: {(integ.required_scopes || []).join(', ') || 'None'}
                </div>
              </div>

              <div className="flex flex-wrap gap-2">
                {!activeConn ? (
                  <>
                    <Button size="sm" onClick={() => connect(integ.provider_key, integ.auth_type !== 'internal')}>
                      {integ.auth_type === 'internal' ? 'Connect' : 'Connect (Simulated Dev)'}
                    </Button>
                  </>
                ) : (
                  <>
                    <Button size="sm" variant="secondary" onClick={() => testConn(activeConn.id)}>
                      <RefreshCw className="h-3.5 w-3.5" /> Test
                    </Button>
                    <Button size="sm" variant="danger" onClick={() => disconnect(activeConn.id)}>
                      Disconnect
                    </Button>
                  </>
                )}
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
};

export const MCPManagerPage: React.FC<{ workspaceId: string }> = ({ workspaceId }) => {
  const qc = useQueryClient();
  const [clientType, setClientType] = useState('antigravity');
  const [transport, setTransport] = useState<'streamable_http' | 'stdio'>('streamable_http');
  const [srvName, setSrvName] = useState('');
  const [srvCmd, setSrvCmd] = useState('');
  const [toolOut, setToolOut] = useState<string | null>(null);

  const { data: servers = [] } = useQuery({
    queryKey: ['mcp-servers', workspaceId],
    queryFn: () => apiFetch<any[]>(`/api/v1/mcp/servers?workspace_id=${workspaceId}`),
    enabled: Boolean(workspaceId),
  });
  const { data: tools = [] } = useQuery({
    queryKey: ['mcp-tools', workspaceId],
    queryFn: () => apiFetch<any[]>(`/api/v1/mcp/tools?workspace_id=${workspaceId}`),
    enabled: Boolean(workspaceId),
  });
  const { data: cfg } = useQuery({
    queryKey: ['mcp-config', workspaceId, clientType, transport],
    queryFn: () => apiFetch<any>(`/api/v1/mcp/config/${clientType}?workspace_id=${workspaceId}&transport=${transport}`),
    enabled: Boolean(workspaceId),
  });

  const addServer = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch('/api/v1/mcp/servers', {
      method: 'POST',
      body: JSON.stringify({ workspace_id: workspaceId, name: srvName, transport: 'stdio', endpoint_or_command: srvCmd }),
    });
    setSrvName('');
    setSrvCmd('');
    qc.invalidateQueries({ queryKey: ['mcp-servers', workspaceId] });
  };

  const invokeTool = async (toolName: string) => {
    try {
      const res = await apiFetch<any>('/api/v1/mcp/tools/call', {
        method: 'POST',
        body: JSON.stringify({ workspace_id: workspaceId, tool_name: toolName, arguments: { workspace_id: workspaceId } }),
      });
      setToolOut(JSON.stringify(res, null, 2));
    } catch (err) {
      setToolOut(`Blocked / Error: ${(err as Error).message}`);
    }
  };

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold">Client Configuration Generator</h2>
            <div className="flex gap-2">
              <select value={clientType} onChange={(e) => setClientType(e.target.value)} className="baddie-input px-2.5 py-1 text-xs">
                <option value="antigravity">Google Antigravity</option>
                <option value="claude">Claude Desktop</option>
                <option value="cursor">Cursor IDE</option>
                <option value="gemini">Gemini CLI</option>
              </select>
              <select value={transport} onChange={(e) => setTransport(e.target.value as any)} className="baddie-input px-2.5 py-1 text-xs">
                <option value="streamable_http">Streamable HTTP</option>
                <option value="stdio">Local stdio</option>
              </select>
            </div>
          </div>
          {cfg && (
            <>
              <div className="text-xs text-zinc-400">
                Config path: <code className="text-[#C084FC]">{cfg.profile?.config_path}</code>
              </div>
              <pre className="p-3 rounded-lg bg-[#09090F] text-xs text-zinc-200 overflow-x-auto border border-[#29263A]">
                {JSON.stringify(cfg.config, null, 2)}
              </pre>
              <Button size="sm" variant="secondary" onClick={() => navigator.clipboard?.writeText(JSON.stringify(cfg.config, null, 2))}>
                <Copy className="h-3.5 w-3.5" /> Copy Config Template
              </Button>
            </>
          )}
        </Card>

        <Card className="space-y-4">
          <h2 className="text-sm font-semibold">Registered MCP Servers</h2>
          <form onSubmit={addServer} className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <input required value={srvName} onChange={(e) => setSrvName(e.target.value)} placeholder="Server name" className="baddie-input px-2.5 py-1.5 text-xs" />
            <input required value={srvCmd} onChange={(e) => setSrvCmd(e.target.value)} placeholder="Command or URL" className="baddie-input px-2.5 py-1.5 text-xs" />
            <Button size="sm" type="submit"><Server className="h-3.5 w-3.5" /> Register</Button>
          </form>
          <div className="space-y-2 max-h-56 overflow-y-auto">
            {servers.map((s) => (
              <div key={s.id} className="p-2.5 rounded-lg border border-[var(--border-subtle)] flex items-center justify-between text-xs">
                <div>
                  <div className="font-semibold">{s.name}</div>
                  <div className="text-zinc-400">{s.transport} · {s.endpoint_or_command}</div>
                </div>
                <Badge label={s.status} tone="success" />
              </div>
            ))}
          </div>
        </Card>
      </div>

      <Card className="space-y-4">
        <h2 className="text-sm font-semibold">Discovered MCP Tools ({tools.length})</h2>
        {toolOut && <pre className="p-3 rounded-lg bg-[#09090F] text-xs text-emerald-300 overflow-x-auto border border-[#29263A]">{toolOut}</pre>}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {tools.map((t) => (
            <div key={t.id} className="p-3 rounded-lg border border-[var(--border-subtle)] space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-mono font-semibold text-[#A78BFA] truncate">{t.tool_name}</span>
                <Badge label={t.risk_class} tone={t.risk_class === 'READ' ? 'success' : 'warning'} />
              </div>
              <p className="text-xs text-zinc-400">{t.description}</p>
              <Button size="sm" variant="secondary" onClick={() => invokeTool(t.tool_name)}>
                <Play className="h-3 w-3" /> Test Tool
              </Button>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
};
