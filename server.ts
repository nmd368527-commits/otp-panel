import 'dotenv/config';
import express, { type Request, type Response, type NextFunction } from 'express';
import crypto from 'crypto';
import dns from 'dns/promises';
import fs from 'fs';
import net from 'net';
import path from 'path';
import { createServer as createViteServer } from 'vite';
import {
  cleanPhoneNumber,
  detectCountry,
  detectService,
  extractDataTablesAjaxSource,
  extractOtpCode,
  maskPhoneNumber,
  parseHtmlTableResponse,
  parseJsonPanelResponse,
  samePhoneNumber,
  type ParsedPanelOtp,
} from './src/shared/otpParser';
import type {
  AuthSessionUser,
  FeedFormat,
  OtpRecord,
  OtpStats,
  PanelSettings,
  PanelType,
  PublicOtpResponse,
  SubAccountDetail,
  SubAccountPublic,
  UpstreamPanelPublic,
  UserRole,
} from './src/shared/types';

const PORT = Number(process.env.PORT) || 3000;
const IS_PROD = process.env.NODE_ENV === 'production';

const DATA_DIR = path.resolve(process.cwd(), 'data');
const AUTH_FILE = path.join(DATA_DIR, 'auth.json');
const SETTINGS_FILE = path.join(DATA_DIR, 'settings.json');
const ACCOUNTS_FILE = path.join(DATA_DIR, 'accounts.json');
const PANELS_FILE = path.join(DATA_DIR, 'panels.json');
const OTPS_FILE = path.join(DATA_DIR, 'otps.json');

const ENV_ADMIN_USERNAME = (process.env.ADMIN_USERNAME || 'admin').trim() || 'admin';
const ENV_ADMIN_PASSWORD = (process.env.ADMIN_PASSWORD || '').trim();
const SESSION_TTL_MS = 24 * 60 * 60 * 1000;
const TICKET_TTL_MS = 30 * 1000;
const MAX_FETCH_BYTES = 2 * 1024 * 1024;
const MAX_FETCH_TIMEOUT_MS = 15_000;
const MAX_REDIRECTS = 3;

interface AuthStore {
  adminUsername: string;
  adminPasswordHash: string | null;
  createdAt: number;
  updatedAt: number;
}

interface SubAccountRecord {
  id: string;
  name: string;
  username: string;
  passwordHash: string;
  feedKey: string;
  active: boolean;
  notes: string;
  numbers: string[];
  otpsCount: number;
  createdAt: number;
  lastOtpAt: number | null;
}

interface UpstreamPanelRecord {
  id: string;
  name: string;
  type: PanelType;
  status: 'ON' | 'OFF';
  apiUrl: string;
  fullApiUrl: string;
  token: string;
  recordsLimit: number;
  pollIntervalSec: number;
  // Auto Captcha Panel fields
  loginUrl: string;
  loginUsername: string;
  loginPassword: string;
  msgLink: string;
  numColName: string;
  numColIdx: number;
  msgColName: string;
  msgColIdx: number;
  // Runtime
  seeded: boolean;
  lastPollAt: number | null;
  lastOkAt: number | null;
  lastStatus: string;
  lastFetchedCount: number;
  totalCaptured: number;
  createdAt: number;
}

interface SessionEntry {
  token: string;
  user: AuthSessionUser;
  createdAt: number;
  expiresAt: number;
}

interface StreamTicketEntry {
  user: AuthSessionUser;
  expiresAt: number;
}

interface AuthedRequest extends Request {
  authUser?: AuthSessionUser;
  authToken?: string;
}

const DEFAULT_SETTINGS: PanelSettings = {
  panelName: 'OTP Panel Hub',
  maxRecords: 2000,
  dedupWindowSec: 120,
  maskPublicNumbers: false,
  defaultFormat: 'standard',
};

const DEFAULT_AUTH: AuthStore = {
  adminUsername: ENV_ADMIN_USERNAME,
  adminPasswordHash: null,
  createdAt: Date.now(),
  updatedAt: Date.now(),
};

// ---------------- Disk Helpers (atomic writes) ----------------

function ensureDataDir(): void {
  if (!fs.existsSync(DATA_DIR)) {
    fs.mkdirSync(DATA_DIR, { recursive: true });
  }
}

function readJsonFile<T>(filePath: string, fallback: T): T {
  try {
    if (!fs.existsSync(filePath)) return fallback;
    const raw = fs.readFileSync(filePath, 'utf8');
    return JSON.parse(raw) as T;
  } catch {
    return fallback;
  }
}

function writeJsonAtomic(filePath: string, data: unknown): void {
  ensureDataDir();
  const tmpPath = `${filePath}.${crypto.randomBytes(4).toString('hex')}.tmp`;
  fs.writeFileSync(tmpPath, JSON.stringify(data, null, 2), 'utf8');
  fs.renameSync(tmpPath, filePath);
}

// ---------------- Password & Token Helpers ----------------

function hashPassword(password: string): string {
  const salt = crypto.randomBytes(16).toString('hex');
  const derived = crypto.scryptSync(password, salt, 64).toString('hex');
  return `${salt}:${derived}`;
}

function verifyPasswordHash(password: string, storedHash: string | null | undefined): boolean {
  if (!storedHash || !password) return false;
  const parts = storedHash.split(':');
  if (parts.length !== 2) return false;
  const [salt, keyHex] = parts;
  try {
    const keyBuf = Buffer.from(keyHex, 'hex');
    const derived = crypto.scryptSync(password, salt, keyBuf.length);
    if (keyBuf.length !== derived.length) return false;
    return crypto.timingSafeEqual(keyBuf, derived);
  } catch {
    return false;
  }
}

function timingSafeStringEqual(a: string, b: string): boolean {
  const ha = crypto.createHash('sha256').update(a, 'utf8').digest();
  const hb = crypto.createHash('sha256').update(b, 'utf8').digest();
  return crypto.timingSafeEqual(ha, hb);
}

function generateFeedKey(): string {
  return crypto.randomBytes(16).toString('base64url');
}

function generateToken(): string {
  return crypto.randomBytes(32).toString('base64url');
}

// ---------------- In-Memory State (backed by disk JSON) ----------------

ensureDataDir();

let authStore: AuthStore = { ...DEFAULT_AUTH, ...readJsonFile<Partial<AuthStore>>(AUTH_FILE, {}) };
let settings: PanelSettings = {
  ...DEFAULT_SETTINGS,
  ...readJsonFile<Partial<PanelSettings>>(SETTINGS_FILE, {}),
};
let accounts: SubAccountRecord[] = readJsonFile<SubAccountRecord[]>(ACCOUNTS_FILE, []).filter(
  (a) => a && typeof a.id === 'string' && typeof a.username === 'string'
);
let panels: UpstreamPanelRecord[] = readJsonFile<UpstreamPanelRecord[]>(PANELS_FILE, []).filter(
  (p) => p && typeof p.id === 'string' && typeof p.name === 'string'
);
let otps: OtpRecord[] = readJsonFile<OtpRecord[]>(OTPS_FILE, []).map((o) => ({
  ...o,
  matchedAccountIds: Array.isArray(o.matchedAccountIds) ? o.matchedAccountIds : [],
  matchedAccountNames: Array.isArray(o.matchedAccountNames) ? o.matchedAccountNames : [],
}));

// Keep unique seen keys per panel in memory to avoid flooding duplicates
const panelSeenKeys = new Map<string, Set<string>>();
const panelRuntime = new Map<
  string,
  { nextPollAt: number; backoffSec: number; inFlight: boolean; cookieJar: Map<string, string> }
>();

const sessions = new Map<string, SessionEntry>();
const streamTickets = new Map<string, StreamTicketEntry>();
const sseClients = new Set<{ res: Response; user: AuthSessionUser }>();

function persistAuth(): void {
  writeJsonAtomic(AUTH_FILE, authStore);
}

function persistSettings(): void {
  writeJsonAtomic(SETTINGS_FILE, settings);
}

function persistAccounts(): void {
  writeJsonAtomic(ACCOUNTS_FILE, accounts);
}

function persistPanels(): void {
  writeJsonAtomic(PANELS_FILE, panels);
}

function persistOtps(): void {
  writeJsonAtomic(OTPS_FILE, otps);
}

