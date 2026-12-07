import React, { useState } from 'react';
import { apiFetch, setToken } from '../services/api';
import { Banner, Button, Card } from '../components/common/UI';

export const AuthPage: React.FC<{ onAuth: () => void }> = ({ onAuth }) => {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === 'register') {
        await apiFetch('/api/v1/auth/register', {
          method: 'POST',
          body: JSON.stringify({ email, full_name: fullName, password }),
        });
      }
      const res = await apiFetch<{ access_token: string }>('/api/v1/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      });
      setToken(res.access_token);
      onAuth();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <Card className="w-full max-w-md p-7">
        <div className="flex items-center gap-3 mb-6">
          <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-[#8B5CF6] to-[#C084FC] flex items-center justify-center text-white font-bold">
            B
          </div>
          <div>
            <h1 className="text-lg font-bold">BADDIE</h1>
            <p className="text-xs text-zinc-400">One AI. Every Platform. Endless Possibilities.</p>
          </div>
        </div>

        <div className="flex gap-2 mb-5 bg-zinc-900/60 p-1 rounded-lg">
          {(['login', 'register'] as const).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setMode(m)}
              className={`flex-1 py-1.5 text-xs font-medium rounded-md capitalize cursor-pointer ${
                mode === m ? 'bg-[#8B5CF6] text-white' : 'text-zinc-400'
              }`}
            >
              {m === 'login' ? 'Sign In' : 'Create Account'}
            </button>
          ))}
        </div>

        {error && <div className="mb-4"><Banner type="error" message={error} /></div>}

        <form onSubmit={submit} className="space-y-4">
          {mode === 'register' && (
            <input
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Full Name"
              className="baddie-input w-full px-3 py-2 text-sm"
            />
          )}
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Email"
            className="baddie-input w-full px-3 py-2 text-sm"
          />
          <input
            type="password"
            required
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Password (min 8 chars)"
            className="baddie-input w-full px-3 py-2 text-sm"
          />
          <Button type="submit" loading={loading} className="w-full">
            {mode === 'login' ? 'Sign In' : 'Create Workspace Account'}
          </Button>
        </form>
      </Card>
    </div>
  );
};
