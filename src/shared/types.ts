export type FeedFormat = 'standard' | 'array' | 'stex' | 'basha';

export type Language = 'bn' | 'en';

export type UserRole = 'admin' | 'account';

export type PanelType = 'api' | 'basha' | 'captcha';

export interface AuthSessionUser {
  role: UserRole;
  username: string;
  accountId?: string;
  accountName?: string;
  feedKey?: string;
}

export interface AuthStatusResponse {
  needsBootstrap: boolean;
  envManagedAdmin: boolean;
  authenticated: boolean;
  user: AuthSessionUser | null;
  panelName: string;
}

export interface SubAccountPublic {
  id: string;
  name: string;
  username: string;
  feedKey: string;
  active: boolean;
  notes: string;
  numbersCount: number;
  otpsCount: number;
  createdAt: number;
  lastOtpAt: number | null;
}

export interface SubAccountDetail extends SubAccountPublic {
  numbers: string[];
}

export interface UpstreamPanelPublic {
  id: string;
  name: string;
  type: PanelType;
  status: 'ON' | 'OFF';
  apiUrl: string;
  fullApiUrl: string;
  hasToken: boolean;
  recordsLimit: number;
  pollIntervalSec: number;
  // Auto Captcha Panel fields
  loginUrl: string;
  loginUsername: string;
  hasLoginPassword: boolean;
  msgLink: string;
  numColName: string;
  numColIdx: number;
  msgColName: string;
  msgColIdx: number;
  // Runtime telemetry (real)
  lastPollAt: number | null;
  lastOkAt: number | null;
  lastStatus: string;
  lastFetchedCount: number;
  totalCaptured: number;
  createdAt: number;
}

export interface OtpRecord {
  id: string;
  number: string;
  otp: string;
  message: string;
  service: string;
  country: string;
  iso: string;
  flag: string;
  source: string;
  panelId?: string;
  matchedAccountIds: string[];
  matchedAccountNames: string[];
  time: number; // Unix ms
  isoTime: string;
  sender?: string;
}

export interface PanelSettings {
  panelName: string;
  maxRecords: number;
  dedupWindowSec: number;
  maskPublicNumbers: boolean;
  defaultFormat: FeedFormat;
}

export interface OtpStats {
  totalStored: number;
  matchedCount: number;
  unmatchedCount: number;
  last10m: number;
  last1h: number;
  last24h: number;
  activePanelsCount?: number;
  totalPanelsCount?: number;
  activeAccountsCount?: number;
  totalAssignedNumbers?: number;
  topServices: { name: string; count: number }[];
  topCountries: { iso: string; name: string; flag: string; count: number }[];
  sources: { name: string; count: number }[];
}

export interface PublicOtpResponse {
  status: string;
  panel: string;
  account: string;
  count: number;
  generated_at: string;
  data: {
    id: string;
    number: string;
    message: string;
    otp: string;
    service: string;
    country: string;
    iso: string;
    sender: string;
    source: string;
    time: string;
    timestamp_ms: number;
  }[];
}