// Clean expired sessions / tickets periodically
setInterval(() => {
  const now = Date.now();
  for (const [k, s] of sessions) {
    if (s.expiresAt <= now) sessions.delete(k);
  }
  for (const [k, t] of streamTickets) {
    if (t.expiresAt <= now) streamTickets.delete(k);
  }
}, 60_000).unref();

// ---------------- Auth Helpers ----------------

function isEnvManagedAdmin(): boolean {
  return ENV_ADMIN_PASSWORD.length > 0;
}

function needsBootstrap(): boolean {
  return !isEnvManagedAdmin() && !authStore.adminPasswordHash;
}

function getEffectiveAdminUsername(): string {
  return isEnvManagedAdmin() ? ENV_ADMIN_USERNAME : authStore.adminUsername || 'admin';
}

function verifyAdminCredentials(username: string, password: string): boolean {
  const expectedUser = getEffectiveAdminUsername().toLowerCase();
  if (username.trim().toLowerCase() !== expectedUser) return false;
  if (isEnvManagedAdmin()) {
    return timingSafeStringEqual(password, ENV_ADMIN_PASSWORD);
  }
  return verifyPasswordHash(password, authStore.adminPasswordHash);
}

function createSession(user: AuthSessionUser): SessionEntry {
  const token = generateToken();
  const now = Date.now();
  const entry: SessionEntry = { token, user, createdAt: now, expiresAt: now + SESSION_TTL_MS };
  sessions.set(token, entry);
  return entry;
}

function revokeSessionsForUser(role: UserRole, accountId?: string): void {
  for (const [tok, s] of sessions) {
    if (s.user.role === role && (!accountId || s.user.accountId === accountId)) {
      sessions.delete(tok);
    }
  }
  for (const client of Array.from(sseClients)) {
    if (client.user.role === role && (!accountId || client.user.accountId === accountId)) {
      try {
        client.res.end();
      } catch {
        // ignore
      }
      sseClients.delete(client);
    }
  }
}

function getBearerToken(req: Request): string | null {
  const authHeader = req.headers.authorization;
  if (!authHeader || !authHeader.startsWith('Bearer ')) return null;
  const tok = authHeader.slice(7).trim();
  return tok || null;
}

function resolveSessionFromRequest(req: Request): SessionEntry | null {
  const tok = getBearerToken(req);
  if (!tok) return null;
  const entry = sessions.get(tok);
  if (!entry) return null;
  if (entry.expiresAt <= Date.now()) {
    sessions.delete(tok);
    return null;
  }
  // If sub-account was deleted or disabled after login, invalidate
  if (entry.user.role === 'account') {
    const acc = accounts.find((a) => a.id === entry.user.accountId && a.active);
    if (!acc) {
      sessions.delete(tok);
      return null;
    }
    entry.user.accountName = acc.name;
    entry.user.feedKey = acc.feedKey;
  }
  return entry;
}

function requireAuth(req: AuthedRequest, res: Response, next: NextFunction): void {
  const entry = resolveSessionFromRequest(req);
  if (!entry) {
    res.status(401).json({ error: 'Authentication required' });
    return;
  }
  req.authUser = entry.user;
  req.authToken = entry.token;
  next();
}

function requireAdmin(req: AuthedRequest, res: Response, next: NextFunction): void {
  requireAuth(req, res, () => {
    if (req.authUser?.role !== 'admin') {
      res.status(403).json({ error: 'Admin permission required' });
      return;
    }
    next();
  });
}

// ---------------- Serializers ----------------

function toPublicAccount(acc: SubAccountRecord): SubAccountPublic {
  return {
    id: acc.id,
    name: acc.name,
    username: acc.username,
    feedKey: acc.feedKey,
    active: acc.active,
    notes: acc.notes,
    numbersCount: acc.numbers.length,
    otpsCount: acc.otpsCount,
    createdAt: acc.createdAt,
    lastOtpAt: acc.lastOtpAt,
  };
}

function toDetailAccount(acc: SubAccountRecord): SubAccountDetail {
  return {
    ...toPublicAccount(acc),
    numbers: acc.numbers,
  };
}

function toPublicPanel(p: UpstreamPanelRecord): UpstreamPanelPublic {
  return {
    id: p.id,
    name: p.name,
    type: p.type,
    status: p.status,
    apiUrl: p.apiUrl,
    fullApiUrl: p.fullApiUrl,
    hasToken: p.token.length > 0,
    recordsLimit: p.recordsLimit,
    pollIntervalSec: p.pollIntervalSec,
    loginUrl: p.loginUrl,
    loginUsername: p.loginUsername,
    hasLoginPassword: p.loginPassword.length > 0,
    msgLink: p.msgLink,
    numColName: p.numColName,
    numColIdx: p.numColIdx,
    msgColName: p.msgColName,
    msgColIdx: p.msgColIdx,
    lastPollAt: p.lastPollAt,
    lastOkAt: p.lastOkAt,
    lastStatus: p.lastStatus,
    lastFetchedCount: p.lastFetchedCount,
    totalCaptured: p.totalCaptured,
    createdAt: p.createdAt,
  };
}

// ---------------- SSRF-Safe HTTP Client ----------------

function isPrivateOrBlockedIp(rawIp: string): boolean {
  let ip = rawIp.trim().toLowerCase();
  if (ip.startsWith('::ffff:')) {
    ip = ip.slice(7);
  }
  const family = net.isIP(ip);
  if (family === 4) {
    const parts = ip.split('.').map(Number);
    if (parts.length !== 4 || parts.some((n) => Number.isNaN(n) || n < 0 || n > 255)) return true;
    const [a, b] = parts;
    if (a === 0) return true; // 0.0.0.0/8
    if (a === 10) return true; // 10.0.0.0/8
    if (a === 100 && b >= 64 && b <= 127) return true; // CGNAT 100.64.0.0/10
    if (a === 127) return true; // Loopback 127.0.0.0/8
    if (a === 169 && b === 254) return true; // Link-local / Metadata 169.254.0.0/16
    if (a === 172 && b >= 16 && b <= 31) return true; // 172.16.0.0/12
    if (a === 192 && b === 168) return true; // 192.168.0.0/16
    if (a === 192 && b === 0 && parts[2] === 2) return true;
    if (a >= 224) return true; // Multicast & reserved
    return false;
  }
  if (family === 6) {
    if (ip === '::' || ip === '::1') return true;
    if (ip.startsWith('fc') || ip.startsWith('fd')) return true; // ULA fc00::/7
    if (ip.startsWith('fe8') || ip.startsWith('fe9') || ip.startsWith('fea') || ip.startsWith('feb')) return true; // Link-local fe80::/10
    if (ip.startsWith('ff')) return true; // Multicast
    return false;
  }
  return true;
}

async function assertSafeExternalUrl(rawUrl: string): Promise<URL> {
  let parsed: URL;
  try {
    parsed = new URL(rawUrl.trim());
  } catch {
    throw new Error('Invalid URL format');
  }
  if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
    throw new Error('Only http:// and https:// URLs are allowed');
  }
  if (parsed.username || parsed.password) {
    throw new Error('Embedded credentials in URLs are not allowed');
  }
  const hostname = parsed.hostname.toLowerCase();
  if (
    !hostname ||
    hostname === 'localhost' ||
    hostname.endsWith('.localhost') ||
    hostname.endsWith('.local') ||
    hostname.endsWith('.internal')
  ) {
    throw new Error('Blocked internal hostname');
  }

  if (net.isIP(hostname) !== 0) {
    if (isPrivateOrBlockedIp(hostname)) {
      throw new Error('Blocked private or loopback IP address');
    }
    return parsed;
  }

  const records = await dns.lookup(hostname, { all: true, verbatim: true });
  if (!records || records.length === 0) {
    throw new Error(`Unable to resolve hostname: ${hostname}`);
  }
  for (const rec of records) {
    if (isPrivateOrBlockedIp(rec.address)) {
      throw new Error('URL resolves to a blocked private or internal IP address');
    }
  }
  return parsed;
}

function updateCookieJar(jar: Map<string, string>, res: globalThis.Response): void {
  const anyHeaders = res.headers as unknown as { getSetCookie?: () => string[] };
  const cookies = typeof anyHeaders.getSetCookie === 'function' ? anyHeaders.getSetCookie() : [];
  for (const cookieStr of cookies) {
    const firstPart = cookieStr.split(';')[0];
    const eqIdx = firstPart.indexOf('=');
    if (eqIdx > 0) {
      const name = firstPart.slice(0, eqIdx).trim();
      const val = firstPart.slice(eqIdx + 1).trim();
      if (name) jar.set(name, val);
    }
  }
}

