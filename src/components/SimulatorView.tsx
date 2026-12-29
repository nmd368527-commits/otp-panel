import { useMemo, useState, type FormEvent } from 'react';
import { Send } from 'lucide-react';
import { getCopy } from '../lib/i18n';
import { detectCountry, detectService, extractOtpCode } from '../shared/otpParser';
import type { Language, OtpRecord } from '../shared/types';

interface SimulatorViewProps {
  lang: Language;
  apiFetch: (input: string, init?: RequestInit) => Promise<Response>;
  onSent: (record: OtpRecord) => void;
  onOpenFeed: () => void;
}

const PRESETS = [
  { label: 'WhatsApp (BD)', number: '8801712345678', message: 'Your WhatsApp code: 482-910. Do not share this code.' },
  { label: 'Facebook (US)', number: '14155550198', message: 'FB-938214 is your Facebook confirmation code.' },
  { label: 'Telegram (IN)', number: '919876543210', message: 'Telegram code: 72649. You can also tap on this link.' },
];

export function SimulatorView({ lang, apiFetch, onSent, onOpenFeed }: SimulatorViewProps) {
  const t = getCopy(lang);
  const [number, setNumber] = useState(PRESETS[0].number);
  const [message, setMessage] = useState(PRESETS[0].message);
  const [service, setService] = useState('');
  const [sending, setSending] = useState(false);
  const [result, setResult] = useState<{ ok: boolean; record?: OtpRecord; error?: string } | null>(null);

  const preview = useMemo(() => {
    const otp = extractOtpCode(message);
    const detectedService = detectService(message, service || undefined);
    const country = detectCountry(number);
    return { otp, service: detectedService, country };
  }, [number, message, service]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSending(true);
    setResult(null);
    try {
      const res = await apiFetch('/api/simulator/push', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          number: number.trim(),
          message: message.trim(),
          service: service.trim() || undefined,
        }),
      });
      const json = await res.json().catch(() => ({}));
      if (!res.ok) {
        setResult({ ok: false, error: json.error || 'Push failed' });
        return;
      }
      setResult({ ok: true, record: json.record });
      if (json.record) onSent(json.record);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">
          {t.simulator.heading}
        </h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{t.simulator.sub}</p>
      </div>

      <div className="grid gap-5 lg:grid-cols-12">
        <form
          onSubmit={handleSubmit}
          className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 lg:col-span-7 dark:border-slate-800 dark:bg-slate-900"
        >
          <div>
            <span className="mb-2 block text-xs font-medium text-slate-500 dark:text-slate-400">
              {t.simulator.presetsLabel}
            </span>
            <div className="flex flex-wrap gap-2">
              {PRESETS.map((p) => (
                <button
                  key={p.label}
                  type="button"
                  onClick={() => {
                    setNumber(p.number);
                    setMessage(p.message);
                  }}
                  className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200 dark:hover:bg-slate-800"
                >
                  {p.label}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              {t.simulator.numberLabel}
            </label>
            <input
              type="text"
              required
              value={number}
              onChange={(e) => setNumber(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              {t.simulator.messageLabel}
            </label>
            <textarea
              rows={3}
              required
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              {t.simulator.serviceLabel}
            </label>
            <input
              type="text"
              value={service}
              onChange={(e) => setService(e.target.value)}
              placeholder="WhatsApp, Facebook..."
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-teal-600 dark:border-slate-700 dark:bg-slate-950"
            />
          </div>

          <button
            type="submit"
            disabled={sending}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-60 dark:bg-teal-600 dark:hover:bg-teal-500"
          >
            <Send className="h-3.5 w-3.5" />
            <span>{sending ? t.simulator.sending : t.simulator.sendBtn}</span>
          </button>

          {result && (
            <div
              className={`rounded-lg border px-3.5 py-2.5 text-xs ${
                result.ok
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-300'
                  : 'border-rose-200 bg-rose-50 text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300'
              }`}
            >
              {result.ok && result.record ? (
                <div className="space-y-1">
                  <div className="font-semibold">
                    OTP {result.record.otp} → {result.record.service} ({result.record.number})
                  </div>
                  <div>
                    {t.simulator.routedTo}:{' '}
                    {result.record.matchedAccountNames.length > 0
                      ? result.record.matchedAccountNames.join(', ')
                      : t.simulator.noMatch}
                  </div>
                  <button
                    type="button"
                    onClick={onOpenFeed}
                    className="mt-1 inline-block font-medium underline"
                  >
                    {t.simulator.viewFeed}
                  </button>
                </div>
              ) : (
                result.error
              )}
            </div>
          )}
        </form>

        <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 lg:col-span-5 dark:border-slate-800 dark:bg-slate-900">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
            {t.simulator.previewTitle}
          </h2>
          <dl className="divide-y divide-slate-100 text-xs dark:divide-slate-800">
            <div className="flex items-center justify-between py-3">
              <dt className="text-slate-500 dark:text-slate-400">{t.simulator.detectedOtp}</dt>
              <dd className="font-mono text-base font-semibold text-teal-700 dark:text-teal-300">
                {preview.otp || t.simulator.none}
              </dd>
            </div>
            <div className="flex items-center justify-between py-3">
              <dt className="text-slate-500 dark:text-slate-400">{t.simulator.detectedService}</dt>
              <dd className="font-medium text-slate-800 dark:text-slate-200">{preview.service}</dd>
            </div>
            <div className="flex items-center justify-between py-3">
              <dt className="text-slate-500 dark:text-slate-400">{t.simulator.detectedCountry}</dt>
              <dd className="font-medium text-slate-800 dark:text-slate-200">
                {preview.country.flag} {preview.country.name} ({preview.country.iso})
              </dd>
            </div>
          </dl>
        </div>
      </div>
    </div>
  );
}
