import React from 'react';
import { AlertCircle, CheckCircle2, Info, Loader2 } from 'lucide-react';

export const Card: React.FC<{ children: React.ReactNode; className?: string }> = ({ children, className = '' }) => (
  <div className={`baddie-card p-5 shadow-sm ${className}`}>{children}</div>
);

export const Button: React.FC<
  React.ButtonHTMLAttributes<HTMLButtonElement> & {
    variant?: 'primary' | 'secondary' | 'danger' | 'ghost';
    size?: 'sm' | 'md';
    loading?: boolean;
  }
> = ({ variant = 'primary', size = 'md', loading, children, className = '', disabled, ...props }) => {
  const styles = {
    primary: 'bg-[#8B5CF6] hover:bg-[#7C3AED] text-white shadow-sm',
    secondary: 'bg-zinc-800/80 hover:bg-zinc-700 text-zinc-100 border border-[#29263A]',
    danger: 'bg-[#EF4444] hover:bg-red-600 text-white',
    ghost: 'hover:bg-zinc-800/40 text-zinc-400 hover:text-zinc-100',
  }[variant];
  const sz = size === 'sm' ? 'px-3 py-1.5 text-xs' : 'px-4 py-2 text-sm';
  return (
    <button
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center gap-2 rounded-lg font-medium transition disabled:opacity-50 cursor-pointer ${sz} ${styles} ${className}`}
      {...props}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" />}
      {children}
    </button>
  );
};

export const Badge: React.FC<{ label: string; tone?: 'default' | 'success' | 'warning' | 'danger' | 'purple' }> = ({
  label,
  tone = 'default',
}) => {
  const cls = {
    default: 'bg-zinc-800/80 text-zinc-300 border-zinc-700',
    success: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
    warning: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
    danger: 'bg-red-500/15 text-red-400 border-red-500/30',
    purple: 'bg-violet-500/15 text-violet-300 border-violet-500/30',
  }[tone];
  return <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${cls}`}>{label}</span>;
};

export const Banner: React.FC<{ type: 'info' | 'error' | 'success'; message: string }> = ({ type, message }) => {
  const map = {
    info: { icon: Info, cls: 'bg-violet-500/10 border-violet-500/30 text-violet-300' },
    error: { icon: AlertCircle, cls: 'bg-red-500/10 border-red-500/30 text-red-300' },
    success: { icon: CheckCircle2, cls: 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300' },
  }[type];
  const Icon = map.icon;
  return (
    <div className={`flex items-start gap-2.5 rounded-xl border p-3.5 text-sm ${map.cls}`}>
      <Icon className="h-4 w-4 shrink-0 mt-0.5" />
      <span>{message}</span>
    </div>
  );
};

export const Skeleton: React.FC<{ className?: string }> = ({ className = 'h-24 w-full' }) => (
  <div className={`animate-pulse rounded-xl bg-zinc-800/50 ${className}`} />
);

export const EmptyState: React.FC<{ title: string; description: string; action?: React.ReactNode }> = ({
  title,
  description,
  action,
}) => (
  <Card className="text-center py-12">
    <p className="text-base font-semibold">{title}</p>
    <p className="text-sm text-zinc-400 mt-1.5 max-w-md mx-auto">{description}</p>
    {action && <div className="mt-5">{action}</div>}
  </Card>
);