function buildCookieHeader(jar: Map<string, string>): string {
  return Array.from(jar.entries())
    .map(([k, v]) => `${k}=${v}`)
    .join('; ');
}

async function safeFetchText(
  rawUrl: string,
  opts: {
    method?: 'GET' | 'POST';
    headers?: Record<string, string>;
    body?: string;
    cookieJar?: Map<string, string>;
  } = {}
): Promise<{ status: number; text: string; finalUrl: string; contentType: string }> {
  let currentUrl = rawUrl;
  let method: 'GET' | 'POST' = opts.method || 'GET';
  let body: string | undefined = opts.body;

  for (let hop = 0; hop <= MAX_REDIRECTS; hop++) {
    const parsed = await assertSafeExternalUrl(currentUrl);
    const headers: Record<string, string> = {
      'User-Agent': 'Mozilla/5.0 (compatible; OtpPanelHub/2.0)',
      Accept: 'application/json, text/html, text/plain, */*',
      ...(opts.headers || {}),
    };
    if (opts.cookieJar && opts.cookieJar.size > 0) {
      headers.Cookie = buildCookieHeader(opts.cookieJar);
    }

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), MAX_FETCH_TIMEOUT_MS);
    let res: globalThis.Response;
    try {
      res = await fetch(parsed.toString(), {
        method,
        headers,
        body: method === 'POST' ? body : undefined,
        redirect: 'manual',
        signal: controller.signal,
      });
    } finally {
      clearTimeout(timer);
    }

    if (opts.cookieJar) updateCookieJar(opts.cookieJar, res);

    if ([301, 302, 303, 307, 308].includes(res.status)) {
      const location = res.headers.get('location');
      if (!location || hop === MAX_REDIRECTS) {
        throw new Error(`Too many redirects (HTTP ${res.status})`);
      }
      currentUrl = new URL(location, parsed).toString();
      if (res.status === 303 || ((res.status === 301 || res.status === 302) && method === 'POST')) {
        method = 'GET';
        body = undefined;
      }
      continue;
    }

    const reader = res.body?.getReader();
    let total = 0;
    const chunks: Uint8Array[] = [];
    if (reader) {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        total += value.byteLength;
        if (total > MAX_FETCH_BYTES) {
          await reader.cancel();
          throw new Error('Upstream response exceeded 2 MB limit');
        }
        chunks.push(value);
      }
    }
    const text = Buffer.concat(chunks).toString('utf8');
    return {
      status: res.status,
      text,
      finalUrl: parsed.toString(),
      contentType: res.headers.get('content-type') || '',
    };
  }

  throw new Error('Redirect limit exceeded');
}

// ---------------- OTP Capture, Matching & SSE Routing ----------------

function broadcastSse(event: string, record: OtpRecord | { id: string } | { cleared: true }): void {
  const payload = `event: ${event}\ndata: ${JSON.stringify(record)}\n\n`;
  for (const client of Array.from(sseClients)) {
    let allowed = false;
    if (client.user.role === 'admin') {
      allowed = true;
    } else if (event === 'otp') {
      const rec = record as OtpRecord;
      allowed = Boolean(client.user.accountId && rec.matchedAccountIds.includes(client.user.accountId));
    } else if (event === 'clear' || event === 'delete') {
      allowed = true;
    }
    if (!allowed) continue;
    try {
      client.res.write(payload);
    } catch {
      sseClients.delete(client);
    }
  }
}

function matchAccountsForNumber(phone: string): { ids: string[]; names: string[] } {
  const ids: string[] = [];
  const names: string[] = [];
  for (const acc of accounts) {
    if (!acc.active || acc.numbers.length === 0) continue;
    if (acc.numbers.some((n) => samePhoneNumber(n, phone))) {
      ids.push(acc.id);
      names.push(acc.name);
    }
  }
  return { ids, names };
}

function ingestOtp(input: {
  number: string;
  message: string;
  otp?: string;
  service?: string;
  source: string;
  panelId?: string;
  sender?: string;
  timestampMs?: number;
}): { record: OtpRecord; duplicate: boolean } | null {
  const cleanNum = cleanPhoneNumber(input.number);
  const message = String(input.message || '').trim();
  if (!cleanNum || cleanNum.length < 4 || !message) return null;

  const detectedOtp = (input.otp && String(input.otp).trim()) || extractOtpCode(message);
  if (!detectedOtp) return null;

  const now = typeof input.timestampMs === 'number' && input.timestampMs > 0 ? input.timestampMs : Date.now();
  const dedupWindowMs = Math.max(0, settings.dedupWindowSec) * 1000;

  if (dedupWindowMs > 0) {
    const existing = otps.find(
      (item) =>
        item.number === cleanNum &&
        item.otp === detectedOtp &&
        Math.abs(now - item.time) <= dedupWindowMs
    );
    if (existing) {
      return { record: existing, duplicate: true };
    }
  }

  const country = detectCountry(cleanNum);
  const service = detectService(message, input.service);
  const matched = matchAccountsForNumber(cleanNum);

  const record: OtpRecord = {
    id: crypto.randomBytes(6).toString('hex'),
    number: cleanNum,
    otp: detectedOtp,
    message,
    service,
    country: country.name,
    iso: country.iso,
    flag: country.flag,
    source: input.source.slice(0, 64),
    panelId: input.panelId,
    matchedAccountIds: matched.ids,
    matchedAccountNames: matched.names,
    time: now,
    isoTime: new Date(now).toISOString(),
    sender: input.sender ? String(input.sender).slice(0, 48) : undefined,
  };

  otps.unshift(record);
  const maxKeep = Math.max(50, Math.min(20000, settings.maxRecords || 2000));
  if (otps.length > maxKeep) {
    otps = otps.slice(0, maxKeep);
  }
  persistOtps();

  if (matched.ids.length > 0) {
    let changed = false;
    for (const acc of accounts) {
      if (matched.ids.includes(acc.id)) {
        acc.otpsCount = (acc.otpsCount || 0) + 1;
        acc.lastOtpAt = now;
        changed = true;
      }
    }
    if (changed) persistAccounts();
  }

  broadcastSse('otp', record);
  return { record, duplicate: false };
}

// ---------------- Upstream Panel Fetching ----------------

function buildApiPanelUrl(p: UpstreamPanelRecord): string {
  const full = p.fullApiUrl.trim();
  if (full) {
    if (p.recordsLimit > 0 && /[?&]records=/.test(full)) {
      return full.replace(/([?&]records=)\d+/, `$1${p.recordsLimit}`);
    }
    return full;
  }
  const base = p.apiUrl.trim();
  if (!base) throw new Error('API URL is required');
  const tok = p.token.trim();
  let url = base;
  if (url.includes('{token}') || url.includes('{key}')) {
    url = url.replace(/\{token\}/g, encodeURIComponent(tok)).replace(/\{key\}/g, encodeURIComponent(tok));
  } else if (tok && !/[?&](token|key|api_key)=/i.test(url)) {
    const sep = url.includes('?') ? '&' : '?';
    url = `${url}${sep}token=${encodeURIComponent(tok)}`;
  }
  if (p.recordsLimit > 0 && !/[?&](records|limit)=/i.test(url)) {
    const sep = url.includes('?') ? '&' : '?';
    url = `${url}${sep}records=${p.recordsLimit}`;
  }
  return url;
}

function solveSimpleMathCaptcha(html: string): string | null {
  const stripped = html
    .replace(/<script[\s\S]*?<\/script>/gi, ' ')
    .replace(/<style[\s\S]*?<\/style>/gi, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/\s+/g, ' ');
  const m = /(?:what is|solve|captcha|calculate)?\s*(\d{1,3})\s*([+\-*x×])\s*(\d{1,3})\s*(?:=|\?)?/i.exec(stripped);
  if (!m) return null;
  const a = Number(m[1]);
  const op = m[2].toLowerCase();
  const b = Number(m[3]);
  if (op === '+') return String(a + b);
  if (op === '-') return String(a - b);
  if (op === '*' || op === 'x' || op === '×') return String(a * b);
  return null;
}

