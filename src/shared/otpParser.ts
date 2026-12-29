// Pure TypeScript port of the OTP extraction, service detection,
// phone matching, and dial-code country mapping engine

const ZERO_WIDTH_RE = /[\u200B-\u200F\u202A-\u202E\u2060\uFEFF]/g;

const OTP_KW =
  '(?:code|c[oóò]d(?:igo|ice|e|ighe)?|k[oó]d|kode|otp|pin|passcode|password|verification|verify|auth\\w*|confirm\\w*|' +
  'security|token|验证码|驗證碼|验证|驗證|确认码|確認碼|校验码|动态码|動態碼|密码|認証|認証コード|確認コード|코드|인증|인증번호|' +
  'код|кода|رمز|كود|কোড|কোডটি|कोड|κωδικ\\w*|mã|m[aã]\\s*x[aá]c)';

const DIG = '(?<![\\d])(?<!\\d[-\\s])(\\d{4,8})(?![\\d])(?![-\\s]\\d)';

const RE_PREFIXED = /(?<![A-Za-z0-9])(?:FB|IG|G|WA|TG|TT|SC|MS|AP)[-\s](\d{4,8})(?!\d)/i;
const RE_FB_BRACKET = /<#>\s*(\d{4,8})(?!\d)/;
const RE_MULTI = /(?<!\d)(\d{3}[-\s]+\d{3}|\d{2}[-\s]+\d{2}[-\s]+\d{2})(?![-\s]*\d)/;
const RE_KW_DIGITS = new RegExp(`${OTP_KW}[^\\d\\n]{0,32}?${DIG}`, 'i');
const RE_DIGITS_KW = new RegExp(
  `${DIG}[^\\d\\n]{0,24}?(?:is your|is the|is ur|es tu|es su|est votre|est ton|ist dein|é o seu|è il tuo|是您的|是你的|是|は|이|—|-|:)`,
  'i'
);
const RE_ANY = new RegExp(DIG, 'g');

export function cleanPhoneNumber(raw: string): string {
  return String(raw || '').replace(/\D/g, '').slice(0, 18);
}

export function samePhoneNumber(a: string, b: string): boolean {
  const ca = cleanPhoneNumber(a);
  const cb = cleanPhoneNumber(b);
  if (!ca || !cb) return false;
  if (ca === cb) return true;
  if (ca.length >= 8 && cb.length >= 8) {
    return ca.endsWith(cb.slice(-8)) || cb.endsWith(ca.slice(-8));
  }
  return false;
}

export function maskPhoneNumber(raw: string): string {
  const clean = cleanPhoneNumber(raw);
  if (clean.length > 6) return `${clean.slice(0, 3)}***${clean.slice(-3)}`;
  if (clean.length > 2) return `${clean.slice(0, 1)}***${clean.slice(-1)}`;
  return clean;
}

export function extractOtpCode(text: string): string | null {
  const t = String(text || '').replace(ZERO_WIDTH_RE, '');
  if (!t.trim()) return null;

  let m = RE_PREFIXED.exec(t);
  if (m) return m[1];

  m = RE_FB_BRACKET.exec(t);
  if (m) return m[1];

  m = RE_MULTI.exec(t);
  if (m) return m[1].replace(/\s+/g, '');

  m = RE_KW_DIGITS.exec(t);
  if (m) return m[1];

  m = RE_DIGITS_KW.exec(t);
  if (m) return m[1];

  const cands = t.match(RE_ANY);
  if (!cands || cands.length === 0) return null;

  const nonYear = cands.filter((c) => !(c.length === 4 && (c.startsWith('19') || c.startsWith('20'))));
  return (nonYear.length > 0 ? nonYear : cands)[0];
}

