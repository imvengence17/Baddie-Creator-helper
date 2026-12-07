import React, { useState } from 'react';
import {
  Activity,
  BookOpen,
  Bot,
  Cpu,
  GitBranch,
  HelpCircle,
  History,
  KeyRound,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Plug,
  Settings,
  Shield,
  ShieldCheck,
  Sun,
  X,
} from 'lucide-react';

export type NavPage =
  | 'overview'
  | 'connect'
  | 'mcp'
  | 'workflows'
  | 'agents'
  | 'approvals'
  | 'history'
  | 'monitoring'
  | 'api-webhooks'
  | 'docs'
  | 'settings'
  | 'security'
  | 'help';

const NAV_GROUPS: Array<{
  title: string;
  items: Array<{ id: NavPage; label: string; icon: React.ComponentType<{ className?: string }> }>;
}> = [
  {
    title: 'MAIN',
    items: [
      { id: 'overview', label: 'Overview', icon: LayoutDashboard },
      { id: 'connect', label: 'Connect', icon: Plug },
      { id: 'mcp', label: 'MCP Manager', icon: Cpu },
      { id: 'workflows', label: 'Workflow Studio', icon: GitBranch },
      { id: 'agents', label: 'Agent Hub', icon: Bot },
    ],
  },
  {
    title: 'MANAGEMENT',
    items: [
      { id: 'approvals', label: 'Approvals', icon: ShieldCheck },
      { id: 'history', label: 'Execution History', icon: History },
      { id: 'monitoring', label: 'Monitoring', icon: Activity },
      { id: 'api-webhooks', label: 'API & Webhooks', icon: KeyRound },
    ],
  },
  {
    title: 'SYSTEM',
    items: [
      { id: 'docs', label: 'Documentation', icon: BookOpen },
      { id: 'settings', label: 'Settings', icon: Settings },
      { id: 'security', label: 'Security', icon: Shield },
      { id: 'help', label: 'Help & Support', icon: HelpCircle },
    ],
  },
];

interface AppLayoutProps {
  user: { email: string; full_name: string };
  workspaces: Array<{ id: string; name: string }>;
  activeWorkspaceId: string;
  onSelectWorkspace: (id: string) => void;
  activePage: NavPage;
  onNavigate: (p: NavPage) => void;
  theme: 'dark' | 'light';
  onToggleTheme: () => void;
  onLogout: () => void;
  children: React.ReactNode;
}

export const AppLayout: React.FC<AppLayoutProps> = ({
  user,
  workspaces,
  activeWorkspaceId,
  onSelectWorkspace,
  activePage,
  onNavigate,
  theme,
  onToggleTheme,
  onLogout,
  children,
}) => {
  const [mobileOpen, setMobileOpen] = useState(false);

  const sidebar = (
    <div className="baddie-sidebar flex h-full w-64 flex-col">
      <div className="flex items-center justify-between px-5 py-4 border-b border-[var(--border-subtle)]">
        <div className="flex items-center gap-2.5">
          <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-[#8B5CF6] to-[#C084FC] flex items-center justify-center text-white font-bold text-sm">
            B
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight">BADDIE</div>
            <div className="text-[11px] text-zinc-400">MCP & Automation</div>
          </div>
        </div>
        <button className="lg:hidden text-zinc-400" onClick={() => setMobileOpen(false)}>
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="px-4 py-3 border-b border-[var(--border-subtle)]">
        <label className="block text-[10px] font-semibold uppercase tracking-wider text-zinc-400 mb-1.5">
          Workspace
        </label>
        <select
          value={activeWorkspaceId}
          onChange={(e) => onSelectWorkspace(e.target.value)}
          className="baddie-input w-full px-2.5 py-1.5 text-xs"
        >
          {workspaces.map((w) => (
            <option key={w.id} value={w.id}>
              {w.name}
            </option>
          ))}
        </select>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-5">
        {NAV_GROUPS.map((grp) => (
          <div key={grp.title}>
            <div className="px-3 mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-zinc-500">
              {grp.title}
            </div>
            <div className="space-y-0.5">
              {grp.items.map((item) => {
                const Icon = item.icon;
                const active = activePage === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => {
                      onNavigate(item.id);
                      setMobileOpen(false);
                    }}
                    className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium transition cursor-pointer ${
                      active
                        ? 'bg-[#8B5CF6]/15 text-[#A78BFA] border border-[#8B5CF6]/30'
                        : 'text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800/40'
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                    <span>{item.label}</span>
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      <div className="p-3 border-t border-[var(--border-subtle)] flex items-center justify-between gap-2">
        <div className="min-w-0">
          <div className="text-xs font-medium truncate">{user.full_name}</div>
          <div className="text-[11px] text-zinc-400 truncate">{user.email}</div>
        </div>
        <button onClick={onLogout} title="Sign out" className="p-2 rounded-lg text-zinc-400 hover:text-red-400 cursor-pointer">
          <LogOut className="h-4 w-4" />
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex">
      <div className="hidden lg:block shrink-0">{sidebar}</div>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-black/70" onClick={() => setMobileOpen(false)} />
          <div className="relative z-10">{sidebar}</div>
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 border-b border-[var(--border-subtle)] px-4 lg:px-8 flex items-center justify-between sticky top-0 z-30 backdrop-blur bg-[var(--bg-app)]/85">
          <div className="flex items-center gap-3">
            <button onClick={() => setMobileOpen(true)} className="lg:hidden p-1.5 rounded-lg text-zinc-400">
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="text-sm font-semibold">
              {NAV_GROUPS.flatMap((g) => g.items).find((i) => i.id === activePage)?.label}
            </h1>
          </div>
          <button
            onClick={onToggleTheme}
            className="p-2 rounded-lg border border-[var(--border-subtle)] text-zinc-400 hover:text-[#A78BFA] transition cursor-pointer"
            title="Toggle Dark / Light Theme"
          >
            {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </header>

        <main className="flex-1 p-4 lg:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};