function extractFormInputs(html: string): Record<string, string> {
  const fields: Record<string, string> = {};
  const inputRegex = /<input\b[^>]*>/gi;
  let match: RegExpExecArray | null;
  while ((match = inputRegex.exec(html)) !== null) {
    const tag = match[0];
    const nameM = /\bname=["']([^"']+)["']/i.exec(tag);
    if (!nameM) continue;
    const valM = /\bvalue=["']([^"']*)["']/i.exec(tag);
    const typeM = /\btype=["']([^"']+)["']/i.exec(tag);
    const type = (typeM?.[1] || 'text').toLowerCase();
    if (type === 'hidden') {
      fields[nameM[1]] = valM?.[1] || '';
    }
  }
  return fields;
}

function detectLoginFieldNames(html: string): { userField: string; passField: string; captchaField: string | null } {
  let userField = 'username';
  let passField = 'password';
  let captchaField: string | null = null;
  const inputRegex = /<input\b[^>]*>/gi;
  let match: RegExpExecArray | null;
  while ((match = inputRegex.exec(html)) !== null) {
    const tag = match[0];
    const nameM = /\bname=["']([^"']+)["']/i.exec(tag);
    if (!nameM) continue;
    const name = nameM[1];
    const low = name.toLowerCase();
    const typeM = /\btype=["']([^"']+)["']/i.exec(tag);
    const type = (typeM?.[1] || 'text').toLowerCase();
    if (type === 'password' || low.includes('pass')) passField = name;
    else if (type === 'email' || low.includes('user') || low.includes('email') || low.includes('login')) {
      userField = name;
    } else if (low.includes('capt') || low.includes('answer') || low.includes('math')) {
      captchaField = name;
    }
  }
  return { userField, passField, captchaField };
}

function extractFormAction(html: string, baseUrl: string): string {
  const formM = /<form\b[^>]*\baction=["']([^"']*)["']/i.exec(html);
  const action = formM?.[1]?.trim();
  if (!action) return baseUrl;
  try {
    return new URL(action, baseUrl).toString();
  } catch {
    return baseUrl;
  }
}

async function fetchFromPanel(
  p: UpstreamPanelRecord,
  cookieJar: Map<string, string>
): Promise<{ items: ParsedPanelOtp[]; httpStatus: number }> {
  if (p.type === 'basha') {
    const url = (p.apiUrl || 'https://basha.cc/api/legacy/recent-sms?limit=50').trim();
    const headers: Record<string, string> = {};
    if (p.token.trim()) {
      headers.Authorization = `Bearer ${p.token.trim()}`;
    }
    const res = await safeFetchText(url, { headers, cookieJar });
    if (res.status < 200 || res.status >= 300) {
      throw new Error(`HTTP ${res.status} from Basha API`);
    }
    return { items: parseJsonPanelResponse(res.text), httpStatus: res.status };
  }

  if (p.type === 'captcha') {
    if (!p.loginUrl.trim() || !p.msgLink.trim()) {
      throw new Error('Login URL and Message Link are required for Auto Captcha Panel');
    }

    // Attempt fetching message page directly first if cookies already exist
    let msgRes =
      cookieJar.size > 0
        ? await safeFetchText(p.msgLink.trim(), { cookieJar })
        : null;

    if (
      !msgRes ||
      msgRes.status === 401 ||
      msgRes.status === 403 ||
      /type=["']password["']/i.test(msgRes.text)
    ) {
      cookieJar.clear();
      const loginPage = await safeFetchText(p.loginUrl.trim(), { cookieJar });
      const hiddenFields = extractFormInputs(loginPage.text);
      const { userField, passField, captchaField } = detectLoginFieldNames(loginPage.text);
      const formAction = extractFormAction(loginPage.text, loginPage.finalUrl);

      const form = new URLSearchParams(hiddenFields);
      form.set(userField, p.loginUsername);
      form.set(passField, p.loginPassword);
      if (captchaField) {
        const answer = solveSimpleMathCaptcha(loginPage.text);
        if (answer !== null) form.set(captchaField, answer);
      }

      await safeFetchText(formAction, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded', Referer: loginPage.finalUrl },
        body: form.toString(),
        cookieJar,
      });

      msgRes = await safeFetchText(p.msgLink.trim(), { cookieJar });
    }

    if (msgRes.status < 200 || msgRes.status >= 300) {
      throw new Error(`HTTP ${msgRes.status} from Captcha Panel`);
    }

    const trimmed = msgRes.text.trim();
    if (trimmed.startsWith('{') || trimmed.startsWith('[')) {
      return { items: parseJsonPanelResponse(trimmed), httpStatus: msgRes.status };
    }

    const ajaxSrc = extractDataTablesAjaxSource(msgRes.text);
    if (ajaxSrc) {
      const ajaxUrl = new URL(ajaxSrc, msgRes.finalUrl).toString();
      const ajaxRes = await safeFetchText(ajaxUrl, {
        headers: { 'X-Requested-With': 'XMLHttpRequest', Referer: msgRes.finalUrl },
        cookieJar,
      });
      if (ajaxRes.status >= 200 && ajaxRes.status < 300) {
        const parsedAjax = parseJsonPanelResponse(ajaxRes.text);
        if (parsedAjax.length > 0) return { items: parsedAjax, httpStatus: ajaxRes.status };
      }
    }

    const items = parseHtmlTableResponse(msgRes.text, {
      numColName: p.numColName,
      numColIdx: p.numColIdx,
      msgColName: p.msgColName,
      msgColIdx: p.msgColIdx,
    });
    return { items, httpStatus: msgRes.status };
  }

  // Default: Generic API Panel
  const url = buildApiPanelUrl(p);
  const headers: Record<string, string> = {};
  if (p.token.trim() && !p.fullApiUrl.trim() && !p.apiUrl.includes('{token}') && !p.apiUrl.includes('{key}')) {
    headers.Authorization = `Bearer ${p.token.trim()}`;
  }
  const res = await safeFetchText(url, { headers, cookieJar });
  if (res.status < 200 || res.status >= 300) {
    throw new Error(`HTTP ${res.status} from API Panel`);
  }
  let items = parseJsonPanelResponse(res.text);
  if (items.length === 0 && /<table/i.test(res.text)) {
    items = parseHtmlTableResponse(res.text);
  }
  return { items, httpStatus: res.status };
}

function getPanelRuntime(id: string) {
  let rt = panelRuntime.get(id);
  if (!rt) {
    rt = { nextPollAt: 0, backoffSec: 0, inFlight: false, cookieJar: new Map() };
    panelRuntime.set(id, rt);
  }
  return rt;
}

async function pollSinglePanel(p: UpstreamPanelRecord): Promise<void> {
  const rt = getPanelRuntime(p.id);
  if (rt.inFlight) return;
  rt.inFlight = true;
  p.lastPollAt = Date.now();

  try {
    const { items } = await fetchFromPanel(p, rt.cookieJar);
    p.lastOkAt = Date.now();
    p.lastFetchedCount = items.length;
    p.lastStatus = items.length > 0 ? `OK (${items.length} fetched)` : 'OK (0 items)';
    rt.backoffSec = 0;

    let seen = panelSeenKeys.get(p.id);
    if (!seen) {
      seen = new Set<string>();
      panelSeenKeys.set(p.id, seen);
    }

    // For Basha API on first successful poll, seed existing records so old codes don't flood
    if (p.type === 'basha' && !p.seeded) {
      for (const item of items) {
        seen.add(`${item.number}_${item.otp}`);
      }
      p.seeded = true;
      p.lastStatus = `Seeded (${items.length} existing)`;
      persistPanels();
      return;
    }

    let capturedNow = 0;
    for (const item of items) {
      const key = `${item.number}_${item.otp}`;
      if (seen.has(key)) continue;
      seen.add(key);
      if (seen.size > 5000) {
        const first = seen.values().next().value;
        if (first) seen.delete(first);
      }
      const res = ingestOtp({
        number: item.number,
        message: item.message,
        otp: item.otp,
        service: item.service,
        source: p.name,
        panelId: p.id,
      });
      if (res && !res.duplicate) {
        capturedNow++;
      }
    }

    if (capturedNow > 0) {
      p.totalCaptured = (p.totalCaptured || 0) + capturedNow;
    }
    p.seeded = true;
    persistPanels();
  } catch (err) {
    const msg = err instanceof Error ? err.message : 'Poll failed';
    p.lastStatus = `Error: ${msg.slice(0, 120)}`;
    rt.backoffSec = rt.backoffSec === 0 ? 10 : Math.min(60, rt.backoffSec * 2);
    persistPanels();
  } finally {
    const baseInterval = Math.max(2, p.pollIntervalSec || 5);
    rt.nextPollAt = Date.now() + (rt.backoffSec > 0 ? rt.backoffSec : baseInterval) * 1000;
    rt.inFlight = false;
  }
}