const DIAL_RAW =
  '1:US:United States,7:RU:Russia,20:EG:Egypt,27:ZA:South Africa,30:GR:Greece,31:NL:Netherlands,32:BE:Belgium,33:FR:France,' +
  '34:ES:Spain,36:HU:Hungary,39:IT:Italy,40:RO:Romania,41:CH:Switzerland,43:AT:Austria,44:GB:United Kingdom,45:DK:Denmark,46:SE:Sweden,' +
  '47:NO:Norway,48:PL:Poland,49:DE:Germany,51:PE:Peru,52:MX:Mexico,53:CU:Cuba,54:AR:Argentina,55:BR:Brazil,56:CL:Chile,57:CO:Colombia,' +
  '58:VE:Venezuela,60:MY:Malaysia,61:AU:Australia,62:ID:Indonesia,63:PH:Philippines,64:NZ:New Zealand,65:SG:Singapore,66:TH:Thailand,' +
  '81:JP:Japan,82:KR:South Korea,84:VN:Vietnam,86:CN:China,90:TR:Turkey,91:IN:India,92:PK:Pakistan,93:AF:Afghanistan,94:LK:Sri Lanka,' +
  '95:MM:Myanmar,98:IR:Iran,211:SS:South Sudan,212:MA:Morocco,213:DZ:Algeria,216:TN:Tunisia,218:LY:Libya,220:GM:Gambia,221:SN:Senegal,' +
  '223:ML:Mali,224:GN:Guinea,225:CI:Ivory Coast,226:BF:Burkina Faso,227:NE:Niger,228:TG:Togo,229:BJ:Benin,230:MU:Mauritius,231:LR:Liberia,' +
  '232:SL:Sierra Leone,233:GH:Ghana,234:NG:Nigeria,235:TD:Chad,236:CF:Central African Republic,237:CM:Cameroon,238:CV:Cape Verde,' +
  '240:GQ:Equatorial Guinea,241:GA:Gabon,242:CG:Congo,243:CD:DR Congo,244:AO:Angola,245:GW:Guinea-Bissau,248:SC:Seychelles,249:SD:Sudan,' +
  '250:RW:Rwanda,251:ET:Ethiopia,252:SO:Somalia,253:DJ:Djibouti,254:KE:Kenya,255:TZ:Tanzania,256:UG:Uganda,257:BI:Burundi,258:MZ:Mozambique,' +
  '260:ZM:Zambia,261:MG:Madagascar,263:ZW:Zimbabwe,264:NA:Namibia,265:MW:Malawi,266:LS:Lesotho,267:BW:Botswana,268:SZ:Eswatini,' +
  '351:PT:Portugal,352:LU:Luxembourg,353:IE:Ireland,354:IS:Iceland,355:AL:Albania,356:MT:Malta,357:CY:Cyprus,358:FI:Finland,359:BG:Bulgaria,' +
  '370:LT:Lithuania,371:LV:Latvia,372:EE:Estonia,373:MD:Moldova,374:AM:Armenia,375:BY:Belarus,376:AD:Andorra,380:UA:Ukraine,381:RS:Serbia,' +
  '382:ME:Montenegro,385:HR:Croatia,386:SI:Slovenia,387:BA:Bosnia,389:MK:North Macedonia,420:CZ:Czechia,421:SK:Slovakia,502:GT:Guatemala,' +
  '503:SV:El Salvador,504:HN:Honduras,505:NI:Nicaragua,506:CR:Costa Rica,507:PA:Panama,509:HT:Haiti,591:BO:Bolivia,592:GY:Guyana,' +
  '593:EC:Ecuador,595:PY:Paraguay,597:SR:Suriname,598:UY:Uruguay,852:HK:Hong Kong,853:MO:Macau,855:KH:Cambodia,856:LA:Laos,880:BD:Bangladesh,' +
  '886:TW:Taiwan,960:MV:Maldives,961:LB:Lebanon,962:JO:Jordan,963:SY:Syria,964:IQ:Iraq,965:KW:Kuwait,966:SA:Saudi Arabia,967:YE:Yemen,' +
  '968:OM:Oman,971:AE:UAE,972:IL:Israel,973:BH:Bahrain,974:QA:Qatar,975:BT:Bhutan,976:MN:Mongolia,977:NP:Nepal,992:TJ:Tajikistan,' +
  '993:TM:Turkmenistan,994:AZ:Azerbaijan,995:GE:Georgia,996:KG:Kyrgyzstan,998:UZ:Uzbekistan';

const DIAL_MAP = new Map<string, { iso: string; name: string }>();
const ISO_NAME_MAP = new Map<string, string>();
const DIAL_LENS_SET = new Set<number>();

for (const item of DIAL_RAW.split(',')) {
  const [code, iso, name] = item.split(':');
  DIAL_MAP.set(code, { iso, name });
  ISO_NAME_MAP.set(iso, name);
  DIAL_LENS_SET.add(code.length);
}
const DIAL_LENS = Array.from(DIAL_LENS_SET).sort((a, b) => b - a);

export function isoToFlag(iso: string): string {
  const up = String(iso || '').toUpperCase();
  if (up.length !== 2 || !/^[A-Z]{2}$/.test(up)) return '🌍';
  return String.fromCodePoint(...Array.from(up).map((c) => 0x1f1e6 + c.charCodeAt(0) - 65));
}

