import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Activity,
  Code2,
  Globe,
  Hash,
  LogOut,
  Menu,
  Moon,
  Radio,
  Send,
  Settings,
  Sun,
  Users,
  X,
} from 'lucide-react';
import { AccountsView } from './components/AccountsView';
import { ApiDocsView } from './components/ApiDocsView';
import { AuthGate } from './components/AuthGate';
import { LiveFeedView } from './components/LiveFeedView';
import { MyNumbersView } from './components/MyNumbersView';
import { PanelsView } from './components/PanelsView';
import { SettingsView } from './components/SettingsView';
import { SimulatorView } from './components/SimulatorView';
import { getCopy } from './lib/i18n';
import type {
  AuthSessionUser,
  AuthStatusResponse,
  Language,
  OtpRecord,
  OtpStats,
  PanelSettings,
  SubAccountPublic,
} from './shared/types';

type TabKey = 'feed' | 'accounts' | 'panels' | 'myNumbers' | 'docs' | 'simulator' | 'settings';

const DEFAULT_SETTINGS: PanelSettings = {
  panelName: 'OTP Panel Hub',
  maxRecords: 2000,
  dedupWindowSec: 120,
  maskPublicNumbers: false,
  defaultFormat: 'standard',
};

export default function App() {
  const [lang, setLang] = useState<Language>(() => {
    try {
      return localStorage.getItem('otp_hub_lang') === 'en' ? 'en' : 'bn';
    } catch {
      return 'bn';
    }
  });
  const [dark, setDark] = useState<boolean>(() => {
    try {
      return localStorage.getItem('otp_hub_theme') === 'dark';
    } catch {
      return false;
    }
  });

  // Strict memory-only session token (never stored in localStorage/sessionStorage)
  const [sessionToken, setSessionToken] = useState<string | null>(null);
  const tokenRef = useRef<string | null>(null);
  tokenRef.current = sessionToken;

  const [authUser, setAuthUser] = useState<AuthSessionUser | null>(null);
  const [authBooted, setAuthBooted] = useState(false);
  const [needsBootstrap, setNeedsBootstrap] = useState(false);
  const [envManagedAdmin, setEnvManagedAdmin] = useState(false);

  const [tab, setTab] = useState<TabKey>('feed');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [docsTargetAccountId, setDocsTargetAccountId] = useState<string | null>(null);

  const [settings, setSettings] = useState<PanelSettings>(DEFAULT_SETTINGS);
  const [otps, setOtps] = useState<OtpRecord[]>([]);
  const [stats, setStats] = useState<OtpStats | null>(null);
  const [accounts, setAccounts] = useState<SubAccountPublic[]>([]);

  const [streamStatus, setStreamStatus] = useState<'connected' | 'reconnecting' | 'paused'>('reconnecting');
  const [streamPaused, setStreamPaused] = useState(false);

  const t = getCopy(lang);
  const origin = typeof window !== 'undefined' ? window.location.origin : '';

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark);
    try {
      localStorage.setItem('otp_hub_theme', dark ? 'dark' : 'light');
    } catch {
      // ignore
    }
  }, [dark]);

  useEffect(() => {
    try {
      localStorage.setItem('otp_hub_lang', lang);
    } catch {
      // ignore
    }
  }, [lang]);

  // Check auth status on boot
  useEffect(() => {
    (async () => {
      try {
        const res = await fetch('/api/auth/status');
        if (res.ok) {
          const data = (await res.json()) as AuthStatusResponse;
          setNeedsBootstrap(data.needsBootstrap);
          setEnvManagedAdmin(data.envManagedAdmin);
          if (data.panelName) {
            setSettings((prev) => ({ ...prev, panelName: data.panelName }));
          }
        }
      } finally {
        setAuthBooted(true);
      }
    })();
  }, []);

  const handleLogout = useCallback(async () => {
    const tok = tokenRef.current;
    if (tok) {
      await fetch('/api/auth/logout', {
        method: 'POST',
        headers: { Authorization: `Bearer ${tok}` },
      }).catch(() => {});
    }
    setSessionToken(null);
    tokenRef.current = null;
    setAuthUser(null);
    setOtps([]);
    setStats(null);
    setAccounts([]);
    setTab('feed');
  }, []);

  const apiFetch = useCallback(
    async (input: string, init: RequestInit = {}) => {
      const headers = new Headers(init.headers);
      if (tokenRef.current) {
        headers.set('Authorization', `Bearer ${tokenRef.current}`);
      }
      const res = await fetch(input, { ...init, headers });
      if (res.status === 401 && tokenRef.current) {
        setSessionToken(null);
        tokenRef.current = null;
        setAuthUser(null);
      }
      return res;
    },
    []
  );

  const loadDashboardData = useCallback(async () => {
    if (!tokenRef.current || !authUser) return;
    const [otpRes, statsRes, settingsRes] = await Promise.all([
      apiFetch('/api/otps?limit=200'),
      apiFetch('/api/stats'),
      apiFetch('/api/settings'),
    ]);
    if (otpRes.ok) {
      const json = await otpRes.json();
      setOtps(json.data || []);
    }
    if (statsRes.ok) {
      setStats(await statsRes.json());
    }
    if (settingsRes.ok) {
      setSettings(await settingsRes.json());
    }
    if (authUser.role === 'admin') {
      const accRes = await apiFetch('/api/accounts');
      if (accRes.ok) {
        const json = await accRes.json();
        setAccounts(json.data || []);
      }
    }
  }, [apiFetch, authUser]);

  useEffect(() => {
    if (authUser && sessionToken) {
      void loadDashboardData();
    }
  }, [authUser, sessionToken, loadDashboardData]);

  // Role-scoped SSE connection using short-lived ticket
  useEffect(() => {
    if (!authUser || !sessionToken || streamPaused) {
      setStreamStatus(streamPaused ? 'paused' : 'reconnecting');
      return;
    }

    let closed = false;
    let es: EventSource | null = null;
    let retryTimer: number | undefined;

    const connect = async () => {
      if (closed || !tokenRef.current) return;
      setStreamStatus('reconnecting');
      try {
        const res = await apiFetch('/api/auth/stream-ticket', { method: 'POST' });
        if (!res.ok || closed) {
          retryTimer = window.setTimeout(connect, 4000);
          return;
        }
        const { ticket } = (await res.json()) as { ticket: string };
        es = new EventSource(`/api/stream?ticket=${encodeURIComponent(ticket)}`);

        es.addEventListener('ready', () => {
          if (!closed) setStreamStatus('connected');
        });

        es.addEventListener('otp', (evt) => {
          try {
            const rec = JSON.parse((evt as MessageEvent).data) as OtpRecord;
            setOtps((prev) => {
              if (prev.some((p) => p.id === rec.id)) return prev;
              return [rec, ...prev].slice(0, 500);
            });
            void apiFetch('/api/stats')
              .then((r) => (r.ok ? r.json() : null))
              .then((s) => {
                if (s) setStats(s);
              });
          } catch {
            // ignore
          }
        });

        es.addEventListener('delete', (evt) => {
          try {
            const { id } = JSON.parse((evt as MessageEvent).data) as { id: string };
            setOtps((prev) => prev.filter((p) => p.id !== id));
          } catch {
            // ignore
          }
        });

        es.addEventListener('clear', () => {
          void loadDashboardData();
        });

        es.onerror = () => {
          es?.close();
          if (!closed) {
            setStreamStatus('reconnecting');
            retryTimer = window.setTimeout(connect, 4000);
          }
        };
      } catch {
        if (!closed) retryTimer = window.setTimeout(connect, 4000);
      }
    };

    void connect();

    return () => {
      closed = true;
      es?.close();
      if (retryTimer) clearTimeout(retryTimer);
    };
  }, [authUser, sessionToken, streamPaused, apiFetch, loadDashboardData]);

  const handleAuthenticated = (token: string, user: AuthSessionUser) => {
    setNeedsBootstrap(false);
    setSessionToken(token);
    tokenRef.current = token;
    setAuthUser(user);
    setTab('feed');
  };

  const handleDeleteOtp = async (id: string) => {
    const res = await apiFetch(`/api/otps/${id}`, { method: 'DELETE' });
    if (res.ok) {
      setOtps((prev) => prev.filter((o) => o.id !== id));
      void apiFetch('/api/stats')
        .then((r) => (r.ok ? r.json() : null))
        .then((s) => {
          if (s) setStats(s);
        });
    }
  };

  if (!authBooted) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-xs text-slate-500 dark:bg-slate-950 dark:text-slate-400">
        {t.auth.loading}
      </div>
    );
  }

  if (!authUser || !sessionToken) {
    return (
      <AuthGate
        panelName={settings.panelName}
        needsBootstrap={needsBootstrap}
        envManagedAdmin={envManagedAdmin}
        lang={lang}
        dark={dark}
        onToggleLang={() => setLang((l) => (l === 'bn' ? 'en' : 'bn'))}
        onToggleDark={() => setDark((d) => !d)}
        onAuthenticated={handleAuthenticated}
      />
    );
  }

  const isAdmin = authUser.role === 'admin';
  const navItems: { key: TabKey; label: string; icon: typeof Radio }[] = isAdmin
    ? [
        { key: 'feed', label: t.nav.feed, icon: Radio },
        { key: 'accounts', label: t.nav.accounts, icon: Users },
        { key: 'panels', label: t.nav.panels, icon: Globe },
        { key: 'docs', label: t.nav.docs, icon: Code2 },
        { key: 'simulator', label: t.nav.simulator, icon: Send },
        { key: 'settings', label: t.nav.settings, icon: Settings },
      ]
    : [
        { key: 'feed', label: t.nav.feed, icon: Radio },
        { key: 'myNumbers', label: t.nav.myNumbers, icon: Hash },
        { key: 'docs', label: t.nav.docs, icon: Code2 },
      ];

  const selectTab = (k: TabKey) => {
    setTab(k);
    setMobileMenuOpen(false);
  };

  const sidebarContent = (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b border-slate-200 px-4 py-4 dark:border-slate-800">
        <div className="flex min-w-0 items-center gap-2.5">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-slate-900 text-white dark:bg-teal-600">
            <Radio className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <div className="truncate text-sm font-semibold tracking-tight text-slate-900 dark:text-slate-100">
              {settings.panelName || t.brandFallback}
            </div>
            <div className="truncate text-[11px] text-slate-500 dark:text-slate-400">
              {isAdmin ? t.roleAdmin : authUser.accountName || t.roleAccount} · {authUser.username}
            </div>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setMobileMenuOpen(false)}
          className="rounded-lg p-1 text-slate-400 lg:hidden"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <nav className="flex-1 space-y-1 p-3">
        {navItems.map((item) => {
          const Icon = item.icon;
          const active = tab === item.key;
          return (
            <button
              key={item.key}
              type="button"
              onClick={() => selectTab(item.key)}
              className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-xs font-medium transition-colors ${
                active
                  ? 'bg-slate-900 text-white dark:bg-teal-600 dark:text-white'
                  : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/70 dark:hover:text-slate-100'
              }`}
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span className="truncate">{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="space-y-2 border-t border-slate-200 p-3 dark:border-slate-800">
        <div className="flex items-center justify-between gap-2">
          <button
            type="button"
            onClick={() => setLang((l) => (l === 'bn' ? 'en' : 'bn'))}
            className="flex-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            {lang === 'bn' ? 'English' : 'বাংলা'}
          </button>
          <button
            type="button"
            onClick={() => setDark((d) => !d)}
            aria-label={dark ? t.theme.light : t.theme.dark}
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            {dark ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
          </button>
        </div>
        <button
          type="button"
          onClick={() => void handleLogout()}
          className="flex w-full items-center justify-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
        >
          <LogOut className="h-3.5 w-3.5" />
          <span>{t.logout}</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      {/* Desktop Sidebar */}
      <aside className="hidden w-60 shrink-0 border-r border-slate-200 bg-white lg:block dark:border-slate-800 dark:bg-slate-900">
        <div className="sticky top-0 h-screen">{sidebarContent}</div>
      </aside>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-900/40" onClick={() => setMobileMenuOpen(false)} />
          <aside className="relative z-10 h-full w-64 bg-white dark:bg-slate-900">{sidebarContent}</aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-200 bg-white/95 px-4 py-3 backdrop-blur lg:px-8 dark:border-slate-800 dark:bg-slate-900/95">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open menu"
              className="rounded-lg border border-slate-200 p-1.5 text-slate-700 lg:hidden dark:border-slate-700 dark:text-slate-200"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="flex items-center gap-2 text-xs font-medium text-slate-600 dark:text-slate-300">
              <span
                className={`h-2 w-2 rounded-full ${
                  streamStatus === 'connected'
                    ? 'bg-emerald-500'
                    : streamStatus === 'paused'
                      ? 'bg-slate-400'
                      : 'bg-amber-500'
                }`}
              />
              <span>
                {streamStatus === 'connected'
                  ? t.stream.connected
                  : streamStatus === 'paused'
                    ? t.stream.paused
                    : t.stream.reconnecting}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setStreamPaused((p) => !p)}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              <Activity className="h-3.5 w-3.5" />
              <span>{streamPaused ? t.stream.resume : t.stream.pause}</span>
            </button>
            {isAdmin && (
              <button
                type="button"
                onClick={() => selectTab('simulator')}
                className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 dark:bg-teal-600 dark:hover:bg-teal-500"
              >
                {t.topbar.testPush}
              </button>
            )}
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 lg:px-8">
          {tab === 'feed' && (
            <LiveFeedView
              lang={lang}
              user={authUser}
              origin={origin}
              otps={otps}
              stats={stats}
              accounts={accounts}
              onRefresh={() => void loadDashboardData()}
              onDelete={(id) => void handleDeleteOtp(id)}
              onOpenPanels={() => selectTab('panels')}
              onOpenSimulator={() => selectTab('simulator')}
              onOpenDocs={() => selectTab('docs')}
            />
          )}

          {tab === 'accounts' && isAdmin && (
            <AccountsView
              lang={lang}
              origin={origin}
              apiFetch={apiFetch}
              onAccountsChanged={() => void loadDashboardData()}
              onOpenDocsForAccount={(accId) => {
                setDocsTargetAccountId(accId);
                selectTab('docs');
              }}
            />
          )}

          {tab === 'panels' && isAdmin && (
            <PanelsView
              lang={lang}
              apiFetch={apiFetch}
              onPanelsChanged={() => void loadDashboardData()}
            />
          )}

          {tab === 'myNumbers' && !isAdmin && (
            <MyNumbersView
              lang={lang}
              accountName={authUser.accountName || authUser.username}
              apiFetch={apiFetch}
            />
          )}

          {tab === 'docs' && (
            <ApiDocsView
              lang={lang}
              origin={origin}
              user={authUser}
              accounts={accounts}
              initialAccountId={docsTargetAccountId}
            />
          )}

          {tab === 'simulator' && isAdmin && (
            <SimulatorView
              lang={lang}
              apiFetch={apiFetch}
              onSent={() => void loadDashboardData()}
              onOpenFeed={() => selectTab('feed')}
            />
          )}

          {tab === 'settings' && isAdmin && (
            <SettingsView
              lang={lang}
              settings={settings}
              envManagedAdmin={envManagedAdmin}
              apiFetch={apiFetch}
              onSaved={(next) => setSettings(next)}
              onCleared={() => void loadDashboardData()}
            />
          )}
        </main>
      </div>
    </div>
  );
}