setInterval(() => {
  const now = Date.now();
  for (const p of panels) {
    if (p.status !== 'ON') continue;
    const rt = getPanelRuntime(p.id);
    if (!rt.inFlight && now >= rt.nextPollAt) {
      void pollSinglePanel(p);
    }
  }
}, 1000).unref();

// ---------------- Formatting for Public Account Feed URLs ----------------

function filterAccountOtps(accountId: string, query: Request['query']): OtpRecord[] {
  const limitRaw = Number(query.limit);
  const limit = Number.isFinite(limitRaw) && limitRaw > 0 ? Math.min(500, Math.floor(limitRaw)) : 100;
  const serviceFilter = String(query.service || '').trim().toLowerCase();
  const countryFilter = String(query.country || '').trim().toLowerCase();
  const numberFilter = cleanPhoneNumber(String(query.number || ''));
  const sinceRaw = Number(query.since);
  const since = Number.isFinite(sinceRaw) && sinceRaw > 0 ? sinceRaw : 0;

  const filtered: OtpRecord[] = [];
  for (const item of otps) {
    if (!item.matchedAccountIds.includes(accountId)) continue;
    if (since && item.time <= since) continue;
    if (serviceFilter && !item.service.toLowerCase().includes(serviceFilter)) continue;
    if (
      countryFilter &&
      item.iso.toLowerCase() !== countryFilter &&
      !item.country.toLowerCase().includes(countryFilter)
    ) {
      continue;
    }
    if (numberFilter && !item.number.includes(numberFilter)) continue;
    filtered.push(item);
    if (filtered.length >= limit) break;
  }
  return filtered;
}

function presentNumber(num: string): string {
  return settings.maskPublicNumbers ? maskPhoneNumber(num) : num;
}

function formatStandardResponse(accountName: string, records: OtpRecord[]): PublicOtpResponse {
  return {
    status: 'success',
    panel: settings.panelName,
    account: accountName,
    count: records.length,
    generated_at: new Date().toISOString(),
    data: records.map((r) => ({
      id: r.id,
      number: presentNumber(r.number),
      message: r.message,
      otp: r.otp,
      service: r.service,
      country: r.country,
      iso: r.iso,
      sender: r.sender || r.service,
      source: r.source,
      time: r.isoTime,
      timestamp_ms: r.time,
    })),
  };
}

function formatStexResponse(records: OtpRecord[]) {
  return {
    meta: {
      total: records.length,
      panel: settings.panelName,
      generated_at: new Date().toISOString(),
    },
    data: {
      otps: records.map((r) => ({
        id: r.id,
        number: presentNumber(r.number),
        otp: r.otp,
        message: r.message,
        service: r.service,
        country: r.country,
        country_code: r.iso,
        received_at: r.isoTime,
      })),
    },
  };
}

function formatBashaResponse(records: OtpRecord[]) {
  return {
    status: 'success',
    count: records.length,
    messages: records.map((r) => ({
      id: r.id,
      destination_number: presentNumber(r.number),
      sender: r.sender || r.service,
      message_text: r.message,
      otp: r.otp,
      service: r.service,
      country: r.country,
      created_at: r.isoTime,
    })),
  };
}

function formatArrayResponse(records: OtpRecord[]) {
  return records.map((r) => ({
    id: r.id,
    number: presentNumber(r.number),
    otp: r.otp,
    message: r.message,
    service: r.service,
    country: r.country,
    iso: r.iso,
    time: r.isoTime,
    timestamp_ms: r.time,
  }));
}

function setPublicFeedHeaders(res: Response): void {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, OPTIONS');
  res.setHeader('Cache-Control', 'no-store, no-cache, must-revalidate');
}

// ---------------- Express App ----------------

const app = express();
app.disable('x-powered-by');
app.use(express.json({ limit: '1mb' }));

// Health endpoint (public, minimal)
app.get('/api/health', (_req, res) => {
  res.json({ status: 'ok', time: new Date().toISOString() });
});

// ---------------- Auth Endpoints ----------------

app.get('/api/auth/status', (req, res) => {
  const session = resolveSessionFromRequest(req);
  res.json({
    needsBootstrap: needsBootstrap(),
    envManagedAdmin: isEnvManagedAdmin(),
    authenticated: Boolean(session),
    user: session ? session.user : null,
    panelName: settings.panelName,
  });
});

app.post('/api/auth/bootstrap', (req, res) => {
  if (!needsBootstrap()) {
    res.status(409).json({ error: 'Admin account is already configured' });
    return;
  }
  const username = String(req.body?.username || 'admin').trim();
  const password = String(req.body?.password || '');
  if (!username || username.length < 2 || username.length > 40) {
    res.status(400).json({ error: 'Username must be 2-40 characters' });
    return;
  }
  if (password.length < 6) {
    res.status(400).json({ error: 'Password must be at least 6 characters' });
    return;
  }
  authStore = {
    adminUsername: username,
    adminPasswordHash: hashPassword(password),
    createdAt: Date.now(),
    updatedAt: Date.now(),
  };
  persistAuth();

  const user: AuthSessionUser = { role: 'admin', username: authStore.adminUsername };
  const session = createSession(user);
  res.status(201).json({ token: session.token, user });
});

app.post('/api/auth/login', (req, res) => {
  if (needsBootstrap()) {
    res.status(409).json({ error: 'Admin setup required first' });
    return;
  }
  const username = String(req.body?.username || '').trim();
  const password = String(req.body?.password || '');
  if (!username || !password) {
    res.status(400).json({ error: 'Username and password are required' });
    return;
  }

  // Check Admin first
  if (verifyAdminCredentials(username, password)) {
    const user: AuthSessionUser = { role: 'admin', username: getEffectiveAdminUsername() };
    const session = createSession(user);
    res.json({ token: session.token, user });
    return;
  }

  // Check Sub-Accounts
  const lower = username.toLowerCase();
  const acc = accounts.find((a) => a.username.toLowerCase() === lower);
  if (acc && acc.active && verifyPasswordHash(password, acc.passwordHash)) {
    const user: AuthSessionUser = {
      role: 'account',
      username: acc.username,
      accountId: acc.id,
      accountName: acc.name,
      feedKey: acc.feedKey,
    };
    const session = createSession(user);
    res.json({ token: session.token, user });
    return;
  }

  res.status(401).json({ error: 'Invalid username or password' });
});

app.post('/api/auth/logout', (req, res) => {
  const tok = getBearerToken(req);
  if (tok) sessions.delete(tok);
  res.json({ ok: true });
});

app.post('/api/auth/change-password', requireAdmin, (req: AuthedRequest, res) => {
  if (isEnvManagedAdmin()) {
    res.status(403).json({ error: 'Admin password is managed by ADMIN_PASSWORD environment variable' });
    return;
  }
  const currentPassword = String(req.body?.currentPassword || '');
  const newPassword = String(req.body?.newPassword || '');
  if (!verifyPasswordHash(currentPassword, authStore.adminPasswordHash)) {
    res.status(401).json({ error: 'Current password is incorrect' });
    return;
  }
  if (newPassword.length < 6) {
    res.status(400).json({ error: 'New password must be at least 6 characters' });
    return;
  }
  authStore.adminPasswordHash = hashPassword(newPassword);
  authStore.updatedAt = Date.now();
  persistAuth();

  // Keep current session active, revoke all others
  for (const [tok, s] of sessions) {
    if (s.user.role === 'admin' && tok !== req.authToken) {
      sessions.delete(tok);
    }
  }
  res.json({ ok: true });
});

app.post('/api/auth/stream-ticket', requireAuth, (req: AuthedRequest, res) => {
  const ticket = crypto.randomBytes(20).toString('base64url');
  streamTickets.set(ticket, {
    user: req.authUser!,
    expiresAt: Date.now() + TICKET_TTL_MS,
  });
  res.json({ ticket });
});

