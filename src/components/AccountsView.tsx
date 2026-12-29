import { useCallback, useEffect, useMemo, useRef, useState, type ChangeEvent, type FormEvent } from 'react';
import {
  Download,
  KeyRound,
  Plus,
  RefreshCw,
  Search,
  Trash2,
  Upload,
  Users,
  X,
} from 'lucide-react';
import { getCopy } from '../lib/i18n';
import type { Language, SubAccountDetail, SubAccountPublic } from '../shared/types';
import { CopyButton } from './CopyButton';

interface AccountsViewProps {
  lang: Language;
  origin: string;
  apiFetch: (input: string, init?: RequestInit) => Promise<Response>;
  onAccountsChanged: () => void;
  onOpenDocsForAccount: (accountId: string) => void;
}

export function AccountsView({
  lang,
  origin,
  apiFetch,
  onAccountsChanged,
  onOpenDocsForAccount,
}: AccountsViewProps) {
  const t = getCopy(lang);
  const [accounts, setAccounts] = useState<SubAccountPublic[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<SubAccountDetail | null>(null);
  const [showCreate, setShowCreate] = useState(false);

  // Create form
  const [name, setName] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [notes, setNotes] = useState('');
  const [createErr, setCreateErr] = useState('');
  const [creating, setCreating] = useState(false);

  // Manage Numbers
  const [bulkText, setBulkText] = useState('');
  const [numSearch, setNumSearch] = useState('');
  const [numNotice, setNumNotice] = useState('');
  const [savingNums, setSavingNums] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  // Security actions inside selected detail
  const [newPassword, setNewPassword] = useState('');
  const [confirmRegen, setConfirmRegen] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [confirmClearNums, setConfirmClearNums] = useState(false);

  const loadAccounts = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiFetch('/api/accounts');
      if (res.ok) {
        const json = await res.json();
        setAccounts(json.data || []);
      }
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  const loadDetail = useCallback(
    async (id: string) => {
      const res = await apiFetch(`/api/accounts/${id}`);
      if (res.ok) {
        const json = (await res.json()) as SubAccountDetail;
        setDetail(json);
      }
    },
    [apiFetch]
  );

  useEffect(() => {
    void loadAccounts();
  }, [loadAccounts]);

  useEffect(() => {
    if (selectedId) {
      setConfirmRegen(false);
      setConfirmDelete(false);
      setConfirmClearNums(false);
      setNumNotice('');
      setNewPassword('');
      void loadDetail(selectedId);
    } else {
      setDetail(null);
    }
  }, [selectedId, loadDetail]);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setCreateErr('');
    setCreating(true);
    try {
      const res = await apiFetch('/api/accounts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: name.trim(), username: username.trim(), password, notes: notes.trim() }),
      });
      const json = await res.json().catch(() => ({}));
      if (!res.ok) {
        setCreateErr(json.error || 'Failed to create account');
        return;
      }
      setName('');
      setUsername('');
      setPassword('');
      setNotes('');
      setShowCreate(false);
      await loadAccounts();
      onAccountsChanged();
      setSelectedId(json.id);
    } finally {
      setCreating(false);
    }
  };

  const handleToggleActive = async (acc: SubAccountPublic) => {
    const res = await apiFetch(`/api/accounts/${acc.id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ active: !acc.active }),
    });
    if (res.ok) {
      await loadAccounts();
      if (selectedId === acc.id) await loadDetail(acc.id);
      onAccountsChanged();
    }
  };

  const handleAddNumbers = async () => {
    if (!detail || !bulkText.trim()) return;
    setSavingNums(true);
    setNumNotice('');
    try {
      const res = await apiFetch(`/api/accounts/${detail.id}/numbers`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: bulkText }),
      });
      const json = await res.json().catch(() => ({}));
      if (res.ok) {
        setBulkText('');
        setNumNotice(`${json.added} ${t.accounts.addedFeedback}`);
        await loadDetail(detail.id);
        await loadAccounts();
        onAccountsChanged();
      }
    } finally {
      setSavingNums(false);
    }
  };

  const handleFileUpload = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const content = typeof reader.result === 'string' ? reader.result : '';
      if (content) {
        setBulkText((prev) => (prev ? `${prev}\n${content}` : content));
      }
    };
    reader.readAsText(file);
    e.target.value = '';
  };

  const handleRemoveNumber = async (num: string) => {
    if (!detail) return;
    const res = await apiFetch(`/api/accounts/${detail.id}/numbers`, {
      method: 'DELETE',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ number: num }),
    });
    if (res.ok) {
      await loadDetail(detail.id);
      await loadAccounts();
      onAccountsChanged();
    }
  };

  const handleClearNumbers = async () => {
    if (!detail) return;
    if (!confirmClearNums) {
      setConfirmClearNums(true);
      return;
    }
    setConfirmClearNums(false);
    const res = await apiFetch(`/api/accounts/${detail.id}/numbers`, {
      method: 'DELETE',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ clearAll: true }),
    });
    if (res.ok) {
      await loadDetail(detail.id);
      await loadAccounts();
      onAccountsChanged();
    }
  };

  const handleExportTxt = async () => {
    if (!detail) return;
    const res = await apiFetch(`/api/accounts/${detail.id}/numbers/export`);
    if (!res.ok) return;
    const text = await res.text();
    const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${detail.username}_numbers.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const handleRegenerateKey = async () => {
    if (!detail) return;
    if (!confirmRegen) {
      setConfirmRegen(true);
      return;
    }
    setConfirmRegen(false);
    const res = await apiFetch(`/api/accounts/${detail.id}/regenerate-key`, { method: 'POST' });
    if (res.ok) {
      setNumNotice(t.accounts.urlRegenerated);
      await loadDetail(detail.id);
      await loadAccounts();
    }
  };

  const handleResetPassword = async () => {
    if (!detail || newPassword.length < 6) {
      setNumNotice(t.auth.passShort);
      return;
    }
    const res = await apiFetch(`/api/accounts/${detail.id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ password: newPassword }),
    });
    if (res.ok) {
      setNewPassword('');
      setNumNotice(t.accounts.passUpdated);
    }
  };

  const handleDeleteAccount = async () => {
    if (!detail) return;
    if (!confirmDelete) {
      setConfirmDelete(true);
      return;
    }
    setConfirmDelete(false);
    const res = await apiFetch(`/api/accounts/${detail.id}`, { method: 'DELETE' });
    if (res.ok) {
      setSelectedId(null);
      setDetail(null);
      await loadAccounts();
      onAccountsChanged();
    }
  };

  const filteredNumbers = useMemo(() => {
    if (!detail) return [];
    const q = numSearch.trim();
    if (!q) return detail.numbers;
    return detail.numbers.filter((n) => n.includes(q));
  }, [detail, numSearch]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">
            {t.accounts.heading}
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t.accounts.sub}</p>
        </div>
        <button
          type="button"
          onClick={() => setShowCreate((v) => !v)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-medium text-white transition-colors hover:bg-slate-800 dark:bg-teal-600 dark:hover:bg-teal-500"
        >
          <Plus className="h-3.5 w-3.5" />
          <span>{t.accounts.createBtn}</span>
        </button>
      </div>

      {showCreate && (
        <form
          onSubmit={handleCreate}
          className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"
        >
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                {t.accounts.nameLabel}
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder={t.accounts.namePlaceholder}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                {t.accounts.usernameLabel}
              </label>
              <input
                type="text"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder={t.accounts.usernamePlaceholder}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                {t.accounts.passwordLabel}
              </label>
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={t.accounts.passwordPlaceholder}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                {t.accounts.notesLabel}
              </label>
              <input
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
          </div>
          {createErr && (
            <p className="mt-3 text-xs font-medium text-rose-600 dark:text-rose-400">{createErr}</p>
          )}
          <div className="mt-4 flex items-center gap-2">
            <button
              type="submit"
              disabled={creating}
              className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-60 dark:bg-teal-600 dark:hover:bg-teal-500"
            >
              {t.accounts.saveCreate}
            </button>
            <button
              type="button"
              onClick={() => setShowCreate(false)}
              className="rounded-lg border border-slate-200 px-3.5 py-2 text-xs font-medium text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              {t.accounts.cancel}
            </button>
          </div>
        </form>
      )}

      {!loading && accounts.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center dark:border-slate-700 dark:bg-slate-900">
          <Users className="mx-auto h-7 w-7 text-slate-400" />
          <h3 className="mt-3 text-sm font-semibold text-slate-900 dark:text-slate-100">
            {t.accounts.emptyTitle}
          </h3>
          <p className="mx-auto mt-1 max-w-md text-xs text-slate-500 dark:text-slate-400">
            {t.accounts.emptyDesc}
          </p>
        </div>
      ) : (
        <div className="grid gap-5 lg:grid-cols-12">
          <div className={`space-y-3 ${detail ? 'lg:col-span-5' : 'lg:col-span-12'}`}>
            <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 bg-slate-50/70 text-[11px] font-medium uppercase tracking-wider text-slate-500 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-400">
                  <tr>
                    <th className="px-4 py-2.5">{t.accounts.nameLabel}</th>
                    <th className="px-4 py-2.5 text-right">{t.accounts.numbersCount}</th>
                    <th className="px-4 py-2.5 text-right">{t.accounts.otpsCount}</th>
                    <th className="px-4 py-2.5 text-right">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
                  {accounts.map((acc) => {
                    const isSelected = acc.id === selectedId;
                    const feedUrl = `${origin}/api/feed/${acc.feedKey}`;
                    return (
                      <tr
                        key={acc.id}
                        onClick={() => setSelectedId(acc.id)}
                        className={`cursor-pointer transition-colors ${
                          isSelected
                            ? 'bg-teal-50/70 dark:bg-teal-950/30'
                            : 'hover:bg-slate-50 dark:hover:bg-slate-800/50'
                        }`}
                      >
                        <td className="px-4 py-3">
                          <div className="font-medium text-slate-900 dark:text-slate-100">{acc.name}</div>
                          <div className="mt-0.5 flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                            <span className="font-mono">{acc.username}</span>
                            <span onClick={(e) => e.stopPropagation()}>
                              <CopyButton
                                value={feedUrl}
                                variant="icon"
                                label={t.topbar.copyUrl}
                                copiedLabel={t.topbar.copied}
                              />
                            </span>
                          </div>
                        </td>
                        <td className="px-4 py-3 text-right font-mono text-xs tabular-nums text-slate-700 dark:text-slate-300">
                          {acc.numbersCount}
                        </td>
                        <td className="px-4 py-3 text-right font-mono text-xs tabular-nums text-slate-700 dark:text-slate-300">
                          {acc.otpsCount}
                        </td>
                        <td className="px-4 py-3 text-right" onClick={(e) => e.stopPropagation()}>
                          <button
                            type="button"
                            onClick={() => void handleToggleActive(acc)}
                            className={`text-xs font-medium underline-offset-2 hover:underline ${
                              acc.active
                                ? 'text-emerald-700 dark:text-emerald-400'
                                : 'text-slate-400 dark:text-slate-500'
                            }`}
                          >
                            {acc.active ? t.accounts.active : t.accounts.disabled}
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {detail && (
            <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 lg:col-span-7 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">{detail.name}</h2>
                  <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                    <span className="font-mono">{detail.username}</span>
                    {detail.notes ? ` · ${detail.notes}` : ''}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => onOpenDocsForAccount(detail.id)}
                    className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                  >
                    {t.feed.openDocs}
                  </button>
                  <button
                    type="button"
                    onClick={() => setSelectedId(null)}
                    aria-label={t.panels.close}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              </div>

              {/* Unique API URL */}
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 dark:border-slate-800 dark:bg-slate-950">
                <div className="mb-1.5 flex items-center justify-between gap-2">
                  <span className="text-xs font-medium text-slate-700 dark:text-slate-300">
                    {t.accounts.apiUrlLabel}
                  </span>
                  <button
                    type="button"
                    onClick={() => void handleRegenerateKey()}
                    className="inline-flex items-center gap-1 text-xs font-medium text-amber-700 hover:underline dark:text-amber-400"
                  >
                    <RefreshCw className="h-3 w-3" />
                    <span>{confirmRegen ? t.accounts.regenerateConfirm : t.accounts.regenerate}</span>
                  </button>
                </div>
                <div className="flex items-center gap-2">
                  <code className="flex-1 overflow-x-auto whitespace-nowrap rounded-md border border-slate-200 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-teal-300">
                    {`${origin}/api/feed/${detail.feedKey}`}
                  </code>
                  <CopyButton
                    value={`${origin}/api/feed/${detail.feedKey}`}
                    variant="primary"
                    label={t.topbar.copyUrl}
                    copiedLabel={t.topbar.copied}
                  />
                </div>
              </div>

              {numNotice && (
                <div className="rounded-lg border border-teal-200 bg-teal-50 px-3 py-2 text-xs font-medium text-teal-800 dark:border-teal-900/60 dark:bg-teal-950/40 dark:text-teal-300">
                  {numNotice}
                </div>
              )}

              {/* Numbers manager */}
              <div className="space-y-3 border-t border-slate-100 pt-4 dark:border-slate-800">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                    {t.accounts.manageNumbers} ({detail.numbers.length})
                  </h3>
                  <div className="flex items-center gap-2">
                    <input
                      ref={fileInputRef}
                      type="file"
                      accept=".txt,.csv,text/plain"
                      onChange={handleFileUpload}
                      className="hidden"
                    />
                    <button
                      type="button"
                      onClick={() => fileInputRef.current?.click()}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                    >
                      <Upload className="h-3.5 w-3.5" />
                      <span>{t.accounts.uploadTxt}</span>
                    </button>
                    {detail.numbers.length > 0 && (
                      <>
                        <button
                          type="button"
                          onClick={() => void handleExportTxt()}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                        >
                          <Download className="h-3.5 w-3.5" />
                          <span>{t.accounts.exportTxt}</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => void handleClearNumbers()}
                          className="rounded-lg border border-rose-200 px-2.5 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-50 dark:border-rose-900/60 dark:text-rose-400 dark:hover:bg-rose-950/40"
                        >
                          {confirmClearNums ? t.accounts.deleteConfirm : t.accounts.clearNumbersBtn}
                        </button>
                      </>
                    )}
                  </div>
                </div>

                <div>
                  <label className="mb-1 block text-xs text-slate-600 dark:text-slate-400">
                    {t.accounts.bulkAddLabel}
                  </label>
                  <textarea
                    rows={3}
                    value={bulkText}
                    onChange={(e) => setBulkText(e.target.value)}
                    placeholder={t.accounts.bulkAddPlaceholder}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                  />
                  <div className="mt-2 flex justify-end">
                    <button
                      type="button"
                      disabled={savingNums || !bulkText.trim()}
                      onClick={() => void handleAddNumbers()}
                      className="rounded-lg bg-slate-900 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50 dark:bg-teal-600 dark:hover:bg-teal-500"
                    >
                      {t.accounts.addNumbersBtn}
                    </button>
                  </div>
                </div>

                <div className="relative">
                  <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
                  <input
                    type="text"
                    value={numSearch}
                    onChange={(e) => setNumSearch(e.target.value)}
                    placeholder={t.accounts.searchNumPlaceholder}
                    className="w-full rounded-lg border border-slate-200 bg-slate-50 py-1.5 pl-8 pr-3 font-mono text-xs outline-none focus:border-teal-600 dark:border-slate-800 dark:bg-slate-950"
                  />
                </div>

                <div className="max-h-56 overflow-y-auto rounded-lg border border-slate-200 dark:border-slate-800">
                  {filteredNumbers.length === 0 ? (
                    <p className="px-4 py-6 text-center text-xs text-slate-500 dark:text-slate-400">
                      {t.accounts.noNumbers}
                    </p>
                  ) : (
                    <ul className="divide-y divide-slate-100 dark:divide-slate-800/80">
                      {filteredNumbers.map((num) => (
                        <li
                          key={num}
                          className="flex items-center justify-between px-3 py-1.5 text-xs hover:bg-slate-50 dark:hover:bg-slate-800/40"
                        >
                          <span className="font-mono text-slate-800 dark:text-slate-200">{num}</span>
                          <div className="flex items-center gap-1">
                            <CopyButton value={num} variant="icon" copiedLabel={t.topbar.copied} />
                            <button
                              type="button"
                              onClick={() => void handleRemoveNumber(num)}
                              aria-label={t.feed.delete}
                              className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/40 dark:hover:text-rose-400"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>

              {/* Password reset & Delete */}
              <div className="flex flex-wrap items-end justify-between gap-4 border-t border-slate-100 pt-4 dark:border-slate-800">
                <div className="flex flex-wrap items-end gap-2">
                  <div>
                    <label className="mb-1 flex items-center gap-1 text-xs font-medium text-slate-600 dark:text-slate-400">
                      <KeyRound className="h-3 w-3" />
                      <span>{t.accounts.resetPass}</span>
                    </label>
                    <input
                      type="password"
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                      placeholder={t.accounts.newPassPlaceholder}
                      className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                    />
                  </div>
                  <button
                    type="button"
                    onClick={() => void handleResetPassword()}
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                  >
                    {t.accounts.updatePass}
                  </button>
                </div>

                <button
                  type="button"
                  onClick={() => void handleDeleteAccount()}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 px-3 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-50 dark:border-rose-900/60 dark:text-rose-400 dark:hover:bg-rose-950/40"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  <span>{confirmDelete ? t.accounts.deleteConfirm : t.accounts.deleteAcc}</span>
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
