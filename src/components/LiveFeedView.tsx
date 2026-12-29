import { Fragment, useMemo, useState } from 'react';
import { ArrowRight, RefreshCw, Search, Trash2 } from 'lucide-react';
import { getCopy } from '../lib/i18n';
import type {
  AuthSessionUser,
  Language,
  OtpRecord,
  OtpStats,
  SubAccountPublic,
} from '../shared/types';
import { CopyButton } from './CopyButton';

interface LiveFeedViewProps {
  lang: Language;
  user: AuthSessionUser;
  origin: string;
  otps: OtpRecord[];
  stats: OtpStats | null;
  accounts: SubAccountPublic[];
  onRefresh: () => void;
  onDelete: (id: string) => void;
  onOpenPanels: () => void;
  onOpenSimulator: () => void;
  onOpenDocs: () => void;
}

function formatClock(ms: number): string {
  const d = new Date(ms);
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

export function LiveFeedView({
  lang,
  user,
  origin,
  otps,
  stats,
  accounts,
  onRefresh,
  onDelete,
  onOpenPanels,
  onOpenSimulator,
  onOpenDocs,
}: LiveFeedViewProps) {
  const t = getCopy(lang);
  const isAdmin = user.role === 'admin';
  const [search, setSearch] = useState('');
  const [serviceFilter, setServiceFilter] = useState('');
  const [accountFilter, setAccountFilter] = useState('');
  const [unmatchedOnly, setUnmatchedOnly] = useState(false);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const services = useMemo(() => {
    const s = new Set<string>();
    for (const r of otps) s.add(r.service);
    return Array.from(s).sort();
  }, [otps]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return otps.filter((r) => {
      if (isAdmin && unmatchedOnly && r.matchedAccountIds.length > 0) return false;
      if (isAdmin && accountFilter && !r.matchedAccountIds.includes(accountFilter)) return false;
      if (serviceFilter && r.service !== serviceFilter) return false;
      if (q) {
        const hay = `${r.number} ${r.otp} ${r.message} ${r.service} ${r.country} ${r.source}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [otps, isAdmin, unmatchedOnly, accountFilter, serviceFilter, search]);

  const myFeedUrl = user.feedKey ? `${origin}/api/feed/${user.feedKey}` : '';

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">
            {isAdmin ? t.feed.headingAdmin : t.feed.headingAccount}
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            {isAdmin ? t.feed.subAdmin : t.feed.subAccount}
          </p>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          <span>{t.feed.refresh}</span>
        </button>
      </div>

      {/* Sub-account Unique API URL Banner */}
      {!isAdmin && myFeedUrl && (
        <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-medium text-slate-700 dark:text-slate-300">
              {t.feed.myUrlLabel}
            </span>
            <button
              type="button"
              onClick={onOpenDocs}
              className="inline-flex items-center gap-1 text-xs font-medium text-teal-700 hover:underline dark:text-teal-400"
            >
              <span>{t.feed.openDocs}</span>
              <ArrowRight className="h-3 w-3" />
            </button>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <code className="min-w-0 flex-1 overflow-x-auto whitespace-nowrap rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-xs text-slate-800 dark:border-slate-800 dark:bg-slate-950 dark:text-teal-300">
              {myFeedUrl}
            </code>
            <CopyButton
              value={myFeedUrl}
              variant="primary"
              label={t.topbar.copyUrl}
              copiedLabel={t.topbar.copied}
            />
          </div>
        </div>
      )}

      {/* Flat Stats Strip */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white px-4 py-3.5 dark:border-slate-800 dark:bg-slate-900">
          <p className="text-xs text-slate-500 dark:text-slate-400">{t.feed.stats.total}</p>
          <p className="mt-1 font-mono text-2xl font-semibold tabular-nums text-slate-900 dark:text-slate-100">
            {stats?.totalStored ?? otps.length}
          </p>
        </div>
        {isAdmin ? (
          <>
            <div className="rounded-xl border border-slate-200 bg-white px-4 py-3.5 dark:border-slate-800 dark:bg-slate-900">
              <p className="text-xs text-slate-500 dark:text-slate-400">{t.feed.stats.matched}</p>
              <p className="mt-1 font-mono text-2xl font-semibold tabular-nums text-teal-700 dark:text-teal-400">
                {stats?.matchedCount ?? 0}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white px-4 py-3.5 dark:border-slate-800 dark:bg-slate-900">
              <p className="text-xs text-slate-500 dark:text-slate-400">{t.feed.stats.panels}</p>
              <p className="mt-1 font-mono text-2xl font-semibold tabular-nums text-slate-900 dark:text-slate-100">
                {stats?.activePanelsCount ?? 0}/{stats?.totalPanelsCount ?? 0}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white px-4 py-3.5 dark:border-slate-800 dark:bg-slate-900">
              <p className="text-xs text-slate-500 dark:text-slate-400">{t.feed.stats.accounts}</p>
              <p className="mt-1 font-mono text-2xl font-semibold tabular-nums text-slate-900 dark:text-slate-100">
                {stats?.activeAccountsCount ?? 0}
              </p>
            </div>
          </>
        ) : (
          <>
            <div className="rounded-xl border border-slate-200 bg-white px-4 py-3.5 dark:border-slate-800 dark:bg-slate-900">
              <p className="text-xs text-slate-500 dark:text-slate-400">{t.feed.stats.last10m}</p>
              <p className="mt-1 font-mono text-2xl font-semibold tabular-nums text-teal-700 dark:text-teal-400">
                {stats?.last10m ?? 0}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white px-4 py-3.5 dark:border-slate-800 dark:bg-slate-900">
              <p className="text-xs text-slate-500 dark:text-slate-400">{t.feed.stats.last1h}</p>
              <p className="mt-1 font-mono text-2xl font-semibold tabular-nums text-slate-900 dark:text-slate-100">
                {stats?.last1h ?? 0}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white px-4 py-3.5 dark:border-slate-800 dark:bg-slate-900">
              <p className="text-xs text-slate-500 dark:text-slate-400">{t.feed.stats.assignedNums}</p>
              <p className="mt-1 font-mono text-2xl font-semibold tabular-nums text-slate-900 dark:text-slate-100">
                {stats?.totalAssignedNumbers ?? 0}
              </p>
            </div>
          </>
        )}
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-2.5">
        <div className="relative min-w-[220px] flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t.feed.searchPlaceholder}
            className="w-full rounded-lg border border-slate-200 bg-white py-2 pl-9 pr-3 text-xs outline-none focus:border-teal-600 dark:border-slate-800 dark:bg-slate-900"
          />
        </div>
        <select
          value={serviceFilter}
          onChange={(e) => setServiceFilter(e.target.value)}
          className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs outline-none focus:border-teal-600 dark:border-slate-800 dark:bg-slate-900"
        >
          <option value="">{t.feed.allServices}</option>
          {services.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        {isAdmin && (
          <>
            <select
              value={accountFilter}
              onChange={(e) => {
                setAccountFilter(e.target.value);
                if (e.target.value) setUnmatchedOnly(false);
              }}
              className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs outline-none focus:border-teal-600 dark:border-slate-800 dark:bg-slate-900"
            >
              <option value="">{t.feed.allAccounts}</option>
              {accounts.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name}
                </option>
              ))}
            </select>
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300">
              <input
                type="checkbox"
                checked={unmatchedOnly}
                onChange={(e) => {
                  setUnmatchedOnly(e.target.checked);
                  if (e.target.checked) setAccountFilter('');
                }}
                className="rounded border-slate-300 accent-teal-600"
              />
              <span>{t.feed.unmatchedOnly}</span>
            </label>
          </>
        )}
      </div>

      {/* Table */}
      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        {filtered.length === 0 ? (
          <div className="px-6 py-14 text-center">
            <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">{t.feed.emptyTitle}</h3>
            <p className="mx-auto mt-1 max-w-md text-xs text-slate-500 dark:text-slate-400">
              {isAdmin ? t.feed.emptyDescAdmin : t.feed.emptyDescAccount}
            </p>
            {isAdmin && (
              <div className="mt-4 flex items-center justify-center gap-2.5">
                <button
                  type="button"
                  onClick={onOpenPanels}
                  className="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-medium text-white hover:bg-slate-800 dark:bg-teal-600 dark:hover:bg-teal-500"
                >
                  {t.feed.addPanelBtn}
                </button>
                <button
                  type="button"
                  onClick={onOpenSimulator}
                  className="rounded-lg border border-slate-200 px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                >
                  {t.feed.sendTest}
                </button>
              </div>
            )}
          </div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50/70 text-[11px] font-medium uppercase tracking-wider text-slate-500 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-400">
              <tr>
                <th className="px-4 py-2.5">{t.feed.cols.time}</th>
                <th className="px-4 py-2.5">{t.feed.cols.country}</th>
                <th className="px-4 py-2.5">{t.feed.cols.number}</th>
                <th className="px-4 py-2.5">{t.feed.cols.otp}</th>
                <th className="px-4 py-2.5">{t.feed.cols.service}</th>
                {isAdmin && <th className="px-4 py-2.5">{t.feed.cols.panel}</th>}
                {isAdmin && <th className="px-4 py-2.5">{t.feed.cols.routedTo}</th>}
                {isAdmin && <th className="px-4 py-2.5 text-right" />}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
              {filtered.map((row) => {
                const isExpanded = expandedId === row.id;
                return (
                  <Fragment key={row.id}>
                    <tr
                      onClick={() => setExpandedId(isExpanded ? null : row.id)}
                      className="cursor-pointer transition-colors hover:bg-slate-50/70 dark:hover:bg-slate-800/40"
                    >
                      <td className="whitespace-nowrap px-4 py-2.5 font-mono text-xs tabular-nums text-slate-500 dark:text-slate-400">
                        {formatClock(row.time)}
                      </td>
                      <td className="whitespace-nowrap px-4 py-2.5 text-xs text-slate-700 dark:text-slate-300">
                        <span className="mr-1.5">{row.flag}</span>
                        <span>{row.iso}</span>
                      </td>
                      <td
                        className="whitespace-nowrap px-4 py-2.5 font-mono text-xs text-slate-800 dark:text-slate-200"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <div className="inline-flex items-center gap-1">
                          <span>{row.number}</span>
                          <CopyButton
                            value={row.number}
                            variant="icon"
                            label={t.feed.copyNum}
                            copiedLabel={t.topbar.copied}
                          />
                        </div>
                      </td>
                      <td
                        className="whitespace-nowrap px-4 py-2.5"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <div className="inline-flex items-center gap-1">
                          <span className="font-mono text-sm font-semibold tabular-nums text-teal-700 dark:text-teal-300">
                            {row.otp}
                          </span>
                          <CopyButton
                            value={row.otp}
                            variant="icon"
                            label={t.feed.copyOtp}
                            copiedLabel={t.topbar.copied}
                          />
                        </div>
                      </td>
                      <td className="whitespace-nowrap px-4 py-2.5 text-xs font-medium text-slate-700 dark:text-slate-300">
                        {row.service}
                      </td>
                      {isAdmin && (
                        <td className="whitespace-nowrap px-4 py-2.5 text-xs text-slate-500 dark:text-slate-400">
                          {row.source}
                        </td>
                      )}
                      {isAdmin && (
                        <td className="whitespace-nowrap px-4 py-2.5 text-xs">
                          {row.matchedAccountNames.length > 0 ? (
                            <span className="font-medium text-emerald-700 dark:text-emerald-400">
                              {row.matchedAccountNames.join(', ')}
                            </span>
                          ) : (
                            <span className="text-slate-400 dark:text-slate-500">{t.feed.unmatched}</span>
                          )}
                        </td>
                      )}
                      {isAdmin && (
                        <td
                          className="whitespace-nowrap px-4 py-2.5 text-right"
                          onClick={(e) => e.stopPropagation()}
                        >
                          <button
                            type="button"
                            onClick={() => onDelete(row.id)}
                            aria-label={t.feed.delete}
                            className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/40 dark:hover:text-rose-400"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </td>
                      )}
                    </tr>
                    {isExpanded && (
                      <tr key={`${row.id}-msg`} className="bg-slate-50/60 dark:bg-slate-950/50">
                        <td colSpan={isAdmin ? 8 : 5} className="px-4 py-3 text-xs text-slate-700 dark:text-slate-300">
                          <span className="font-semibold text-slate-500 dark:text-slate-400">
                            {t.feed.messageLabel}:{' '}
                          </span>
                          <span className="font-mono break-words">{row.message}</span>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
      {filtered.length > 0 && (
        <p className="text-xs text-slate-500 dark:text-slate-400">
          {t.feed.showing} {filtered.length} {t.feed.of} {otps.length} {t.feed.records}
        </p>
      )}
    </div>
  );
}