// ---------------- Role-Scoped SSE Stream ----------------

app.get('/api/stream', (req, res) => {
  const ticket = String(req.query.ticket || '');
  const entry = streamTickets.get(ticket);
  streamTickets.delete(ticket); // single-use
  if (!entry || entry.expiresAt <= Date.now()) {
    res.status(401).json({ error: 'Invalid or expired stream ticket' });
    return;
  }

  res.setHeader('Content-Type', 'text/event-stream');
  res.setHeader('Cache-Control', 'no-cache');
  res.setHeader('Connection', 'keep-alive');
  res.flushHeaders?.();

  const client = { res, user: entry.user };
  sseClients.add(client);
  res.write(`event: ready\ndata: ${JSON.stringify({ ok: true })}\n\n`);

  const keepAlive = setInterval(() => {
    try {
      res.write(': ping\n\n');
    } catch {
      clearInterval(keepAlive);
      sseClients.delete(client);
    }
  }, 25_000);

  req.on('close', () => {
    clearInterval(keepAlive);
    sseClients.delete(client);
  });
});

// ---------------- Public Unique Per-Account Bot Feed URLs ----------------

app.options('/api/feed/:feedKey*', (_req, res) => {
  setPublicFeedHeaders(res);
  res.status(204).end();
});

function resolveActiveAccountByKey(feedKey: string): SubAccountRecord | null {
  if (!feedKey || feedKey.length < 8) return null;
  for (const acc of accounts) {
    if (acc.active && timingSafeStringEqual(acc.feedKey, feedKey)) {
      return acc;
    }
  }
  return null;
}

app.get('/api/feed/:feedKey', (req, res) => {
  setPublicFeedHeaders(res);
  const acc = resolveActiveAccountByKey(req.params.feedKey);
  if (!acc) {
    res.status(404).json({ status: 'error', error: 'Invalid or disabled feed URL' });
    return;
  }
  const records = filterAccountOtps(acc.id, req.query);
  const requested = String(req.query.format || settings.defaultFormat || 'standard').toLowerCase() as FeedFormat;
  if (requested === 'array') {
    res.json(formatArrayResponse(records));
    return;
  }
  if (requested === 'stex') {
    res.json(formatStexResponse(records));
    return;
  }
  if (requested === 'basha') {
    res.json(formatBashaResponse(records));
    return;
  }
  res.json(formatStandardResponse(acc.name, records));
});

app.get('/api/feed/:feedKey/success-otp', (req, res) => {
  setPublicFeedHeaders(res);
  const acc = resolveActiveAccountByKey(req.params.feedKey);
  if (!acc) {
    res.status(404).json({ status: 'error', error: 'Invalid or disabled feed URL' });
    return;
  }
  res.json(formatStexResponse(filterAccountOtps(acc.id, req.query)));
});

app.get('/api/feed/:feedKey/recent-sms', (req, res) => {
  setPublicFeedHeaders(res);
  const acc = resolveActiveAccountByKey(req.params.feedKey);
  if (!acc) {
    res.status(404).json({ status: 'error', error: 'Invalid or disabled feed URL' });
    return;
  }
  res.json(formatBashaResponse(filterAccountOtps(acc.id, req.query)));
});

// ---------------- Authenticated Dashboard OTP & Stats ----------------

app.get('/api/otps', requireAuth, (req: AuthedRequest, res) => {
  const user = req.authUser!;
  const limitRaw = Number(req.query.limit);
  const limit = Number.isFinite(limitRaw) && limitRaw > 0 ? Math.min(500, Math.floor(limitRaw)) : 200;
  const search = String(req.query.search || '').trim().toLowerCase();
  const serviceFilter = String(req.query.service || '').trim().toLowerCase();
  const accountFilter = String(req.query.accountId || '').trim();
  const unmatchedOnly = req.query.unmatched === '1' || req.query.unmatched === 'true';

  const result: OtpRecord[] = [];
  for (const item of otps) {
    if (user.role === 'account') {
      if (!user.accountId || !item.matchedAccountIds.includes(user.accountId)) continue;
    } else {
      if (unmatchedOnly && item.matchedAccountIds.length > 0) continue;
      if (accountFilter && !item.matchedAccountIds.includes(accountFilter)) continue;
    }
    if (serviceFilter && item.service.toLowerCase() !== serviceFilter) continue;
    if (search) {
      const hay = `${item.number} ${item.otp} ${item.message} ${item.service} ${item.country}`.toLowerCase();
      if (!hay.includes(search)) continue;
    }
    result.push(item);
    if (result.length >= limit) break;
  }
  res.json({ data: result, count: result.length });
});

app.delete('/api/otps/:id', requireAdmin, (req, res) => {
  const idx = otps.findIndex((o) => o.id === req.params.id);
  if (idx === -1) {
    res.status(404).json({ error: 'OTP not found' });
    return;
  }
  const [removed] = otps.splice(idx, 1);
  persistOtps();
  broadcastSse('delete', { id: removed.id });
  res.json({ ok: true, id: removed.id });
});

app.post('/api/otps/clear', requireAdmin, (req, res) => {
  const olderThanHours = Number(req.body?.olderThanHours);
  let removed = 0;
  if (Number.isFinite(olderThanHours) && olderThanHours > 0) {
    const cutoff = Date.now() - olderThanHours * 3600 * 1000;
    const before = otps.length;
    otps = otps.filter((o) => o.time >= cutoff);
    removed = before - otps.length;
  } else {
    removed = otps.length;
    otps = [];
  }
  persistOtps();
  broadcastSse('clear', { cleared: true });
  res.json({ ok: true, removed, remaining: otps.length });
});

app.post('/api/simulator/push', requireAdmin, (req, res) => {
  const number = String(req.body?.number || '').trim();
  const message = String(req.body?.message || '').trim();
  const service = req.body?.service ? String(req.body.service).trim() : undefined;
  if (!number || !message) {
    res.status(400).json({ error: 'Phone number and message are required' });
    return;
  }
  const result = ingestOtp({
    number,
    message,
    service,
    source: 'Test Push',
    timestampMs: Date.now(),
  });
  if (!result) {
    res.status(400).json({ error: 'Could not extract a valid OTP code from the message' });
    return;
  }
  res.status(result.duplicate ? 200 : 201).json({
    ok: true,
    duplicate: result.duplicate,
    record: result.record,
  });
});

app.get('/api/stats', requireAuth, (req: AuthedRequest, res) => {
  const user = req.authUser!;
  const now = Date.now();
  const scoped =
    user.role === 'account'
      ? otps.filter((o) => user.accountId && o.matchedAccountIds.includes(user.accountId))
      : otps;

  const servicesMap = new Map<string, number>();
  const countriesMap = new Map<string, { iso: string; name: string; flag: string; count: number }>();
  const sourcesMap = new Map<string, number>();
  let last10m = 0;
  let last1h = 0;
  let last24h = 0;
  let matchedCount = 0;

  for (const r of scoped) {
    const age = now - r.time;
    if (age <= 10 * 60_000) last10m++;
    if (age <= 60 * 60_000) last1h++;
    if (age <= 24 * 60 * 60_000) last24h++;
    if (r.matchedAccountIds.length > 0) matchedCount++;

    servicesMap.set(r.service, (servicesMap.get(r.service) || 0) + 1);
    sourcesMap.set(r.source, (sourcesMap.get(r.source) || 0) + 1);
    const c = countriesMap.get(r.iso) || { iso: r.iso, name: r.country, flag: r.flag, count: 0 };
    c.count++;
    countriesMap.set(r.iso, c);
  }

  const stats: OtpStats = {
    totalStored: scoped.length,
    matchedCount,
    unmatchedCount: scoped.length - matchedCount,
    last10m,
    last1h,
    last24h,
    topServices: Array.from(servicesMap.entries())
      .map(([name, count]) => ({ name, count }))
      .sort((a, b) => b.count - a.count)
      .slice(0, 8),
    topCountries: Array.from(countriesMap.values())
      .sort((a, b) => b.count - a.count)
      .slice(0, 8),
    sources: Array.from(sourcesMap.entries())
      .map(([name, count]) => ({ name, count }))
      .sort((a, b) => b.count - a.count)
      .slice(0, 8),
  };

  if (user.role === 'admin') {
    stats.activePanelsCount = panels.filter((p) => p.status === 'ON').length;
    stats.totalPanelsCount = panels.length;
    stats.activeAccountsCount = accounts.filter((a) => a.active).length;
    stats.totalAssignedNumbers = accounts.reduce((acc, a) => acc + a.numbers.length, 0);
  } else {
    const myAcc = accounts.find((a) => a.id === user.accountId);
    stats.totalAssignedNumbers = myAcc ? myAcc.numbers.length : 0;
  }

  res.json(stats);
});