export function detectCountry(num: string): { iso: string; name: string; flag: string } {
  const d = cleanPhoneNumber(num);
  if (d.startsWith('76') || d.startsWith('77')) {
    return { iso: 'KZ', name: 'Kazakhstan', flag: isoToFlag('KZ') };
  }
  for (const len of DIAL_LENS) {
    if (d.length >= len) {
      const hit = DIAL_MAP.get(d.slice(0, len));
      if (hit) {
        return { iso: hit.iso, name: hit.name, flag: isoToFlag(hit.iso) };
      }
    }
  }
  return { iso: 'XX', name: 'Unknown', flag: '🌍' };
}

export function getCountryNameByIso(iso: string): string {
  return ISO_NAME_MAP.get(String(iso || '').toUpperCase()) || iso;
}

const SERVICE_KEYWORDS: Record<string, string[]> = {
  WhatsApp: ['whatsapp', 'whatsapp business', 'whatsap', 'wa code', 'واتساب', 'व्हाट्सएप', 'হোয়াটসঅ্যাপ', 'ватсап'],
  Facebook: ['facebook', 'fbook', 'fb', 'meta', 'fb code', 'فيسبوك', '脸书', 'फेसबुक', 'ফেসবুক', 'ফেইসবুক', 're:(?<![a-z0-9])fb[-\\s]?\\d{4,8}'],
  Instagram: ['instagram', 'insta', 'ig', 'ig code', 'انستغرام', 'انستقرام', 'инстаграм', 'ইনস্টাগ্রাম'],
  Telegram: ['telegram', 'tg', 't.me', 'tg code', 'تيليجرام', 'телеграм', '电报', 'টেলিগ্রাম'],
  TikTok: ['tiktok', 'tik tok', 'tikvideo', 'tik code', 'تيك توك', '抖音', 'douyin', 'тикток'],
  Snapchat: ['snapchat', 'snap', 'snap code', 'سناب شات'],
  Twitter: ['twitter', 'x.com', 'x code', 'تويتر', '推特'],
  Discord: ['discord', 'discord code', 'ديسكورد', 'дискорд'],
  Viber: ['viber', 'viber code', 'فايبر', 'вайбер'],
  WeChat: ['wechat', 'we chat', 'weixin', '微信'],
  Signal: ['signal code', 'signal verification'],
  LinkedIn: ['linkedin', 'linked in', 'لينكد إن'],
  Google: ['google', 'gmail', 'youtube', 'google voice', 're:(?<![a-z0-9])g-\\d{4,8}', 'جوجل', '谷歌'],
  Microsoft: ['microsoft', 'outlook', 'live.com', 'hotmail', 'msft', '微软'],
  Apple: ['apple id', 'icloud', 'itunes', 'apple', '苹果'],
  Yahoo: ['yahoo', 'ymail'],
  Binance: ['binance', 'bnb', '币安'],
  Coinbase: ['coinbase'],
  OKX: ['okx', 'okex'],
  KuCoin: ['kucoin'],
  Bybit: ['bybit'],
  bKash: ['bkash', 'b-kash', 'বিকাশ'],
  Nagad: ['nagad', 'নগদ'],
  Rocket: ['dutch bangla'],
  Upay: ['upay'],
  PayPal: ['paypal', 'pay pal'],
  Paytm: ['paytm'],
  Amazon: ['amazon', 'amzn'],
  Shopee: ['shopee'],
  Alibaba: ['alibaba', 'aliexpress'],
  Netflix: ['netflix'],
  Spotify: ['spotify'],
  Uber: ['uber eats', 'uber'],
  Foodpanda: ['foodpanda', 'food panda'],
  Grab: ['grabtaxi'],
  Gojek: ['gojek'],
  Zalo: ['zalo'],
  Truecaller: ['truecaller'],
  Tinder: ['tinder'],
  Bigo: ['bigo live', 'bigolive'],
  '1xBet': ['1xbet', '1x bet'],
  Melbet: ['melbet'],
  Linebet: ['linebet'],
};

interface CompiledRule {
  service: string;
  regex: RegExp;
  strength: number;
}

const ASCII_WORD_RE = /^[a-z0-9 .\-]+$/;

