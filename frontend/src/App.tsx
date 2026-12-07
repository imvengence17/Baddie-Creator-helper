import React, { useEffect, useState } from 'react';
import { AppLayout, NavPage } from './layouts/AppLayout';
import { AuthPage } from './pages/AuthPage';
import { ConnectPage, MCPManagerPage, OverviewPage } from './pages/MainPages';
import { AgentHubPage, WorkflowStudioPage } from './pages/WorkflowAgentPages';
import {
  APIWebhooksPage,
  ApprovalsPage,
  ExecutionHistoryPage,
  MonitoringPage,
  SettingsPage,
  SystemInfoPage,
} from './pages/ManagementSystemPages';
import { apiFetch, getToken, setToken } from './services/api';

export function App() {
  const [user, setUser] = useState<any>(null);
  const [workspaces, setWorkspaces] = useState<Array<{ id: string; name: string }>>([]);
  const [activeWorkspaceId, setActiveWorkspaceId] = useState('');
  const [activePage, setActivePage] = useState<NavPage>('overview');
  const [checking, setChecking] = useState(true);
  const [theme, setTheme] = useState<'dark' | 'light'>(() => (localStorage.getItem('baddie_theme') as 'dark' | 'light') || 'dark');

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark');
    localStorage.setItem('baddie_theme', theme);
  }, [theme]);

  const loadSession = async () => {
    try {
      const me = await apiFetch<any>('/api/v1/auth/me');
      setUser(me);
      const ws = await apiFetch<Array<{ id: string; name: string }>>('/api/v1/workspaces');
      setWorkspaces(ws);
      if (ws.length > 0 && !activeWorkspaceId) {
        setActiveWorkspaceId(ws[0].id);
      }
    } catch {
      setToken(null);
      setUser(null);
    } finally {
      setChecking(false);
    }
  };

  useEffect(() => {
    if (getToken()) loadSession();
    else setChecking(false);
  }, []);

  if (checking) return <div className="min-h-screen flex items-center justify-center text-sm text-zinc-400">Loading BADDIE...</div>;
  if (!user) return <AuthPage onAuth={loadSession} />;

  return (
    <AppLayout
      user={user}
      workspaces={workspaces}
      activeWorkspaceId={activeWorkspaceId}
      onSelectWorkspace={setActiveWorkspaceId}
      activePage={activePage}
      onNavigate={setActivePage}
      theme={theme}
      onToggleTheme={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
      onLogout={() => {
        setToken(null);
        setUser(null);
      }}
    >
      {activePage === 'overview' && <OverviewPage workspaceId={activeWorkspaceId} onNavigate={setActivePage} />}
      {activePage === 'connect' && <ConnectPage workspaceId={activeWorkspaceId} />}
      {activePage === 'mcp' && <MCPManagerPage workspaceId={activeWorkspaceId} />}
      {activePage === 'workflows' && <WorkflowStudioPage workspaceId={activeWorkspaceId} />}
      {activePage === 'agents' && <AgentHubPage workspaceId={activeWorkspaceId} />}
      {activePage === 'approvals' && <ApprovalsPage workspaceId={activeWorkspaceId} />}
      {activePage === 'history' && <ExecutionHistoryPage workspaceId={activeWorkspaceId} />}
      {activePage === 'monitoring' && <MonitoringPage workspaceId={activeWorkspaceId} />}
      {activePage === 'api-webhooks' && <APIWebhooksPage workspaceId={activeWorkspaceId} />}
      {activePage === 'settings' && (
        <SettingsPage
          user={user}
          theme={theme}
          onToggleTheme={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
          onWorkspaceCreated={loadSession}
        />
      )}
      {(activePage === 'docs' || activePage === 'security' || activePage === 'help') && (
        <SystemInfoPage section={activePage} />
      )}
    </AppLayout>
  );
}

export default App;