// ---------------- Sub-Account Self-Service ----------------

app.get('/api/my/info', requireAuth, (req: AuthedRequest, res) => {
  const user = req.authUser!;
  if (user.role !== 'account' || !user.accountId) {
    res.status(400).json({ error: 'Account user only' });
    return;
  }
  const acc = accounts.find((a) => a.id === user.accountId && a.active);
  if (!acc) {
    res.status(404).json({ error: 'Account not found' });
    return;
  }
  res.json(toPublicAccount(acc));
});

app.get('/api/my/numbers', requireAuth, (req: AuthedRequest, res) => {
  const user = req.authUser!;
  if (user.role !== 'account' || !user.accountId) {
    res.status(400).json({ error: 'Account user only' });
    return;
  }
  const acc = accounts.find((a) => a.id === user.accountId && a.active);
  if (!acc) {
    res.status(404).json({ error: 'Account not found' });
    return;
  }
  res.json({ numbers: acc.numbers, count: acc.numbers.length });
});

app.get('/api/my/otps', requireAuth, (req: AuthedRequest, res) => {
  const user = req.authUser!;
  if (user.role !== 'account' || !user.accountId) {
    res.status(400).json({ error: 'Account user only' });
    return;
  }
  const records = filterAccountOtps(user.accountId, req.query);
  res.json({ data: records, count: records.length });
});

// ---------------- Admin Accounts CRUD ----------------

app.get('/api/accounts', requireAdmin, (_req, res) => {
  res.json({ data: accounts.map(toPublicAccount) });
});

app.get('/api/accounts/:id', requireAdmin, (req, res) => {
  const acc = accounts.find((a) => a.id === req.params.id);
  if (!acc) {
    res.status(404).json({ error: 'Account not found' });
    return;
  }
  res.json(toDetailAccount(acc));
});

app.post('/api/accounts', requireAdmin, (req, res) => {
  const name = String(req.body?.name || '').trim();
  const username = String(req.body?.username || '').trim();
  const password = String(req.body?.password || '');
  const notes = String(req.body?.notes || '').trim().slice(0, 300);

  if (!name || name.length > 60) {
    res.status(400).json({ error: 'Account name is required (max 60 chars)' });
    return;
  }
  if (!/^[a-zA-Z0-9._-]{2,40}$/.test(username)) {
    res.status(400).json({ error: 'Username must be 2-40 characters (letters, numbers, ., _, -)' });
    return;
  }
  if (password.length < 6) {
    res.status(400).json({ error: 'Password must be at least 6 characters' });
    return;
  }
  if (username.toLowerCase() === getEffectiveAdminUsername().toLowerCase()) {
    res.status(409).json({ error: 'Username cannot match admin username' });
    return;
  }
  if (accounts.some((a) => a.username.toLowerCase() === username.toLowerCase())) {
    res.status(409).json({ error: 'Username already exists' });
    return;
  }

  const acc: SubAccountRecord = {
    id: crypto.randomBytes(6).toString('hex'),
    name,
    username,
    passwordHash: hashPassword(password),
    feedKey: generateFeedKey(),
    active: true,
    notes,
    numbers: [],
    otpsCount: 0,
    createdAt: Date.now(),
    lastOtpAt: null,
  };
  accounts.unshift(acc);
  persistAccounts();
  res.status(201).json(toDetailAccount(acc));
});

app.patch('/api/accounts/:id', requireAdmin, (req, res) => {
  const acc = accounts.find((a) => a.id === req.params.id);
  if (!acc) {
    res.status(404).json({ error: 'Account not found' });
    return;
  }
  if (typeof req.body?.name === 'string') {
    const trimmed = req.body.name.trim();
    if (trimmed) acc.name = trimmed.slice(0, 60);
  }
  if (typeof req.body?.notes === 'string') {
    acc.notes = req.body.notes.trim().slice(0, 300);
  }
  if (typeof req.body?.active === 'boolean') {
    acc.active = req.body.active;
    if (!acc.active) revokeSessionsForUser('account', acc.id);
  }
  if (typeof req.body?.password === 'string' && req.body.password.length > 0) {
    if (req.body.password.length < 6) {
      res.status(400).json({ error: 'Password must be at least 6 characters' });
      return;
    }
    acc.passwordHash = hashPassword(req.body.password);
    revokeSessionsForUser('account', acc.id);
  }
  persistAccounts();
  res.json(toDetailAccount(acc));
});

app.delete('/api/accounts/:id', requireAdmin, (req, res) => {
  const idx = accounts.findIndex((a) => a.id === req.params.id);
  if (idx === -1) {
    res.status(404).json({ error: 'Account not found' });
    return;
  }
  const [removed] = accounts.splice(idx, 1);
  revokeSessionsForUser('account', removed.id);
  persistAccounts();
  res.json({ ok: true, id: removed.id });
});

app.post('/api/accounts/:id/regenerate-key', requireAdmin, (req, res) => {
  const acc = accounts.find((a) => a.id === req.params.id);
  if (!acc) {
    res.status(404).json({ error: 'Account not found' });
    return;
  }
  acc.feedKey = generateFeedKey();
  persistAccounts();
  // Update active session copy of feedKey
  for (const s of sessions.values()) {
    if (s.user.role === 'account' && s.user.accountId === acc.id) {
      s.user.feedKey = acc.feedKey;
    }
  }
  res.json(toPublicAccount(acc));
});

app.post('/api/accounts/:id/numbers', requireAdmin, (req, res) => {
  const acc = accounts.find((a) => a.id === req.params.id);
  if (!acc) {
    res.status(404).json({ error: 'Account not found' });
    return;
  }
  const rawList: string[] = Array.isArray(req.body?.numbers)
    ? req.body.numbers.map(String)
    : String(req.body?.text || '').split(/[\r\n,;|\s]+/);

  const existing = new Set(acc.numbers);
  let added = 0;
  for (const raw of rawList) {
    const clean = cleanPhoneNumber(raw);
    if (clean.length < 5 || clean.length > 18) continue;
    if (!existing.has(clean)) {
      existing.add(clean);
      acc.numbers.push(clean);
      added++;
    }
  }
  persistAccounts();
  res.json({ added, total: acc.numbers.length, numbers: acc.numbers });
});

app.delete('/api/accounts/:id/numbers', requireAdmin, (req, res) => {
  const acc = accounts.find((a) => a.id === req.params.id);
  if (!acc) {
    res.status(404).json({ error: 'Account not found' });
    return;
  }
  const single = req.body?.number || req.query.number;
  if (single) {
    const clean = cleanPhoneNumber(String(single));
    acc.numbers = acc.numbers.filter((n) => n !== clean);
  } else if (req.body?.clearAll === true || req.query.clearAll === '1') {
    acc.numbers = [];
  }
  persistAccounts();
  res.json({ total: acc.numbers.length, numbers: acc.numbers });
});

app.get('/api/accounts/:id/numbers/export', requireAdmin, (req, res) => {
  const acc = accounts.find((a) => a.id === req.params.id);
  if (!acc) {
    res.status(404).json({ error: 'Account not found' });
    return;
  }
  const safeName = acc.username.replace(/[^a-zA-Z0-9_-]/g, '_');
  res.setHeader('Content-Type', 'text/plain; charset=utf-8');
  res.setHeader('Content-Disposition', `attachment; filename="${safeName}_numbers.txt"`);
  res.send(acc.numbers.join('\n'));
});

// ---------------- Admin Upstream Panels CRUD & Testing ----------------

app.get('/api/panels', requireAdmin, (_req, res) => {
  res.json({ data: panels.map(toPublicPanel) });
});

function sanitizePanelType(val: unknown): PanelType {
  if (val === 'basha' || val === 'captcha') return val;
  return 'api';
}