function escapeRegex(s: string): string {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

const SERVICE_RULES: CompiledRule[] = [];
for (const [service, keywords] of Object.entries(SERVICE_KEYWORDS)) {
  for (const kw of keywords) {
    const low = kw.toLowerCase();
    try {
      if (low.startsWith('re:')) {
        SERVICE_RULES.push({ service, regex: new RegExp(low.slice(3), 'i'), strength: 2 });
      } else if (ASCII_WORD_RE.test(low)) {
        const body = escapeRegex(low).replace(/\\ /g, '[\\s_\\-]?');
        const letters = low.replace(/[^a-z]/g, '');
        if (letters.length >= 6 && !low.includes(' ') && !low.includes('.')) {
          SERVICE_RULES.push({ service, regex: new RegExp(body, 'i'), strength: 3 });
        } else {
          SERVICE_RULES.push({
            service,
            regex: new RegExp(`(?<![a-z0-9])${body}(?![a-z0-9])`, 'i'),
            strength: letters.length >= 4 ? 2 : 1,
          });
        }
      } else {
        SERVICE_RULES.push({ service, regex: new RegExp(escapeRegex(low), 'i'), strength: 3 });
      }
    } catch {
      // Ignore malformed pattern
    }
  }
}

export function detectService(message: string, hintService?: string): string {
  const low = String(message || '').toLowerCase();
  let best: { strength: number; negPos: number; service: string } | null = null;
  for (const rule of SERVICE_RULES) {
    const m = rule.regex.exec(low);
    if (!m) continue;
    const cand = { strength: rule.strength, negPos: -m.index, service: rule.service };
    if (
      !best ||
      cand.strength > best.strength ||
      (cand.strength === best.strength && cand.negPos > best.negPos)
    ) {
      best = cand;
    }
  }
  if (best) return best.service;

  const cleanedHint = String(hintService || '').trim();
  const upper = cleanedHint.toUpperCase();
  if (
    cleanedHint &&
    !['***', 'UNKNOWN', 'NONE', 'NULL', 'HIDDEN', 'PANEL', 'FIRSTROOT SERVICE', 'VOLTX SERVICE', 'STEX SERVICE', 'ZENEX SERVICE'].includes(
      upper
    )
  ) {
    return cleanedHint.slice(0, 24);
  }
  return 'Other';
}

export interface ParsedPanelOtp {
  number: string;
  message: string;
  otp: string;
  service?: string;
}

// Recursive JSON panel response parser (ported from parse_panel_response)
export function parseJsonPanelResponse(responseText: string): ParsedPanelOtp[] {
  let data: unknown;
  try {
    data = JSON.parse(responseText);
  } catch {
    return [];
  }

  const tempResults: ParsedPanelOtp[] = [];

  const processItem = (item: unknown) => {
    const potNums: string[] = [];
    let potMsg: string | null = null;
    let potService: string | undefined;
    let potOtp: string | null = null;
    let values: unknown[] = [];

    if (item && typeof item === 'object' && !Array.isArray(item)) {
      const record = item as Record<string, unknown>;
      const lowerKeys: Record<string, unknown> = {};
      for (const [k, v] of Object.entries(record)) {
        lowerKeys[k.toLowerCase()] = v;
      }

      for (const k of ['number', 'num', 'phone', 'msisdn', 'destination_number', 'sender']) {
        if (k in lowerKeys && lowerKeys[k] !== null && lowerKeys[k] !== undefined) {
          const clean = cleanPhoneNumber(String(lowerKeys[k]));
          if (clean.length >= 5 && clean.length <= 18 && !potNums.includes(clean)) {
            potNums.push(clean);
          }
        }
      }

      for (const k of ['message', 'msg', 'sms', 'content', 'text', 'message_text']) {
        if (k in lowerKeys && lowerKeys[k] !== null && lowerKeys[k] !== undefined) {
          const val = String(lowerKeys[k]).trim();
          if (val.length > 4) {
            potMsg = val;
            break;
          }
        }
      }

      for (const k of ['service', 'platform', 'app', 'sid']) {
        if (k in lowerKeys && typeof lowerKeys[k] === 'string' && String(lowerKeys[k]).trim()) {
          potService = String(lowerKeys[k]).trim();
          break;
        }
      }

      for (const k of ['otp', 'code']) {
        if (k in lowerKeys && lowerKeys[k] !== null && lowerKeys[k] !== undefined) {
          const val = String(lowerKeys[k]).replace(/[^\w-]/g, '');
          if (val.length >= 3 && val.length <= 12) {
            potOtp = val;
            break;
          }
        }
      }

      values = Object.values(record);
    } else if (Array.isArray(item)) {
      values = item;
    }

    for (const v of values) {
      if (v === null || v === undefined || typeof v === 'object') continue;
      const vStr = String(v).trim();
      const cleanV = cleanPhoneNumber(vStr);
      if (
        cleanV.length >= 7 &&
        cleanV.length <= 18 &&
        /^\+?[\d\s\-().]{7,25}$/.test(vStr) &&
        !/\d{4}[-/]\d{2}[-/]\d{2}/.test(vStr) &&
        !/\d{2}:\d{2}:\d{2}/.test(vStr) &&
        !vStr.includes('.')
      ) {
        if (!potNums.includes(cleanV)) potNums.push(cleanV);
      }
      if (vStr.length > 4 && !/^\d+$/.test(vStr)) {
        if (extractOtpCode(vStr) && (!potMsg || vStr.length > potMsg.length)) {
          potMsg = vStr;
        }
      }
    }

    const potNum = potNums.length >= 2 && item && Array.isArray(item) ? potNums[1] : potNums[0];
    if (potNum && (potMsg || potOtp)) {
      const finalMsg = potMsg || `Your code is ${potOtp}`;
      const finalOtp = potOtp || extractOtpCode(finalMsg);
      if (finalOtp) {
        tempResults.push({ number: potNum, message: finalMsg, otp: finalOtp, service: potService });
      }
    }
  };

  const traverse = (node: unknown, depth = 0) => {
    if (depth > 8 || node === null || node === undefined) return;
    if (Array.isArray(node)) {
      if (node.length > 0 && typeof node[0] !== 'object') {
        processItem(node);
      }
      for (const child of node) {
        if (child && typeof child === 'object') traverse(child, depth + 1);
      }
    } else if (typeof node === 'object') {
      processItem(node);
      for (const val of Object.values(node as Record<string, unknown>)) {
        if (val && typeof val === 'object') traverse(val, depth + 1);
      }
    }
  };

  traverse(data);

  const seen = new Set<string>();
  const out: ParsedPanelOtp[] = [];
  for (const r of tempResults) {
    const key = `${r.number}_${r.otp}`;
    if (!seen.has(key)) {
      seen.add(key);
      out.push(r);
    }
  }
  return out;
}

function decodeHtmlEntities(input: string): string {
  return input
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&nbsp;/g, ' ')
    .replace(/&#(\d+);/g, (_m, n) => String.fromCharCode(Number(n) || 32));
}

function stripTags(htmlStr: string): string {
  return decodeHtmlEntities(htmlStr.replace(/<script[\s\S]*?<\/script>/gi, ' ').replace(/<style[\s\S]*?<\/style>/gi, ' ').replace(/<[^>]+>/g, ' '))
    .replace(/\s+/g, ' ')
    .trim();
}

export function extractDataTablesAjaxSource(htmlText: string): string | null {
  const m = /sAjaxSource"\s*:\s*"([^"]+)"/.exec(htmlText);
  return m ? m[1] : null;
}

export function parseHtmlTableResponse(
  htmlText: string,
  opts: { numColName?: string; numColIdx?: number; msgColName?: string; msgColIdx?: number } = {}
): ParsedPanelOtp[] {
  const nName = (opts.numColName || 'number').toLowerCase();
  const mName = (opts.msgColName || 'message').toLowerCase();
  const defaultNIdx = Math.max(0, (opts.numColIdx || 2) - 1);
  const defaultMIdx = Math.max(0, (opts.msgColIdx || 3) - 1);

  const results: ParsedPanelOtp[] = [];
  const tableMatches = htmlText.match(/<table[\s\S]*?<\/table>/gi) || [];

  for (const tableHtml of tableMatches) {
    const trMatches = tableHtml.match(/<tr[\s\S]*?<\/tr>/gi) || [];
    if (trMatches.length === 0) continue;

    let nIdx = defaultNIdx;
    let mIdx = defaultMIdx;

    const firstRow = trMatches[0];
    const firstCells = firstRow ? firstRow.match(/<t[hd][^>]*>[\s\S]*?<\/t[hd]>/gi) || [] : [];
    firstCells.forEach((cell, i) => {
      const txt = stripTags(cell).toLowerCase();
      if (nName && txt.includes(nName)) nIdx = i;
      if (mName && txt.includes(mName)) mIdx = i;
    });

    for (const tr of trMatches) {
      const cells = tr.match(/<td[^>]*>[\s\S]*?<\/td>/gi) || [];
      if (cells.length <= Math.max(nIdx, mIdx)) continue;
      const numText = stripTags(cells[nIdx]);
      const msgText = stripTags(cells[mIdx]);
      const cleanNum = cleanPhoneNumber(numText);
      if (cleanNum.length >= 5 && cleanNum.length <= 18 && msgText.length > 4) {
        const otp = extractOtpCode(msgText);
        if (otp) {
          results.push({ number: cleanNum, message: msgText, otp });
        }
      }
    }
  }

  return results;
}
