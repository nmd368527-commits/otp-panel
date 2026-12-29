import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Activity, Globe, Plus, Power, Trash2, X } from 'lucide-react';
import { getCopy } from '../lib/i18n';
import type { Language, PanelType, UpstreamPanelPublic } from '../shared/types';

interface PanelsViewProps {
  lang: Language;
  apiFetch: (input: string, init?: RequestInit) => Promise<Response>;
  onPanelsChanged: () => void;
}

interface TestSample {
  number: string;
  otp: string;
  service: string;
  message: string;
}

interface TestResultState {
  panelName: string;
  ok: boolean;
  httpStatus?: number;
  fetchedCount?: number;
  samples?: TestSample[];
  error?: string;
}

export function PanelsView({ lang, apiFetch, onPanelsChanged }: PanelsViewProps) {
  const t = getCopy(lang);
  const [panels, setPanels] = useState<UpstreamPanelPublic[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [testingId, setTestingId] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<TestResultState | null>(null);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);

  // Form fields
  const [name, setName] = useState('');
  const [type, setType] = useState<PanelType>('api');
  const [apiUrl, setApiUrl] = useState('');
  const [fullApiUrl, setFullApiUrl] = useState('');
  const [token, setToken] = useState('');
  const [recordsLimit, setRecordsLimit] = useState(0);
  const [pollIntervalSec, setPollIntervalSec] = useState(5);
  const [loginUrl, setLoginUrl] = useState('');
  const [loginUsername, setLoginUsername] = useState('');
  const [loginPassword, setLoginPassword] = useState('');
  const [msgLink, setMsgLink] = useState('');
  const [numColName, setNumColName] = useState('Number');
  const [numColIdx, setNumColIdx] = useState(2);
  const [msgColName, setMsgColName] = useState('Message');
  const [msgColIdx, setMsgColIdx] = useState(3);

  const loadPanels = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiFetch('/api/panels');
      if (res.ok) {
        const json = await res.json();
        setPanels(json.data || []);
      }
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    void loadPanels();
    const timer = setInterval(() => void loadPanels(), 8000);
    return () => clearInterval(timer);
  }, [loadPanels]);

  const resetForm = () => {
    setEditingId(null);
    setName('');
    setType('api');
    setApiUrl('');
    setFullApiUrl('');
    setToken('');
    setRecordsLimit(0);
    setPollIntervalSec(5);
    setLoginUrl('');
    setLoginUsername('');
    setLoginPassword('');
    setMsgLink('');
    setNumColName('Number');
    setNumColIdx(2);
    setMsgColName('Message');
    setMsgColIdx(3);
    setFormError('');
  };

  const openEdit = (p: UpstreamPanelPublic) => {
    setEditingId(p.id);
    setName(p.name);
    setType(p.type);
    setApiUrl(p.apiUrl);
    setFullApiUrl(p.fullApiUrl);
    setToken('');
    setRecordsLimit(p.recordsLimit);
    setPollIntervalSec(p.pollIntervalSec);
    setLoginUrl(p.loginUrl);
    setLoginUsername(p.loginUsername);
    setLoginPassword('');
    setMsgLink(p.msgLink);
    setNumColName(p.numColName);
    setNumColIdx(p.numColIdx);
    setMsgColName(p.msgColName);
    setMsgColIdx(p.msgColIdx);
    setFormError('');
    setShowForm(true);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setFormError('');
    setSaving(true);
    try {
      const payload = {
        name: name.trim(),
        type,
        apiUrl: apiUrl.trim(),
        fullApiUrl: fullApiUrl.trim(),
        token: token.trim(),
        recordsLimit: Number(recordsLimit) || 0,
        pollIntervalSec: Math.max(2, Number(pollIntervalSec) || 5),
        loginUrl: loginUrl.trim(),
        loginUsername: loginUsername.trim(),
        loginPassword,
        msgLink: msgLink.trim(),
        numColName: numColName.trim() || 'Number',
        numColIdx: Math.max(1, Number(numColIdx) || 2),
        msgColName: msgColName.trim() || 'Message',
        msgColIdx: Math.max(1, Number(msgColIdx) || 3),
      };
      const res = await apiFetch(editingId ? `/api/panels/${editingId}` : '/api/panels', {
        method: editingId ? 'PATCH' : 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const json = await res.json().catch(() => ({}));
      if (!res.ok) {
        setFormError(json.error || 'Failed to save panel');
        return;
      }
      resetForm();
      setShowForm(false);
      await loadPanels();
      onPanelsChanged();
    } finally {
      setSaving(false);
    }
  };

  const handleToggle = async (p: UpstreamPanelPublic) => {
    const res = await apiFetch(`/api/panels/${p.id}/toggle`, { method: 'POST' });
    if (res.ok) {
      await loadPanels();
      onPanelsChanged();
    }
  };

  const handleTest = async (p: UpstreamPanelPublic) => {
    setTestingId(p.id);
    setTestResult(null);
    try {
      const res = await apiFetch(`/api/panels/${p.id}/test`, { method: 'POST' });
      const json = await res.json().catch(() => ({}));
      setTestResult({
        panelName: p.name,
        ok: Boolean(res.ok && json.ok),
        httpStatus: json.httpStatus,
        fetchedCount: json.fetchedCount,
        samples: json.samples || [],
        error: json.error,
      });
      await loadPanels();
    } finally {
      setTestingId(null);
    }
  };

  const handleDelete = async (id: string) => {
    if (confirmDeleteId !== id) {
      setConfirmDeleteId(id);
      return;
    }
    setConfirmDeleteId(null);
    const res = await apiFetch(`/api/panels/${id}`, { method: 'DELETE' });
    if (res.ok) {
      await loadPanels();
      onPanelsChanged();
    }
  };

  const typeLabel = (pt: PanelType) => {
    if (pt === 'basha') return t.panels.typeBasha;
    if (pt === 'captcha') return t.panels.typeCaptcha;
    return t.panels.typeApi;
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">
            {t.panels.heading}
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-600 dark:text-slate-400">{t.panels.sub}</p>
        </div>
        <button
          type="button"
          onClick={() => {
            resetForm();
            setShowForm((v) => !v);
          }}
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-medium text-white hover:bg-slate-800 dark:bg-teal-600 dark:hover:bg-teal-500"
        >
          <Plus className="h-3.5 w-3.5" />
          <span>{t.panels.addBtn}</span>
        </button>
      </div>

      {showForm && (
        <form
          onSubmit={handleSubmit}
          className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"
        >
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="lg:col-span-2">
              <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                {t.panels.nameLabel}
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Main API Panel"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                {t.panels.typeLabel}
              </label>
              <select
                value={type}
                onChange={(e) => setType(e.target.value as PanelType)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
              >
                <option value="api">{t.panels.typeApi}</option>
                <option value="basha">{t.panels.typeBasha}</option>
                <option value="captcha">{t.panels.typeCaptcha}</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                {t.panels.pollLabel}
              </label>
              <input
                type="number"
                min={2}
                max={300}
                value={pollIntervalSec}
                onChange={(e) => setPollIntervalSec(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
          </div>

          {type === 'api' && (
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  {t.panels.fullApiUrlLabel}
                </label>
                <input
                  type="url"
                  value={fullApiUrl}
                  onChange={(e) => setFullApiUrl(e.target.value)}
                  placeholder="https://example.com/api/v1/otp?token=..."
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  {t.panels.apiUrlLabel}
                </label>
                <input
                  type="url"
                  value={apiUrl}
                  onChange={(e) => setApiUrl(e.target.value)}
                  placeholder="https://example.com/api/sms"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                    {t.panels.tokenLabel}
                  </label>
                  <input
                    type="password"
                    value={token}
                    onChange={(e) => setToken(e.target.value)}
                    placeholder={editingId ? '••••••••' : ''}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                    {t.panels.recordsLabel}
                  </label>
                  <input
                    type="number"
                    min={0}
                    max={5000}
                    value={recordsLimit}
                    onChange={(e) => setRecordsLimit(Number(e.target.value))}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>
              </div>
            </div>
          )}

          {type === 'basha' && (
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  {t.panels.tokenLabel}
                </label>
                <input
                  type="password"
                  required={!editingId}
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  placeholder={editingId ? '••••••••' : 'Bearer token'}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  {t.panels.apiUrlLabel}
                </label>
                <input
                  type="url"
                  value={apiUrl}
                  onChange={(e) => setApiUrl(e.target.value)}
                  placeholder="https://basha.cc/api/legacy/recent-sms?limit=50"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
            </div>
          )}

          {type === 'captcha' && (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="lg:col-span-2">
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  {t.panels.loginUrlLabel}
                </label>
                <input
                  type="url"
                  required
                  value={loginUrl}
                  onChange={(e) => setLoginUrl(e.target.value)}
                  placeholder="https://panel.example.com/login"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  {t.panels.loginUserLabel}
                </label>
                <input
                  type="text"
                  value={loginUsername}
                  onChange={(e) => setLoginUsername(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  {t.panels.loginPassLabel}
                </label>
                <input
                  type="password"
                  value={loginPassword}
                  onChange={(e) => setLoginPassword(e.target.value)}
                  placeholder={editingId ? '••••••••' : ''}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
              <div className="lg:col-span-2">
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  {t.panels.msgLinkLabel}
                </label>
                <input
                  type="url"
                  required
                  value={msgLink}
                  onChange={(e) => setMsgLink(e.target.value)}
                  placeholder="https://panel.example.com/agent/SMSCDRStats"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  {t.panels.numColLabel}
                </label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={numColName}
                    onChange={(e) => setNumColName(e.target.value)}
                    className="flex-1 rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                  />
                  <input
                    type="number"
                    min={1}
                    max={20}
                    value={numColIdx}
                    onChange={(e) => setNumColIdx(Number(e.target.value))}
                    className="w-16 rounded-lg border border-slate-300 bg-white px-2 py-2 font-mono text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                  {t.panels.msgColLabel}
                </label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={msgColName}
                    onChange={(e) => setMsgColName(e.target.value)}
                    className="flex-1 rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                  />
                  <input
                    type="number"
                    min={1}
                    max={20}
                    value={msgColIdx}
                    onChange={(e) => setMsgColIdx(Number(e.target.value))}
                    className="w-16 rounded-lg border border-slate-300 bg-white px-2 py-2 font-mono text-xs outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>
              </div>
            </div>
          )}

          {formError && (
            <p className="text-xs font-medium text-rose-600 dark:text-rose-400">{formError}</p>
          )}

          <div className="flex items-center gap-2 pt-1">
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-60 dark:bg-teal-600 dark:hover:bg-teal-500"
            >
              {editingId ? t.panels.updateBtn : t.panels.saveBtn}
            </button>
            <button
              type="button"
              onClick={() => {
                resetForm();
                setShowForm(false);
              }}
              className="rounded-lg border border-slate-200 px-3.5 py-2 text-xs font-medium text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              {t.accounts.cancel}
            </button>
          </div>
        </form>
      )}

      {testResult && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-3 flex items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                {t.panels.testResultTitle}: {testResult.panelName}
              </h3>
              <p
                className={`mt-0.5 text-xs ${
                  testResult.ok ? 'text-emerald-700 dark:text-emerald-400' : 'text-rose-600 dark:text-rose-400'
                }`}
              >
                {testResult.ok
                  ? `HTTP ${testResult.httpStatus} · ${testResult.fetchedCount} OTP(s) parsed`
                  : testResult.error}
              </p>
            </div>
            <button
              type="button"
              onClick={() => setTestResult(null)}
              className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
          {testResult.ok && testResult.samples && testResult.samples.length > 0 && (
            <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-500 dark:bg-slate-950 dark:text-slate-400">
                  <tr>
                    <th className="px-3 py-2">{t.feed.cols.number}</th>
                    <th className="px-3 py-2">{t.feed.cols.otp}</th>
                    <th className="px-3 py-2">{t.feed.cols.service}</th>
                    <th className="px-3 py-2">{t.feed.messageLabel}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {testResult.samples.map((s, idx) => (
                    <tr key={`${s.number}-${s.otp}-${idx}`}>
                      <td className="px-3 py-2 font-mono">{s.number}</td>
                      <td className="px-3 py-2 font-mono font-semibold text-teal-700 dark:text-teal-300">{s.otp}</td>
                      <td className="px-3 py-2">{s.service}</td>
                      <td className="max-w-xs truncate px-3 py-2 text-slate-600 dark:text-slate-400">
                        {s.message}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {!loading && panels.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center dark:border-slate-700 dark:bg-slate-900">
          <Globe className="mx-auto h-7 w-7 text-slate-400" />
          <h3 className="mt-3 text-sm font-semibold text-slate-900 dark:text-slate-100">
            {t.panels.emptyTitle}
          </h3>
          <p className="mx-auto mt-1 max-w-md text-xs text-slate-500 dark:text-slate-400">
            {t.panels.emptyDesc}
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50/70 text-[11px] font-medium uppercase tracking-wider text-slate-500 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-400">
              <tr>
                <th className="px-4 py-2.5">{t.panels.nameLabel}</th>
                <th className="px-4 py-2.5">{t.panels.typeLabel}</th>
                <th className="px-4 py-2.5">{t.panels.lastStatus}</th>
                <th className="px-4 py-2.5 text-right">{t.panels.captured}</th>
                <th className="px-4 py-2.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
              {panels.map((p) => {
                const isErr = p.lastStatus.toLowerCase().includes('error');
                return (
                  <tr key={p.id} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-900 dark:text-slate-100">{p.name}</div>
                      <div className="mt-0.5 max-w-xs truncate font-mono text-[11px] text-slate-500 dark:text-slate-400">
                        {p.type === 'captcha' ? p.msgLink : p.fullApiUrl || p.apiUrl || 'https://basha.cc/api/legacy/recent-sms'}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600 dark:text-slate-300">
                      {typeLabel(p.type)} · {p.pollIntervalSec}s
                    </td>
                    <td className="px-4 py-3 text-xs">
                      <span
                        className={
                          isErr
                            ? 'text-rose-600 dark:text-rose-400'
                            : p.status === 'ON'
                              ? 'text-emerald-700 dark:text-emerald-400'
                              : 'text-slate-500 dark:text-slate-400'
                        }
                      >
                        {p.status} · {p.lastStatus}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-xs tabular-nums text-slate-700 dark:text-slate-200">
                      {p.totalCaptured}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          type="button"
                          onClick={() => void handleToggle(p)}
                          className={`inline-flex items-center gap-1 rounded-md border px-2 py-1 text-xs font-medium ${
                            p.status === 'ON'
                              ? 'border-emerald-200 text-emerald-700 hover:bg-emerald-50 dark:border-emerald-900/60 dark:text-emerald-400 dark:hover:bg-emerald-950/30'
                              : 'border-slate-200 text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800'
                          }`}
                        >
                          <Power className="h-3 w-3" />
                          <span>{p.status === 'ON' ? t.panels.turnOff : t.panels.turnOn}</span>
                        </button>
                        <button
                          type="button"
                          disabled={testingId === p.id}
                          onClick={() => void handleTest(p)}
                          className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                        >
                          <Activity className="h-3 w-3" />
                          <span>{testingId === p.id ? t.panels.testing : t.panels.test}</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => openEdit(p)}
                          className="rounded-md border border-slate-200 px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                        >
                          {t.panels.edit}
                        </button>
                        <button
                          type="button"
                          onClick={() => void handleDelete(p.id)}
                          aria-label={t.panels.delete}
                          className="rounded-md border border-rose-200 px-2 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50 dark:border-rose-900/60 dark:text-rose-400 dark:hover:bg-rose-950/30"
                        >
                          {confirmDeleteId === p.id ? t.accounts.deleteConfirm : <Trash2 className="h-3.5 w-3.5" />}
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
