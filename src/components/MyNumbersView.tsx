import { useEffect, useMemo, useState } from 'react';
import { Download, Search } from 'lucide-react';
import { getCopy } from '../lib/i18n';
import type { Language } from '../shared/types';
import { CopyButton } from './CopyButton';

interface MyNumbersViewProps {
  lang: Language;
  accountName: string;
  apiFetch: (input: string, init?: RequestInit) => Promise<Response>;
}

export function MyNumbersView({ lang, accountName, apiFetch }: MyNumbersViewProps) {
  const t = getCopy(lang);
  const [numbers, setNumbers] = useState<string[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const res = await apiFetch('/api/my/numbers');
        if (res.ok && mounted) {
          const json = await res.json();
          setNumbers(json.numbers || []);
        }
      } finally {
        if (mounted) setLoading(false);
      }
    })();
    return () => {
      mounted = false;
    };
  }, [apiFetch]);

  const filtered = useMemo(() => {
    const q = search.trim();
    if (!q) return numbers;
    return numbers.filter((n) => n.includes(q));
  }, [numbers, search]);

  const handleExport = () => {
    const blob = new Blob([numbers.join('\n')], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${accountName.replace(/[^a-zA-Z0-9_-]/g, '_') || 'my'}_numbers.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">
            {t.myNumbers.heading}
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t.myNumbers.sub}</p>
        </div>
        {numbers.length > 0 && (
          <button
            type="button"
            onClick={handleExport}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            <Download className="h-3.5 w-3.5" />
            <span>{t.myNumbers.exportTxt}</span>
          </button>
        )}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="relative w-full max-w-sm">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t.myNumbers.searchPlaceholder}
            className="w-full rounded-lg border border-slate-200 bg-white py-2 pl-9 pr-3 font-mono text-xs outline-none focus:border-teal-600 dark:border-slate-800 dark:bg-slate-900"
          />
        </div>
        <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
          {t.myNumbers.totalLabel}: <span className="font-mono text-slate-900 dark:text-slate-100">{numbers.length}</span>
        </span>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        {!loading && filtered.length === 0 ? (
          <p className="px-6 py-12 text-center text-sm text-slate-500 dark:text-slate-400">
            {t.myNumbers.empty}
          </p>
        ) : (
          <div className="grid divide-y divide-slate-100 sm:grid-cols-2 sm:divide-x sm:divide-y-0 md:grid-cols-3 dark:divide-slate-800">
            {filtered.map((num) => (
              <div
                key={num}
                className="flex items-center justify-between border-b border-slate-100 px-4 py-2.5 text-sm dark:border-slate-800"
              >
                <span className="font-mono text-xs text-slate-800 dark:text-slate-200">{num}</span>
                <CopyButton value={num} variant="icon" copiedLabel={t.topbar.copied} />
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
