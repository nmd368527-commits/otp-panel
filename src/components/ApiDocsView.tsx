import { useEffect, useState } from 'react';
import { Play } from 'lucide-react';
import { getCopy } from '../lib/i18n';
import type { AuthSessionUser, Language, SubAccountPublic } from '../shared/types';
import { CopyButton } from './CopyButton';

interface ApiDocsViewProps {
  lang: Language;
  origin: string;
  user: AuthSessionUser;
  accounts: SubAccountPublic[];
  initialAccountId?: string | null;
}

export function ApiDocsView({
  lang,
  origin,
  user,
  accounts,
  initialAccountId,
}: ApiDocsViewProps) {
  const t = getCopy(lang);
  const isAdmin = user.role === 'admin';

  const [selectedAccountId, setSelectedAccountId] = useState<string>(
    initialAccountId || accounts[0]?.id || ''
  );
  const [selectedPath, setSelectedPath] = useState<'standard' | 'array' | 'stex' | 'basha'>('standard');
  const [testOutput, setTestOutput] = useState('');
  const [testStatus, setTestStatus] = useState<number | null>(null);
  const [testing, setTesting] = useState(false);

  useEffect(() => {
    if (initialAccountId) {
      setSelectedAccountId(initialAccountId);
    } else if (isAdmin && !selectedAccountId && accounts.length > 0) {
      setSelectedAccountId(accounts[0].id);
    }
  }, [initialAccountId, isAdmin, accounts, selectedAccountId]);

  const activeFeedKey = isAdmin
    ? accounts.find((a) => a.id === selectedAccountId)?.feedKey || ''
    : user.feedKey || '';

  const baseUrl = activeFeedKey ? `${origin}/api/feed/${activeFeedKey}` : '';

  const endpoints = [
    { key: 'standard' as const, label: 'Standard JSON', url: baseUrl, desc: t.docs.epDesc.standard },
    { key: 'array' as const, label: 'JSON Array', url: baseUrl ? `${baseUrl}?format=array` : '', desc: t.docs.epDesc.array },
    { key: 'stex' as const, label: 'Stex / Voltx', url: baseUrl ? `${baseUrl}/success-otp` : '', desc: t.docs.epDesc.stex },
    { key: 'basha' as const, label: 'Basha Style', url: baseUrl ? `${baseUrl}/recent-sms` : '', desc: t.docs.epDesc.basha },
  ];

  const activeUrl = endpoints.find((e) => e.key === selectedPath)?.url || baseUrl;

  const handleRunTest = async () => {
    if (!activeUrl) return;
    setTesting(true);
    setTestOutput('');
    setTestStatus(null);
    try {
      const res = await fetch(activeUrl);
      setTestStatus(res.status);
      const data = await res.json().catch(() => null);
      setTestOutput(data ? JSON.stringify(data, null, 2) : await res.text());
    } catch (err) {
      setTestOutput(err instanceof Error ? err.message : 'Request failed');
    } finally {
      setTesting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">
          {t.docs.heading}
        </h1>
        <p className="mt-1 max-w-2xl text-sm text-slate-600 dark:text-slate-400">
          {isAdmin ? t.docs.subAdmin : t.docs.subAccount}
        </p>
      </div>

      {isAdmin && (
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
          <label className="text-xs font-medium text-slate-700 dark:text-slate-300">
            {t.docs.selectAccount}:
          </label>
          {accounts.length === 0 ? (
            <span className="text-xs text-slate-500 dark:text-slate-400">{t.docs.noAccountsHint}</span>
          ) : (
            <select
              value={selectedAccountId}
              onChange={(e) => {
                setSelectedAccountId(e.target.value);
                setTestOutput('');
                setTestStatus(null);
              }}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
            >
              {accounts.map((acc) => (
                <option key={acc.id} value={acc.id}>
                  {acc.name} ({acc.username}) · {acc.numbersCount} {t.accounts.numbersCount}
                </option>
              ))}
            </select>
          )}
        </div>
      )}

      {!activeFeedKey ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-10 text-center text-xs text-slate-500 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-400">
          {t.docs.noAccountsHint}
        </div>
      ) : (
        <>
          <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
              {t.docs.endpointsTitle}
            </h2>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{t.docs.noTokenNote}</p>

            <div className="mt-4 divide-y divide-slate-100 dark:divide-slate-800">
              {endpoints.map((ep) => (
                <div key={ep.key} className="py-3.5 first:pt-0 last:pb-0">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-slate-800 dark:text-slate-200">
                      GET · {ep.label}
                    </span>
                    <CopyButton
                      value={ep.url}
                      label={t.topbar.copyUrl}
                      copiedLabel={t.topbar.copied}
                    />
                  </div>
                  <code className="mt-2 block overflow-x-auto whitespace-nowrap rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs text-teal-800 dark:border-slate-800 dark:bg-slate-950 dark:text-teal-300">
                    {ep.url}
                  </code>
                  <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">{ep.desc}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                  {t.docs.testerTitle}
                </h2>
                <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{t.docs.testerSub}</p>
              </div>
              <div className="flex items-center gap-2">
                <select
                  value={selectedPath}
                  onChange={(e) => setSelectedPath(e.target.value as typeof selectedPath)}
                  className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                >
                  {endpoints.map((ep) => (
                    <option key={ep.key} value={ep.key}>
                      {ep.label}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  disabled={testing}
                  onClick={() => void handleRunTest()}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-60 dark:bg-teal-600 dark:hover:bg-teal-500"
                >
                  <Play className="h-3 w-3" />
                  <span>{testing ? t.docs.running : t.docs.runRequest}</span>
                </button>
              </div>
            </div>

            {testOutput && (
              <div className="mt-4">
                <div className="mb-1 text-xs font-medium text-slate-500 dark:text-slate-400">
                  HTTP {testStatus ?? '—'}
                </div>
                <pre className="max-h-80 overflow-auto rounded-lg border border-slate-200 bg-slate-950 p-3.5 font-mono text-xs text-slate-100 dark:border-slate-800">
                  {testOutput}
                </pre>
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
              {t.docs.paramsTitle}
            </h2>
            <dl className="mt-3 grid gap-2.5 sm:grid-cols-2">
              {Object.entries(t.docs.params).map(([k, desc]) => (
                <div key={k} className="text-xs">
                  <dt className="font-mono font-semibold text-teal-700 dark:text-teal-300">?{k}=</dt>
                  <dd className="mt-0.5 text-slate-600 dark:text-slate-400">{desc}</dd>
                </div>
              ))}
            </dl>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                {t.docs.examplesTitle}
              </h2>
              <CopyButton value={`curl -s "${baseUrl}"`} label="Copy cURL" copiedLabel={t.topbar.copied} />
            </div>
            <pre className="overflow-x-auto rounded-lg bg-slate-950 p-3.5 font-mono text-xs text-slate-100">
              {`curl -s "${baseUrl}"\n\n# Python\nimport requests\ndata = requests.get("${baseUrl}").json()\nfor row in data["data"]:\n    print(row["number"], row["otp"], row["service"])`}
            </pre>
          </div>
        </>
      )}
    </div>
  );
}