app.post('/api/panels', requireAdmin, (req, res) => {
  const name = String(req.body?.name || '').trim();
  const type = sanitizePanelType(req.body?.type);
  if (!name || name.length > 60) {
    res.status(400).json({ error: 'Panel name is required (max 60 chars)' });
    return;
  }
  const p: UpstreamPanelRecord = {
    id: crypto.randomBytes(6).toString('hex'),
    name,
    type,
    status: req.body?.status === 'ON' ? 'ON' : 'OFF',
    apiUrl: String(req.body?.apiUrl || '').trim(),
    fullApiUrl: String(req.body?.fullApiUrl || '').trim(),
    token: String(req.body?.token || '').trim(),
    recordsLimit: Math.max(0, Math.min(5000, Number(req.body?.recordsLimit) || 0)),
    pollIntervalSec: Math.max(2, Math.min(300, Number(req.body?.pollIntervalSec) || 5)),
    loginUrl: String(req.body?.loginUrl || '').trim(),
    loginUsername: String(req.body?.loginUsername || '').trim(),
    loginPassword: String(req.body?.loginPassword || ''),
    msgLink: String(req.body?.msgLink || '').trim(),
    numColName: String(req.body?.numColName || 'Number').trim() || 'Number',
    numColIdx: Math.max(1, Number(req.body?.numColIdx) || 2),
    msgColName: String(req.body?.msgColName || 'Message').trim() || 'Message',
    msgColIdx: Math.max(1, Number(req.body?.msgColIdx) || 3),
    seeded: false,
    lastPollAt: null,
    lastOkAt: null,
    lastStatus: 'Idle',
    lastFetchedCount: 0,
    totalCaptured: 0,
    createdAt: Date.now(),
  };

  if (type === 'api' && !p.apiUrl && !p.fullApiUrl) {
    res.status(400).json({ error: 'API URL or Full API URL is required' });
    return;
  }
  if (type === 'basha' && !p.token) {
    res.status(400).json({ error: 'Basha API Bearer token is required' });
    return;
  }
  if (type === 'captcha' && (!p.loginUrl || !p.msgLink)) {
    res.status(400).json({ error: 'Login URL and Message Link are required' });
    return;
  }

  panels.unshift(p);
  persistPanels();
  res.status(201).json(toPublicPanel(p));
});

app.patch('/api/panels/:id', requireAdmin, (req, res) => {
  const p = panels.find((item) => item.id === req.params.id);
  if (!p) {
    res.status(404).json({ error: 'Panel not found' });
    return;
  }
  if (typeof req.body?.name === 'string' && req.body.name.trim()) p.name = req.body.name.trim().slice(0, 60);
  if (req.body?.type) p.type = sanitizePanelType(req.body.type);
  if (typeof req.body?.apiUrl === 'string') p.apiUrl = req.body.apiUrl.trim();
  if (typeof req.body?.fullApiUrl === 'string') p.fullApiUrl = req.body.fullApiUrl.trim();
  if (typeof req.body?.token === 'string' && req.body.token.trim().length > 0) p.token = req.body.token.trim();
  if (req.body?.recordsLimit !== undefined) {
    p.recordsLimit = Math.max(0, Math.min(5000, Number(req.body.recordsLimit) || 0));
  }
  if (req.body?.pollIntervalSec !== undefined) {
    p.pollIntervalSec = Math.max(2, Math.min(300, Number(req.body.pollIntervalSec) || 5));
  }
  if (typeof req.body?.loginUrl === 'string') p.loginUrl = req.body.loginUrl.trim();
  if (typeof req.body?.loginUsername === 'string') p.loginUsername = req.body.loginUsername.trim();
  if (typeof req.body?.loginPassword === 'string' && req.body.loginPassword.length > 0) {
    p.loginPassword = req.body.loginPassword;
  }
  if (typeof req.body?.msgLink === 'string') p.msgLink = req.body.msgLink.trim();
  if (typeof req.body?.numColName === 'string') p.numColName = req.body.numColName.trim() || 'Number';
  if (req.body?.numColIdx !== undefined) p.numColIdx = Math.max(1, Number(req.body.numColIdx) || 2);
  if (typeof req.body?.msgColName === 'string') p.msgColName = req.body.msgColName.trim() || 'Message';
  if (req.body?.msgColIdx !== undefined) p.msgColIdx = Math.max(1, Number(req.body.msgColIdx) || 3);

  const rt = getPanelRuntime(p.id);
  rt.cookieJar.clear();
  rt.backoffSec = 0;
  rt.nextPollAt = 0;
  persistPanels();
  res.json(toPublicPanel(p));
});

app.post('/api/panels/:id/toggle', requireAdmin, (req, res) => {
  const p = panels.find((item) => item.id === req.params.id);
  if (!p) {
    res.status(404).json({ error: 'Panel not found' });
    return;
  }
  p.status = p.status === 'ON' ? 'OFF' : 'ON';
  const rt = getPanelRuntime(p.id);
  rt.backoffSec = 0;
  rt.nextPollAt = 0;
  if (p.status === 'OFF') {
    p.lastStatus = 'Paused';
  } else {
    p.lastStatus = 'Starting...';
  }
  persistPanels();
  res.json(toPublicPanel(p));
});

app.post('/api/panels/:id/test', requireAdmin, async (req, res) => {
  const p = panels.find((item) => item.id === req.params.id);
  if (!p) {
    res.status(404).json({ error: 'Panel not found' });
    return;
  }
  const rt = getPanelRuntime(p.id);
  try {
    const { items, httpStatus } = await fetchFromPanel(p, rt.cookieJar);
    p.lastPollAt = Date.now();
    p.lastOkAt = Date.now();
    p.lastFetchedCount = items.length;
    p.lastStatus = `Test OK (${items.length} fetched)`;
    persistPanels();
    res.json({
      ok: true,
      httpStatus,
      fetchedCount: items.length,
      samples: items.slice(0, 10).map((it) => ({
        number: it.number,
        otp: it.otp,
        service: detectService(it.message, it.service),
        message: it.message,
      })),
    });
  } catch (err) {
    const message = err instanceof Error ? err.message : 'Connection failed';
    p.lastPollAt = Date.now();
    p.lastStatus = `Test Error: ${message.slice(0, 100)}`;
    persistPanels();
    res.status(400).json({ ok: false, error: message });
  }
});

app.delete('/api/panels/:id', requireAdmin, (req, res) => {
  const idx = panels.findIndex((item) => item.id === req.params.id);
  if (idx === -1) {
    res.status(404).json({ error: 'Panel not found' });
    return;
  }
  const [removed] = panels.splice(idx, 1);
  panelRuntime.delete(removed.id);
  panelSeenKeys.delete(removed.id);
  persistPanels();
  res.json({ ok: true, id: removed.id });
});

// ---------------- Settings ----------------

app.get('/api/settings', requireAuth, (_req, res) => {
  res.json(settings);
});

app.put('/api/settings', requireAdmin, (req, res) => {
  if (typeof req.body?.panelName === 'string' && req.body.panelName.trim()) {
    settings.panelName = req.body.panelName.trim().slice(0, 60);
  }
  if (['standard', 'array', 'stex', 'basha'].includes(req.body?.defaultFormat)) {
    settings.defaultFormat = req.body.defaultFormat as FeedFormat;
  }
  if (req.body?.maxRecords !== undefined) {
    settings.maxRecords = Math.max(50, Math.min(20000, Number(req.body.maxRecords) || 2000));
  }
  if (req.body?.dedupWindowSec !== undefined) {
    settings.dedupWindowSec = Math.max(0, Math.min(3600, Number(req.body.dedupWindowSec) || 120));
  }
  if (typeof req.body?.maskPublicNumbers === 'boolean') {
    settings.maskPublicNumbers = req.body.maskPublicNumbers;
  }
  persistSettings();
  res.json(settings);
});

// ---------------- Static / Vite Middleware ----------------

async function startServer() {
  if (!IS_PROD) {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  } else {
    const distDir = path.resolve(process.cwd(), 'dist');
    app.use(express.static(distDir));
    app.get('*', (_req, res) => {
      res.sendFile(path.join(distDir, 'index.html'));
    });
  }

  app.listen(PORT, '0.0.0.0', () => {
    console.log(`OTP Panel Hub listening on http://localhost:${PORT}`);
  });
}

startServer().catch((err) => {
  console.error('Failed to start server:', err);
  process.exit(1);
});
