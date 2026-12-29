import { useState, type FormEvent } from 'react';
import { getCopy } from '../lib/i18n';
import type { FeedFormat, Language, PanelSettings } from '../shared/types';

interface SettingsViewProps {
  lang: Language;
  settings: PanelSettings;
  envManagedAdmin: boolean;
  apiFetch: (input: string, init?: RequestInit) => Promise<Response>;
  onSaved: (next: PanelSettings) => void;
  onCleared: () => void;
}

export function SettingsView({
  lang,
  settings,
  envManagedAdmin,
  apiFetch,
  onSaved,
  onCleared,
}: SettingsViewProps) {
  const t = getCopy(lang);
  const [form, setForm] = useState<PanelSettings>(settings);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');

  // Admin password change
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [passMsg, setPassMsg] = useState('');
  const [passOk, setPassOk] = useState(false);

  // Two-step destructive clears
  const [confirmOld, setConfirmOld] = useState(false);
  const [confirmAll, setConfirmAll] = useState(false);
  const [clearMsg, setClearMsg] = useState('');

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSavedMsg('');
    try {
      const res = await apiFetch('/api/settings', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      });
      if (res.ok) {
        const next = (await res.json()) as PanelSettings;
        setForm(next);
        onSaved(next);
        setSavedMsg(t.settings.saved);
      }
    } finally {
      setSaving(false);
    }
  };

  const handlePasswordChange = async (e: FormEvent) => {
    e.preventDefault();
    setPassMsg('');
    const res = await apiFetch('/api/auth/change-password', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ currentPassword, newPassword }),
    });
    if (res.ok) {
      setPassOk(true);
      setPassMsg(t.settings.passChanged);
      setCurrentPassword('');
      setNewPassword('');
    } else {
      setPassOk(false);
      setPassMsg(t.settings.passError);
    }
  };

  const handleClear = async (olderThanHours?: number) => {
    const isAll = !olderThanHours;
    if (isAll && !confirmAll) {
      setConfirmAll(true);
      setConfirmOld(false);
      return;
    }
    if (!isAll && !confirmOld) {
      setConfirmOld(true);
      setConfirmAll(false);
      return;
    }
    setConfirmAll(false);
    setConfirmOld(false);
    const res = await apiFetch('/api/otps/clear', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(olderThanHours ? { olderThanHours } : {}),
    });
    if (res.ok) {
      const json = await res.json();
      setClearMsg(`${t.settings.clearedMsg} (${json.removed})`);
      onCleared();
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">
          {t.settings.heading}
        </h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t.settings.sub}</p>
      </div>

      <form
        onSubmit={handleSave}
        className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"
      >
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              {t.settings.panelName}
            </label>
            <input
              type="text"
              value={form.panelName}
              onChange={(e) => setForm({ ...form, panelName: e.target.value })}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              {t.settings.defaultFormat}
            </label>
            <select
              value={form.defaultFormat}
              onChange={(e) => setForm({ ...form, defaultFormat: e.target.value as FeedFormat })}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
            >
              <option value="standard">Standard JSON</option>
              <option value="array">JSON Array</option>
              <option value="stex">Stex / Voltx</option>
              <option value="basha">Basha API</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              {t.settings.maxRecords}
            </label>
            <input
              type="number"
              min={50}
              max={20000}
              value={form.maxRecords}
              onChange={(e) => setForm({ ...form, maxRecords: Number(e.target.value) })}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              {t.settings.dedupWindow}
            </label>
            <input
              type="number"
              min={0}
              max={3600}
              value={form.dedupWindowSec}
              onChange={(e) => setForm({ ...form, dedupWindowSec: Number(e.target.value) })}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
            />
          </div>
        </div>

        <label className="flex cursor-pointer items-start gap-2.5 pt-1 text-xs text-slate-700 dark:text-slate-300">
          <input
            type="checkbox"
            checked={form.maskPublicNumbers}
            onChange={(e) => setForm({ ...form, maskPublicNumbers: e.target.checked })}
            className="mt-0.5 accent-teal-600"
          />
          <span>
            <span className="block font-medium">{t.settings.maskNumbers}</span>
            <span className="block text-slate-500 dark:text-slate-400">{t.settings.maskHint}</span>
          </span>
        </label>

        <div className="flex items-center gap-3 pt-1">
          <button
            type="submit"
            disabled={saving}
            className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-60 dark:bg-teal-600 dark:hover:bg-teal-500"
          >
            {t.settings.saveBtn}
          </button>
          {savedMsg && <span className="text-xs font-medium text-emerald-700 dark:text-emerald-400">{savedMsg}</span>}
        </div>
      </form>

      {/* Admin Password Change */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
          {t.settings.passSectionTitle}
        </h2>
        {envManagedAdmin ? (
          <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">{t.settings.passEnvLocked}</p>
        ) : (
          <form onSubmit={handlePasswordChange} className="mt-3 space-y-3">
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  {t.settings.currentPass}
                </label>
                <input
                  type="password"
                  required
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  {t.settings.newPass}
                </label>
                <input
                  type="password"
                  required
                  minLength={6}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
            </div>
            <div className="flex items-center gap-3">
              <button
                type="submit"
                className="rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                {t.settings.changePassBtn}
              </button>
              {passMsg && (
                <span
                  className={`text-xs font-medium ${
                    passOk ? 'text-emerald-700 dark:text-emerald-400' : 'text-rose-600 dark:text-rose-400'
                  }`}
                >
                  {passMsg}
                </span>
              )}
            </div>
          </form>
        )}
      </div>

      {/* Data Management */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
          {t.settings.dangerTitle}
        </h2>
        <div className="mt-3 flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => void handleClear(24)}
            className="rounded-lg border border-amber-300 px-3.5 py-2 text-xs font-medium text-amber-800 hover:bg-amber-50 dark:border-amber-800 dark:text-amber-300 dark:hover:bg-amber-950/30"
          >
            {confirmOld ? t.settings.confirmClear : t.settings.clearOld}
          </button>
          <button
            type="button"
            onClick={() => void handleClear()}
            className="rounded-lg border border-rose-300 px-3.5 py-2 text-xs font-medium text-rose-700 hover:bg-rose-50 dark:border-rose-800 dark:text-rose-400 dark:hover:bg-rose-950/30"
          >
            {confirmAll ? t.settings.confirmClear : t.settings.clearAll}
          </button>
          {clearMsg && <span className="text-xs font-medium text-slate-600 dark:text-slate-400">{clearMsg}</span>}
        </div>
      </div>
    </div>
  );
}
