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
  const [modalInteg, setModalInteg] = useState<any | null>(null);
  const [accountHandle, setAccountHandle] = useState('');
  const [apiKeyInput, setApiKeyInput] = useState('');
  const [oauthSetupInfo, setOauthSetupInfo] = useState<string | null>(null);

  const { data: integrations = [] } = useQuery({
    queryKey: ['integrations'],
    queryFn: () => apiFetch<any[]>('/api/v1/integrations'),
  });
  const { data: connections = [] } = useQuery({
    queryKey: ['connections', workspaceId],
    queryFn: () => apiFetch<any[]>(`/api/v1/connections?workspace_id=${workspaceId}`),
    enabled: Boolean(workspaceId),
  });

  const quickConnectHandle = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!modalInteg || !accountHandle.trim()) return;
    setMsg(null);
    await apiFetch('/api/v1/connections', {
      method: 'POST',
      body: JSON.stringify({
        workspace_id: workspaceId,
        provider_key: modalInteg.provider_key,
        display_name: `${modalInteg.name} (${accountHandle.trim()})`,
        credentials: { account_handle: accountHandle.trim() },
        use_simulated: true,
      }),
    });
    setAccountHandle('');
    setModalInteg(null);
    qc.invalidateQueries({ queryKey: ['connections', workspaceId] });
    qc.invalidateQueries({ queryKey: ['dashboard', workspaceId] });
    setMsg(`Linked ${modalInteg.name} (${accountHandle.trim()}) for drafts & workflows. Live publishing requires OAuth.`);
  };

  const connectSimulated = async (providerKey: string) => {
    setMsg(null);
    await apiFetch('/api/v1/connections', {
      method: 'POST',
      body: JSON.stringify({ workspace_id: workspaceId, provider_key: providerKey, use_simulated: true }),
    });
    qc.invalidateQueries({ queryKey: ['connections', workspaceId] });
    qc.invalidateQueries({ queryKey: ['dashboard', workspaceId] });
    setModalInteg(null);
    setMsg(`Connected '${providerKey}' in Simulated Dev Mode (external publishing disabled).`);
  };

  const connectWithKey = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!modalInteg || !apiKeyInput.trim()) return;
    setMsg(null);
    await apiFetch('/api/v1/connections', {
      method: 'POST',
      body: JSON.stringify({
        workspace_id: workspaceId,
        provider_key: modalInteg.provider_key,
        credentials: { api_key: apiKeyInput.trim() },
        use_simulated: false,
      }),
    });
    setApiKeyInput('');
    setModalInteg(null);
    qc.invalidateQueries({ queryKey: ['connections', workspaceId] });
    qc.invalidateQueries({ queryKey: ['dashboard', workspaceId] });
    setMsg(`Connected '${modalInteg.name}' with encrypted credentials.`);
  };

  const startOAuth = async (providerKey: string) => {
    setOauthSetupInfo(null);
    try {
      const res = await apiFetch<any>(`/api/v1/oauth/${providerKey}/authorize?workspace_id=${workspaceId}`);
      if (res.configured && res.authorization_url) {
        window.location.href = res.authorization_url;
      } else {
        setOauthSetupInfo(res.message || 'OAuth client credentials are not yet configured in backend/.env.');
      }
    } catch (err) {
      setOauthSetupInfo((err as Error).message);
    }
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

      {modalInteg && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
          <Card className="w-full max-w-lg space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-semibold">Connect {modalInteg.name}</h3>
              <button onClick={() => { setModalInteg(null); setOauthSetupInfo(null); }} className="text-xs text-zinc-400 hover:text-white cursor-pointer">Close</button>
            </div>
            <p className="text-xs text-zinc-400">{modalInteg.description}</p>

            <form onSubmit={quickConnectHandle} className="p-3.5 rounded-xl border border-[#8B5CF6]/40 bg-[#09090F] space-y-2.5">
              <div className="text-xs font-semibold text-[#A78BFA]">Quick Connect (No Developer App Needed)</div>
              <p className="text-[11px] text-zinc-400">
                Enter your {modalInteg.name} username/handle or channel name to link it immediately for drafts, niche analysis, and workflows.
              </p>
              <div className="flex gap-2">
                <input
                  required
                  value={accountHandle}
                  onChange={(e) => setAccountHandle(e.target.value)}
                  placeholder={`e.g. @your_${modalInteg.provider_key}_handle`}
                  className="baddie-input flex-1 px-3 py-2 text-xs"
                />
                <Button size="sm" type="submit">Link Account</Button>
              </div>
            </form>

            {modalInteg.auth_type === 'oauth2' && (
              <div className="p-3.5 rounded-xl border border-[#29263A] bg-[#09090F] space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold">Official OAuth 2.0 (For Live Publishing)</span>
                  <Button size="sm" variant="secondary" onClick={() => startOAuth(modalInteg.provider_key)}>
                    Continue with {modalInteg.name}
                  </Button>
                </div>
                {oauthSetupInfo && <Banner type="info" message={oauthSetupInfo} />}
              </div>
            )}

            <form onSubmit={connectWithKey} className="p-3.5 rounded-xl border border-[#29263A] bg-[#09090F] space-y-2">
              <div className="text-xs font-semibold">Or Paste API Key / Access Token</div>
              <div className="flex gap-2">
                <input
                  type="password"
                  required
                  value={apiKeyInput}
                  onChange={(e) => setApiKeyInput(e.target.value)}
                  placeholder={`Paste ${modalInteg.name} API key or token...`}
                  className="baddie-input flex-1 px-3 py-2 text-xs"
                />
                <Button size="sm" type="submit" variant="secondary">Save Key</Button>
              </div>
            </form>
          </Card>
        </div>
      )}

      <div className="flex flex-wrap gap-3 items-center justify-between">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="h-4 w-4 text-zinc-400 absolute left-3 top-2.5" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search connectors (GitHub, YouTube, Instagram, OpenAI, Gemini, Tavily...)"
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
                  <Button
                    size="sm"
                    onClick={() => {
                      if (integ.auth_type === 'internal') connectSimulated(integ.provider_key);
                      else { setOauthSetupInfo(null); setModalInteg(integ); }
                    }}
                  >
                    Connect
                  </Button>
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
