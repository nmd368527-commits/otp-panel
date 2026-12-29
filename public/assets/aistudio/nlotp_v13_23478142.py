# NLOTP v8 — persistent OTP registry (restart এ আগের OTP গ্রুপে আর যাবে না) · new group OTP card · private Bank Numbers system · faster OTP pipeline · refreshed OTP cards
import requests
import time
import json
import os
import atexit
import firebase_admin
from firebase_admin import credentials, firestore
import uuid
import threading
import random
import re
import html
import pyotp
import functools
from requests.adapters import HTTPAdapter
from collections import Counter 
from concurrent.futures import ThreadPoolExecutor
from google.cloud.firestore import transactional as _fs_transactional
from bs4 import BeautifulSoup
from datetime import datetime 
from urllib.parse import urljoin

# ==========================================
# Configuration (Token & Owner ID)
# ==========================================
TOKEN = "9161667136:AAHFp_pRhSWG7LDBocfrbiRpoDPyRcHHBgQ"
BASE_URL = f"https://api.telegram.org/bot{TOKEN}"
FILE_URL = f"https://api.telegram.org/file/bot{TOKEN}/"

OWNER_ID = 7129900244
BOT_USERNAME = "NLNUMBER_bot"
DB_FILE = "NL_data.json"

# 🔒 WITHDRAW GROUP ID
WITHDRAW_GROUP_ID = "-1005224821976"

# ==========================================
# 🔥 OTP MESSAGE PREMIUM EMOJI CONFIG
# ==========================================
OTP_MSG_EMOJI = {
    "sparkle_left":   "6131671783385862489",
    "sparkle_right":  "6131671783385862489",
    "divider":        "REPLACE_WITH_YOUR_ID_3",
    "country":        "5399898266265475100",
    "number":         "6204108584381322968",
    "otp":            "5197288647275071607",
    "sender":         "6069120605536393253",
    "message":        "6267032805910254913",
}

# ==========================================
# Premium Emoji Database
# ==========================================
PEM = {
    "ok": '<tg-emoji emoji-id="5352694861990501856">✅</tg-emoji>',
    "no": '<tg-emoji emoji-id="5420130255174145507">❌</tg-emoji>',
    "warn": '<tg-emoji emoji-id="5336944168944047463">⚠️</tg-emoji>',
    "admin": '<tg-emoji emoji-id="5353032893096567467">📊</tg-emoji>',
    "user": '<tg-emoji emoji-id="5352861489541714456">👤</tg-emoji>',
    "file": '<tg-emoji emoji-id="5352721946054268944">📁</tg-emoji>',
    "rocket": '<tg-emoji emoji-id="5352597830089347330">🚀</tg-emoji>',
    "graph": '<tg-emoji emoji-id="5352877703043258544">📊</tg-emoji>',
    "money": '<tg-emoji emoji-id="5445221832074483553">💸</tg-emoji>',
    "gift": '<tg-emoji emoji-id="5420396762189831222">🎁</tg-emoji>',
    "msg": '<tg-emoji emoji-id="5337302974806922068">💬</tg-emoji>',
    "gear": '<tg-emoji emoji-id="5420155432272438703">⚙️</tg-emoji>',
    "link": '<tg-emoji emoji-id="5420517437885943844">🔗</tg-emoji>',
    "trash": '<tg-emoji emoji-id="5422557736330106570">🗑</tg-emoji>',
    "upload": '<tg-emoji emoji-id="5353001161878182134">📤</tg-emoji>',
    "world": '<tg-emoji emoji-id="5336972142066047577">🌐</tg-emoji>',
    "lock": '<tg-emoji emoji-id="5353022963132174959">🔐</tg-emoji>',
    "phone": '<tg-emoji emoji-id="5337132498965010628">📱</tg-emoji>',
    "num": '<tg-emoji emoji-id="5352862640592949843">🔢</tg-emoji>',
    "pin": '<tg-emoji emoji-id="5352922460897452503">📍</tg-emoji>',
    "star": '<tg-emoji emoji-id="5352552689983067014">✨</tg-emoji>',
    "hi": '<tg-emoji emoji-id="5353027129250453493">👋</tg-emoji>'
}

GLOBAL_BODY_EMOJIS = {
    "➖": "5870818207383686839", "🚫": "5334807341109908955", "😒": "5334763399299506604",
    "🖥": "5334880948259427772", "🌐": "5334590977837403844", "🌟": "5337102391244263212",
    "🕓": "5336983442125001376", "⌛": "5337172996211648018", "💬": "5337302974806922068",
    "🔐": "5337255927735163754", "🍏": "5337132498965010628", "❔": "5336850036145823599",
    "⚠️": "5336944168944047463", "🔥": "5337267511261960341", "💸": "5445221832074483553",
    "🥚": "5348390922507817684", "👨‍⚖": "5334763399299506604", "🐁": "5348494358205207761",
    "🧻": "5348486915026884464", "⚗": "5346311574221000149", "🛴": "5348075478634766440",
    "📊": "5353032893096567467", "🔢": "5352862640592949843", "👤": "5352861489541714456",
    "📁": "5352721946054268944", "🚀": "5352597830089347330", "💎": "5352838545826420397",
    "📍": "5352922460897452503", "👋": "5353027129250453493", "✅": "5352694861990501856",
    "1️⃣": "5352651766288652742", "2️⃣": "5355186458418257716", "3️⃣": "5352867219028091093",
    "4️⃣": "5352566657216714037", "5️⃣": "5353086880835474989", "6️⃣": "5354859211975071385",
    "7️⃣": "5352859127309707652", "8️⃣": "5352957533600389988", "9️⃣": "5353060913463204207",
    "🔤": "5352727417842606016", "📣": "5352980533150259581", "📤": "5353001161878182134",
    "✨": "5352552689983067014", "🔹": "5352638632278660622", "🎙": "5355102594886833928",
    "💴": "5352985330628730418", "📅": "5352585194295564660", "📴": "5352974971167611327",
    "✏️": "5395444784611480792", "📱": "5337132498965010628", "🔗": "5420517437885943844",
    "❌": "5420130255174145507", "⚙️": "5420155432272438703", "🫂": "5420145051336485498",
    "➕": "5420323438508155202", "🗑": "5422557736330106570", "🎁": "5420396762189831222",
    "➤": "5420618897898381296", "🏢": "5420156334215565595", "💳": "5420161668564950878",
    "📝": "5192739271886282680", "🛡": "5190447043545438788", "🤝": "5192805934073685937",
    "💰": "5190576863226933563", "👀": "5190645917711114179", "🕹": "5193100774988617665",
    "🟢": "5192812028632274956", "🧪": "5190781475468915802", "🎨": "5190751148704833975",
    "📂": "5257969839313526622", "🌍": "5780471598922337683", "📌": "5318986077455795572",
    "📢": "5789428375261023681", "🆔": "5352862640592949843", "📈": "5352877703043258544",
    "🔔": "5352980533150259581", "🏦": "5445221832074483553", "🧾": "5192739271886282680",
    "👨‍⚖️": "5334763399299506604", "🔍": "5463352748751753567",
    "🔑": "5197288647275071607"
}

# ==========================================
# 🎨 NLOTP v5 · UI THEME ENGINE
# One font family · one divider · one card layout · coloured buttons everywhere
# ==========================================
UI_VERSION = "6.0"          # (kept: bumping it would overwrite admin-edited menu texts)
BOT_BUILD = "7.1"
UI_LINE = "╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌"
DIV = UI_LINE

_SC = dict(zip("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ"))
_UNSC = {v: k for k, v in _SC.items() if v != k}
_SC_SKIP = re.compile(r'(\{[^{}]*\}|https?://\S+|(?<![\w])[@#/]\w+|&#?\w+;)')
_HTML_TOK = re.compile(r'(<tg-emoji.*?</tg-emoji>|<code>.*?</code>|<pre>.*?</pre>|<[^>]+>)', re.S)


_MB = {}
for _i in range(26):
    _MB[chr(0x1D5D4 + _i)] = chr(65 + _i)
    _MB[chr(0x1D5EE + _i)] = chr(97 + _i)
for _i in range(10):
    _MB[chr(0x1D7EC + _i)] = str(_i)


def sc(text):
    """Small-caps font used for every label, heading and button."""
    text = "".join(_MB.get(c, c) for c in str(text))
    out = []
    for part in _SC_SKIP.split(str(text)):
        if part and _SC_SKIP.fullmatch(part):
            out.append(part)
        else:
            out.append("".join(_SC.get(c.lower(), c) if (c.isascii() and c.isalpha()) else c for c in part))
    return "".join(out)


def unsc(text):
    return "".join(_UNSC.get(c, c) for c in str(text))


def sc_html(s):
    """Small-caps only the text nodes of an HTML string (tags, emoji, <code> untouched)."""
    return "".join(p if (i % 2) else sc(p) for i, p in enumerate(_HTML_TOK.split(str(s))))


# ---------- reply-keyboard (main menu) labels ----------
BTN_GET = sc("GET NUMBER")
BTN_SEARCH = sc("SEARCH NUMBER")
BTN_TRAFFIC = sc("TRAFFIC")
BTN_LEADER = sc("LEADERBOARD")
BTN_STATUS = sc("MY STATUS")
BTN_ACCOUNT = sc("ACCOUNT")
BTN_DAILY = sc("DAILY BONUS")
BTN_PROMO = sc("PROMO CODE")
BTN_REFER = sc("REFER")
BTN_2FA = sc("2FA ONLINE")
BTN_HELP = sc("HELP")
BTN_SUPPORT = sc("SUPPORT")
BTN_ADMIN = sc("ADMIN PANEL")
LB_TOP = 200
LB_BOARD_TOP = 200

ALL_MENU_BTNS = [BTN_GET, BTN_SEARCH, BTN_TRAFFIC, BTN_LEADER, BTN_STATUS, BTN_ACCOUNT,
                 BTN_DAILY, BTN_PROMO, BTN_REFER, BTN_2FA, BTN_HELP, BTN_SUPPORT, BTN_ADMIN]

# old keyboards cached in users' apps keep sending the old labels until /start — map them
LEGACY_MENU_MAP = {
    "𝗚𝗘𝗧 𝗡𝗨𝗠𝗕𝗘𝗥": BTN_GET, "Search Number": BTN_SEARCH, "𝗧𝗥𝗔𝗙𝗙𝗜𝗖": BTN_TRAFFIC,
    "𝗟𝗘𝗔𝗗𝗘𝗥𝗕𝗢𝗔𝗥𝗗": BTN_LEADER, "𝗠𝗬 𝗦𝗧𝗔𝗧𝗨𝗦": BTN_STATUS, "𝗔𝗖𝗖𝗢𝗨𝗡𝗧": BTN_ACCOUNT,
    "𝗪𝗜𝗧𝗛𝗗𝗥𝗔𝗪𝗔𝗟": BTN_ACCOUNT, "𝗥𝗘𝗙𝗘𝗥": BTN_REFER, "2FA ONLINE": BTN_2FA,
    "🔐 2FA ONLINE": BTN_2FA, "𝗦𝗨𝗣𝗣𝗢𝗥𝗧": BTN_SUPPORT, "Admin Panel": BTN_ADMIN,
}


# ---------- text helpers ----------
def fmt_usd(x):
    try:
        s = f"{float(x):.6f}".rstrip("0").rstrip(".")
        return s if s else "0"
    except Exception:
        return str(x)


def ui_bar(frac, width=10):
    frac = max(0.0, min(1.0, float(frac)))
    n = int(round(frac * width))
    return "▰" * n + "▱" * (width - n)


def ui_head(title, ico=None):
    return f"{ico or PEM['star']} <b>{title}</b>\n{UI_LINE}\n"


def ui_row(ico, label, value):
    return f"{ico} <b>{label}</b>  ›  {value}\n"


def ui_note(text):
    return f"{UI_LINE}\n<i>{text}</i>"


def _card(title):
    return f"<b>◈ {title}</b>\n{UI_LINE}\n"


_RE_BOLD = re.compile(r'<b>(.*?)</b>', re.S)
_DIV_UNIT = r'(?:<tg-emoji[^>]*>➖</tg-emoji>|[➖━─═—–\-_▬╌▰▱\s])'
_RE_DIV_LINE = re.compile(rf'^{_DIV_UNIT}{{4,}}$')
_RE_BOX = re.compile(r'^[╔╚┏┗┌└╭╰][═━─╌]+[╗╝┓┛┐┘╮╯]?$')
_RE_WRAP = re.compile(r'[《«]\s*(.*?)\s*[》»]')
_RE_HEAD1 = re.compile(r'^(?:<tg-emoji[^>]*>[^<]*</tg-emoji>|[^\w<\s]{1,4})?\s*<b>[^<]{2,60}</b>\s*$')
_RE_LINE_DUP = re.compile('(?:' + re.escape(UI_LINE) + r'\n){2,}')


def ui_text(text):
    """Central text pass: one divider, no box art, bold labels in the bot font. Idempotent."""
    try:
        if not text:
            return text
        lines = []
        for ln in str(text).split("\n"):
            raw = ln.strip()
            if raw and _RE_BOX.match(raw):
                continue
            if raw and _RE_DIV_LINE.match(raw):
                lines.append(UI_LINE)
                continue
            lines.append(ln)
        if len(lines) > 1 and _RE_HEAD1.match(lines[0].strip()) and lines[1].strip() != UI_LINE:
            lines.insert(1, UI_LINE)
        t = "\n".join(lines)
        t = _RE_WRAP.sub(lambda m: "◈ <b>" + re.sub(r'</?b>', '', m.group(1)) + "</b>", t)
        t = _RE_BOLD.sub(lambda m: "<b>" + sc_html(m.group(1)) + "</b>", t)
        t = _RE_LINE_DUP.sub(UI_LINE + "\n", t)
        return t
    except Exception:
        return text


# ---------- button colour engine (Bot API `style`: primary / success / danger) ----------
_DANGER_CB = {"close_msg", "cancel_state", "cancel_2fa", "cancel_dxa_edit", "um_ban_unban",
              "delete_files", "del_all_flags", "md_reset_defaults"}
_DANGER_PRE = ("bk_a_no_", "bk_l_no_", "bk_cancel_", "bk_adm_rev_", "bk_adm_end_", "del_", "md_delbtn_", "wrej_", "del_b_", "do_del_pnl_", "list_del_", "nx_del_",
               "fr_del_", "vx_del_", "zenex_del_", "promo_del_", "cancel_")
_SUCCESS_PRE = ("bk_a_ok_", "bk_l_ok_", "bk_list", "bk_file_", "wapp_", "add_", "md_addbtn_", "up_", "fr_add", "nx_add", "vx_add", "zenex_add",
                "check_fj", "acc_withdraw", "dxa_rep_now", "gen_2fa", "daily_claim", "promo_new",
                "upload_num", "test_", "sel_wm_", "c_n_", "ref_2fa_", "refresh_")
_DANGER_TXT = ("close", "cancel", "delete", "del:", "reject", "remove", "clear", "reset",
               "turn off", "stop", "disable")
_SUCCESS_TXT = ("add", "approve", "confirm", "claim", "upload", "refresh", "withdraw", "generate",
                "new ", "contact", "join", "check", "save", "test", "create", "send", "submit",
                "redeem", "turn on", "download", "copy", "change", "get ", "paid", "recheck")


def _pick_style(b):
    st = b.get("style")
    if st in ("primary", "success", "danger"):
        return st
    cb = str(b.get("callback_data") or "")
    t = unsc(b.get("text", "")).lower().strip()
    if t.startswith("change country"):
        return "danger"
    if t.startswith("change number"):
        return "success"
    if t.startswith("otp group"):
        return "primary"
    if "copy_text" in b and str(b.get("text", "")).startswith("+"):
        return "primary"
    if cb in _DANGER_CB or cb.startswith(_DANGER_PRE):
        return "danger"
    if re.search(r'(^|[:\s])off$', t) or t.startswith(_DANGER_TXT):
        return "danger"
    if cb.startswith(_SUCCESS_PRE) or "copy_text" in b:
        return "success"
    if re.search(r'(^|[:\s])on$', t) or t.startswith(_SUCCESS_TXT):
        return "success"
    return "primary"


def _tidy_numbers(rows):
    """Compact number screen: numbers 2-per-row, Change Number beside the number, Country + Group side by side."""
    def is_num(r): return len(r) == 1 and r[0].get("copy_text") and str(r[0].get("text", "")).startswith("+")
    idxs = [i for i, r in enumerate(rows) if is_num(r)]
    if not idxs:
        return rows
    nums = [rows[i][0] for i in idxs]
    cn = cc = og = None
    keep = []
    for i, r in enumerate(rows):
        if i in idxs: continue
        if len(r) == 1:
            b = r[0]; t = unsc(b.get("text", "")).lower()
            if cn is None and str(b.get("callback_data", "")).startswith("c_n_") and t.startswith("change number"): cn = b; continue
            if cc is None and t.startswith("change country"): cc = b; continue
            if og is None and t.startswith("otp group"): og = b; continue
        keep.append((i, r))
    head = [r for i, r in keep if i < idxs[0]]
    tail = [r for i, r in keep if i > idxs[0]]
    out = list(head)
    for k in range(0, len(nums), 2):
        out.append(nums[k:k + 2])
    if cn:
        if len(out[-1]) == 1: out[-1].append(cn)
        else: out.append([cn])
    pair = [b for b in (cc, og) if b]
    if pair: out.append(pair)
    return out + tail


def style_markup(markup):
    """Gives EVERY button (inline + reply keyboard) the bot font and a Telegram colour."""
    try:
        m = json.loads(json.dumps(markup))
    except Exception:
        return markup
    if not isinstance(m, dict):
        return markup
    for key in ("inline_keyboard", "keyboard"):
        for row in m.get(key, []) or []:
            for btn in row:
                if not isinstance(btn, dict) or "text" not in btn:
                    continue
                if (btn.get("copy_text") or {}).get("text") != btn["text"]:
                    btn["text"] = sc(btn["text"])
                btn["style"] = _pick_style(btn)
    return m


def strip_button_style(markup):
    try:
        m = json.loads(json.dumps(markup))
        for key in ("inline_keyboard", "keyboard"):
            for row in m.get(key, []) or []:
                for btn in row:
                    if isinstance(btn, dict):
                        btn.pop("style", None)
        return m
    except Exception:
        return markup


# ---------- rank system ----------
RANKS = [
    (0, "ROOKIE", "🌱"), (25, "BRONZE", "🥉"), (100, "SILVER", "🥈"), (300, "GOLD", "🥇"),
    (800, "PLATINUM", "💠"), (2000, "DIAMOND", "💎"), (5000, "LEGEND", "👑"),
]


def rank_index(total):
    total = int(total or 0)
    idx = 0
    for i, (need, _, _) in enumerate(RANKS):
        if total >= need:
            idx = i
    return idx


def rank_info(total):
    total = int(total or 0)
    i = rank_index(total)
    need, name, ico = RANKS[i]
    if i + 1 < len(RANKS):
        nxt_need, nxt_name, _ = RANKS[i + 1]
        frac = (total - need) / float(max(1, nxt_need - need))
        return {"name": name, "ico": ico, "next": nxt_name, "left": nxt_need - total, "frac": frac}
    return {"name": name, "ico": ico, "next": None, "left": 0, "frac": 1.0}


DEFAULT_CUSTOM_MESSAGES = {
    "start": {"text": (
        f"{PEM['star']} <b>NL NUMBER HUB</b>\n{UI_LINE}\n"
        f"<blockquote>{PEM['rocket']} Instant virtual numbers with live OTP delivery.\n"
        f"{PEM['money']} Earn USDT on every OTP and every referral.\n"
        f"{PEM['gift']} Climb from Rookie to Legend as you collect OTPs.</blockquote>\n"
        f"{UI_LINE}\n<i>Pick an option from the menu below.</i>"), "buttons": []},
    "get_number": {"text": f"{PEM['pin']} <b>SELECT SERVICE</b>\n{UI_LINE}\n<i>Choose the app you need a number for.</i>", "buttons": []},
    "select_country": {"text": f"{PEM['world']} <b>SELECT COUNTRY</b>\n{UI_LINE}\n<i>Service:</i> <b>{{service}}</b>", "buttons": []},
    "search_number": {"text": (
        f"{PEM['num']} <b>SEARCH NUMBER</b>\n{UI_LINE}\n"
        f"<blockquote>Enter 3 to 9 digits to search for a number.</blockquote>\n"
        f"📝 <b>EXAMPLES</b>  ›  <code>880</code> · <code>9227373</code>\n"
        f"{UI_LINE}\n<i>Fast number lookup</i>"), "buttons": []},
    "traffic": {"text": (
        f"{PEM['graph']} <b>TRAFFIC OVERVIEW</b>\n{UI_LINE}\n"
        f"{PEM['ok']} <b>AVAILABLE</b>  ›  {{avail}}\n"
        f"{PEM['rocket']} <b>ASSIGNED</b>  ›  {{assigned}}"), "buttons": []},
    "refer": {"text": (
        f"{PEM['gift']} <b>REFER &amp; EARN</b>\n{UI_LINE}\n"
        f"{PEM['link']} <b>YOUR LINK</b>\n<code>{{ref_link}}</code>\n\n"
        f"{PEM['user']} <b>TOTAL REFERS</b>  ›  <b>{{total_ref}}</b>\n"
        f"{PEM['money']} <b>PER REFER</b>  ›  <b>${{ref_reward}} USDT</b>"), "buttons": []},
    "withdrawal": {"text": (
        f"{PEM['money']} <b>WITHDRAWAL</b>\n{UI_LINE}\n"
        f"🔐 <b>TOTAL OTP</b>  ›  {{total_otp}}\n"
        f"🫂 <b>TOTAL REFER</b>  ›  {{total_ref}}\n"
        f"💰 <b>BALANCE</b>  ›  ${{bal}} USDT\n"
        f"🏦 <b>MINIMUM</b>  ›  ${{min_w}} USDT\n"
        f"{UI_LINE}\n<i>Select a method:</i>"), "buttons": []},
    "support": {"text": f"{PEM['msg']} <b>SUPPORT</b>\n{UI_LINE}\n<i>Our team is here to help. Tap below to contact us.</i>", "buttons": []}
}

# ---- one-time UI migration: swap old-style stored menu texts for the new design (buttons are kept) ----
_UI_MIGRATED = False
_OLD_UI_MARKERS = ("daily bonus", "╔", "╚", "┏", "➖", "━", "《", "«", "Traffic Overview")
_OLD_UI_EXACT = (f"{PEM['pin']} Select a service:", "📌 Select a country for {service}:", f"{PEM['msg']} Contact us for any help:")

def _migrate_ui():
    global _UI_MIGRATED
    if str(bot_settings.get("ui_version", "")) == UI_VERSION:
        return
    cm = bot_settings.setdefault("custom_messages", {})
    for k, v in DEFAULT_CUSTOM_MESSAGES.items():
        cur = cm.get(k) or {}
        old_txt = str(cur.get("text", ""))
        if (not old_txt) or any(m in old_txt for m in _OLD_UI_MARKERS) or old_txt in _OLD_UI_EXACT:
            cm[k] = {"text": v["text"], "buttons": cur.get("buttons", [])}
    bot_settings["ui_version"] = UI_VERSION
    _UI_MIGRATED = True


# ==========================================
# Firebase Setup
# ==========================================
firebase_credentials_json = r"""
{
  "type": "service_account",
  "project_id": "nl-number-bot",
  "private_key_id": "9faf24b6863e48f122e4956b8b36fa0dae11e786",
  "private_key": "-----BEGIN PRIVATE KEY-----\nMIIEvgIBADANBgkqhkiG9w0BAQEFAASCBKgwggSkAgEAAoIBAQDQ+Pz4bh0WF8Z3\ndtNsYxuYhn9rOsWli2x60VjFcqCG+MP5d+gDzxJiUKvdeJghJitcKkNmjZAjWhOh\nTck4y6s9Sy27sHNv2XR6DXaf7AAbCZelMbyGwB1JRlo72BM9JsIqRpz7RkRJVGGF\nuBET0G9q6qaygwQHj6qUREwYbkSpEc8vw7VmvzOqEBO6qa7LVPjJMQX71ppnJunj\nw1+DJWd7pqrc35AYcF6HBHFdragc4qP20PQJIGHAoMozUw9k2TwuAaURCHD0RXG3\nI5SN9+nlF11lJQFoAsgn1OZic8Lf07AmaajPtgdBHvM6lfHeh1wWW/wVBMPJlacJ\ngOuhiHQrAgMBAAECggEAXeje6he164VAs9QK/CTntFoQ7dPKGXR4ChOFNKooGK+3\nhicL9ZY7eUIukgcNOqxoBPGbO313nmNu+ei2elcQu6lKwpNvtP6AmQ7u1bxdackc\nRGj/A4FXR+QdTdJzBuKhlBUKm+M+ccPBVbHbvs9HGsGbqxI0n99AtYOhvMLlCSK/\nTgYa4ghOWHIkt+XvQ/5Epo939fRAk4etCIVexMwPO2h4qKmvbYtdOJEPgsD+lXyv\nuZ/hcD/wMOc8KlVQHikptJ3cyVlz/qurerKOPEVhOohS0PcLS71CK5hB9/FNTK6/\nhfU/JtiG++YJGYYgGpw8wPUjTdB5NfZszobN2dGEQQKBgQDsRSAoQGYhCddbAi4z\nXARsFoUKLSgFb4uBSgLXZ4IbiFrb8OhaJ/RiHxNknStzrJ/IJtdndg7AwIv8nvkE\ntpnkY0baTQHePt9MRu17hejRrfDfhQoKNZczwjj7jNM97wpV/bj4xQk4Hp82oKzJ\nv+s8c4RHWdD2B2I/inXd+Y3WwQKBgQDibE+M2mJ5eG/stoeUks4J2KAhrQPW8ptY\n4h7L8xcJxaxM6jK5zaONAbSGY4F54ZEVL/HxXmdPGm63FDlEmygj3uHO3vg2/tn7\neArw+YdjAR5sGOSfqvWqaC/ayW3v3ByQ0qA0yOG83UGb3H7vrKJPLlmUPXHZTot3\nsLtDivGR6wKBgQCu+baJ+L9p4lbp4GCEyrW/sqHOWojUFbq0AjK+gbqaV04qqmv5\nMLPM4wTCs58VaJdgbFuEFKtyVmaVrMnwkqa/vEIhs3wZsmg+nhyMKSy19GJ5tpYr\n32pd+42lxbI/oML/0gpluc5NEGiK1U2BkC9PMqGZEcwuGGPLeOg3fvRrQQKBgQCS\nUWnq3OlME/9IGgBti5zoEfwRJwxXKDopax55r6KQpxQcNDAJkBEDuzlcqwrtp02p\nQm14DAh4vt0TJFeJtTZwT8TeeYovh+t3rPBtHuNVoFB3jHKZl9HfiCp8mTSZD0XK\ndMIgujveX6DZRtkkqwvMXWh3+mkLA83uz9+D21MWdwKBgAS24mUkIcVLjz7Fhe9G\nmWwwCzlEnBttT/IGbokQcQFuw3hFCBaMp39vUQrB7TKOqkITfQNOzA0o7KaG2nL5\nCj9T7CdVhFTDJo1uFQD/qfN6x0wpl+6kBJGVRTuqYpGQL/7Q+FcZ6oDdCKL5lmzQ\noqOMcIpl9CLmpg5ETkWAYmyN\n-----END PRIVATE KEY-----\n",
  "client_email": "firebase-adminsdk-fbsvc@nl-number-bot.iam.gserviceaccount.com",
  "client_id": "114658364593148200466",
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token",
  "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
  "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/firebase-adminsdk-fbsvc%40nl-number-bot.iam.gserviceaccount.com",
  "universe_domain": "googleapis.com"
}
"""
try:
    cred_dict = json.loads(firebase_credentials_json)
    cred = credentials.Certificate(cred_dict)
    firebase_admin.initialize_app(cred)
    db = firestore.client()
    print("✅ Firebase Connected! (Full Sync Enabled)")
except Exception as e:
    print(f"❌ Firebase Error: {e}")
    db = None

bot_settings = {
    "admins": [OWNER_ID],
    "panels": [], 
    "fw_groups": [], 
    "otp_link": "https://t.me/your_otp_group",
    "withdraw_on": True,
    "min_withdraw": 0.5,
    "otp_reward": 0.001,
    "refer_reward": 0.002,
    "cooldown": 10,
    "num_req": 3,
    "num_share": 1, 
    "support_link": "https://t.me/gOTPMethod",
    "w_methods": ["bKash", "Nagad"],
    "w_group": "-1004429093864", 
    "zenex_keys": [],
    "zenex_services": {},
    "zenex_search_countries": [],
    "zenex_auto": False,
    "zenex_on": True,
    "firstroot_keys": [],
    "firstroot_services": {},
    "firstroot_search_countries": [],
    "firstroot_auto": False,
    "firstroot_on": True,
    "fj_on": False,
    "fj_channels": [], 
    "stex_keys": [], 
    "voltx_keys": [],
    "search_countries": [],
    "stex_services": {},
    "voltx_services": {},
    "premium_flags": {
        "1": {"char": "🇺🇸", "iso": "US", "name": "United States", "id": "5913463998522592692"},
        "880": {"char": "🇧🇩", "iso": "BD", "name": "Bangladesh", "id": "5911365056594973179"},
        "91": {"char": "🇮🇳", "iso": "IN", "name": "India", "id": "5913754823643107921"},
        "92": {"char": "🇵🇰", "iso": "PK", "name": "Pakistan", "id": "5913705895375672082"},
        "44": {"char": "🇬🇧", "iso": "GB", "name": "United Kingdom", "id": "5293993521026453119"}
    },
    "premium_apps": {
        "FACEBOOK": {"char": "🚫", "id": "5334807341109908955", "name": "Facebook"},
        "WHATSAPP": {"char": "🚫", "id": "5334759662677957452", "name": "WhatsApp"}
    },
    "custom_messages": DEFAULT_CUSTOM_MESSAGES.copy(),
    "stex_auto": False,
    "voltx_auto": False,
    "ui_version": "",
    "promos": {},
    "daily_bonus_on": True,
    "daily_bonus_base": 0.001,
    "daily_bonus_step": 0.0005,
    "daily_bonus_cap": 7,
    "maintenance_on": False,
    "broadcast_on": True,
    "bank_cfg": {},
    "bank_orders": {}
}

FS_KEYS = [
    "admins", "panels", "fw_groups", "otp_link", "withdraw_on", 
    "min_withdraw", "otp_reward", "refer_reward", "cooldown", 
    "num_req", "num_share", "support_link", "w_methods", "w_group", 
    "stex_keys", "voltx_keys", "search_countries", "stex_services", "voltx_services",
    "fj_on", "fj_channels", "voltx_auto", "stex_auto",
    "firstroot_keys", "firstroot_services", "firstroot_search_countries", "firstroot_auto",
    "zenex_keys", "zenex_services", "zenex_search_countries", "zenex_auto", "number_active_seconds", "live_report_minutes", "live_report_on", "lb_hours", "lb_hours"
]

FS_KEYS += ["bank_cfg"]
FS_KEYS += ["ui_version", "promos", "daily_bonus_on", "daily_bonus_base", "daily_bonus_step", "daily_bonus_cap", "maintenance_on", "broadcast_on"]

number_batches = {}
used_numbers_list = []
stex_assigned_numbers = {} 
voltx_assigned_numbers = {}
STEX_BASE_URL = "https://api.2oo9.cloud/MXS47FLFX0U/tness/@public/api"
VOLTX_BASE_URL = "https://api.2oo9.cloud/MXS47FLFX0U/tnevs/@public/api"
FIRSTROOT_BASE_URL = "https://2eee7.com/@Access/@Bot/2eee7/@public/api"
ZENEX_BASE_URL = "https://api.zenexnetwork.com/v1"
ZENEX_WEB_URL = "https://www.zenexnetwork.com/api/v1"
total_uploaded_stats = 0
total_assigned_stats = 0
# ==========================================
# 💾 PERSISTENT "ALREADY FORWARDED" REGISTRY
# প্রতি রিফ্রেশের পর ডিস্কে সেভ — restart দিলে আগের OTP আর গ্রুপে যাবে না
# ==========================================
SEEN_FILE = "NL_seen_otps.json"
SEEN_SAVE_INTERVAL = 1      # সেকেন্ড: পরিবর্তন হলে এই বিরতিতে ডিস্কে সেভ
_seen_save_lock = threading.Lock()

class OrderedSeen:
    """ইনসারশন-অর্ডারড সেট: পুরোনোগুলো আগে যায় (প্রুনিংয়ে ঠিকটা বাদ পড়ে), আর পরিবর্তন ট্র্যাক করে।"""
    def __init__(self):
        self._d = {}
        self.dirty = False
    def add(self, k):
        if k not in self._d:
            self._d[k] = None
            self.dirty = True
    def discard(self, k):
        if k in self._d:
            del self._d[k]
            self.dirty = True
    def __contains__(self, k):
        return k in self._d
    def __len__(self):
        return len(self._d)
    def __iter__(self):
        return iter(list(self._d))

processed_otps = OrderedSeen()

def save_seen():
    """বর্তমান অবস্থার স্ন্যাপশট ডিস্কে লেখে (আগেরটা বাদ, নতুনটা সেভ)। tmp ফাইল → replace, তাই অর্ধেক-লেখা ফাইল হয় না।"""
    with _seen_save_lock:
        try:
            processed_otps.dirty = False
            keys = list(processed_otps)
            tmp = SEEN_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"keys": keys, "saved_at": time.time()}, f)
            os.replace(tmp, SEEN_FILE)
        except Exception as e:
            processed_otps.dirty = True
            print(f"⚠️ seen-OTP save error: {e}")

def _seen_saver_thread():
    while True:
        time.sleep(SEEN_SAVE_INTERVAL)
        if processed_otps.dirty:
            save_seen()

def load_seen():
    if not os.path.exists(SEEN_FILE):
        print("ℹ️ OTP state file নেই — প্রথমবার চালু হচ্ছে")
    else:
        try:
            with open(SEEN_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            for k in data.get("keys", []):
                processed_otps.add(str(k))
            print(f"✅ Restored {len(processed_otps)} already-forwarded OTP keys")
        except Exception as e:
            print(f"❌ OTP state load error (fresh start): {e}")
    processed_otps.dirty = False
    atexit.register(save_seen)

# ---- END PERSISTENCE ----
recent_traffic = []
range_label_map = {}   # normalized number -> range name (batch 'country' label, e.g. ITALY S1)
user_banned_cache = {}
panel_sessions = {}

def zenex_api_call(endpoint, method="GET", payload=None, api_key=None):
    url = f"{ZENEX_BASE_URL}/{endpoint}"
    headers = {"mapikey": api_key} if api_key else {}
    try:
        if method.upper() == "POST":
            res = requests.post(url, json=payload, headers=headers, timeout=15)
        else:
            res = requests.get(url, headers=headers, timeout=15)
        return res.json()
    except Exception as e:
        return {"meta": {"code": 500, "status": "error"}, "error": str(e)}

def firstroot_api_call(endpoint, method="GET", payload=None, api_key=None):
    url = f"{FIRSTROOT_BASE_URL}/{endpoint}"
    headers = {"X-API-Key": api_key} if api_key else {}
    try:
        if method.upper() == "POST":
            res = requests.post(url, json=payload, headers=headers, timeout=10)
        else:
            res = requests.get(url, headers=headers, timeout=10)
        return res.json()
    except Exception as e:
        return {"meta": {"code": 500, "status": "error"}, "error": str(e)}

def fetch_firstroot_number(api_key, range_str, used_numbers_cache=None, max_retries=5):
    if used_numbers_cache is None:
        used_numbers_cache = set()
    for attempt in range(max_retries):
        try:
            range_with_xxx = range_str + "XXX" if not range_str.endswith("X") else range_str
            payload = {"range": range_with_xxx}
            res = firstroot_api_call("getnum", method="POST", payload=payload, api_key=api_key)
            if res.get("meta", {}).get("code") == 200 and res.get("data"):
                num_str = str(res["data"].get("no_plus_number", "")).replace("+", "")
                if not num_str:
                    num_str = str(res["data"].get("national_number", ""))
                if num_str and num_str not in used_numbers_cache:
                    used_numbers_cache.add(num_str)
                    return num_str, used_numbers_cache
                elif num_str:
                    continue
            else:
                continue
        except Exception as e:
            continue
    return None, used_numbers_cache

def fetch_cpt_panel_cdrs(p, session, check_url):
    res = session.get(check_url, timeout=15)
    html_text = res.text
    if "login" in html_text.lower() or "signin" in html_text.lower() or any(x in html_text for x in ["Sign in to your account", "Please sign in", "Welcome back!"]):
        raise Exception("Session expired")
    soup = BeautifulSoup(html_text, 'html.parser')
    s_ajax_source = ""
    for script in soup.find_all("script"):
        script_text = script.string or ""
        match = re.search(r'sAjaxSource":\s*"([^"]+)"', script_text)
        if match:
            s_ajax_source = match.group(1)
            break
    results = []
    n_col_name = p.get("num_col_name", "number").lower()
    m_col_name = p.get("msg_col_name", "message").lower()
    n_idx = int(p.get("num_col_idx", 1)) - 1 if p.get("num_col_idx") else 1
    m_idx = int(p.get("msg_col_idx", 2)) - 1 if p.get("msg_col_idx") else 2
    if s_ajax_source:
        baseUrl = p.get("login_url", "").split("/client")[0].split("/login")[0].strip()
        if not baseUrl.startswith("http"):
            baseUrl = "http://" + baseUrl
        full_ajax_url = ""
        if s_ajax_source.startswith("http"):
            full_ajax_url = s_ajax_source
        elif s_ajax_source.startswith("/"):
            full_ajax_url = f"{baseUrl}{s_ajax_source}"
        else:
            last_slash_idx = check_url.rfind("/")
            current_dir = check_url[:last_slash_idx]
            full_ajax_url = f"{current_dir}/{s_ajax_source}"
        if "iDisplayLength" not in full_ajax_url:
            query_params = "sEcho=1&iColumns=7&iDisplayStart=0&iDisplayLength=10000&sSearch=&iSortingCols=1&iSortCol_0=0&sSortDir_0=desc"
            divider = "&" if "?" in full_ajax_url else "?"
            full_ajax_url += f"{divider}{query_params}"
        ajax_headers = {"Referer": check_url, "X-Requested-With": "XMLHttpRequest"}
        ajax_res = session.get(full_ajax_url, headers=ajax_headers, timeout=15)
        data_dict = ajax_res.json()
        rows = data_dict.get("aaData", [])
        for row_val in rows:
            if not isinstance(row_val, list):
                continue
            if len(row_val) < max(n_idx, m_idx) + 1:
                continue
            num_val = row_val[n_idx] if (0 <= n_idx < len(row_val)) else row_val[2]
            msg_val = row_val[m_idx] if (0 <= m_idx < len(row_val)) else row_val[4]
            clean_num = re.sub(r'\D', '', str(num_val))
            if clean_num and 5 <= len(clean_num) <= 18:
                otp = extract_otp_code(msg_val)
                if otp and len(msg_val) > 4:
                    results.append({"number": clean_num, "message": msg_val, "otp": otp})
    else:
        tables = soup.find_all('table')
        for table in tables:
            rows = table.find_all('tr')
            if not rows: continue
            final_n_idx = n_idx
            final_m_idx = m_idx
            header_cells = rows[0].find_all(['th', 'td'])
            for i, cell in enumerate(header_cells):
                c_text = cell.get_text(strip=True).lower()
                if n_col_name in c_text: final_n_idx = i
                if m_col_name in c_text: final_m_idx = i
            for row in rows:
                cols = row.find_all(['td', 'th'])
                if all(c.name == 'th' for c in cols): continue
                if len(cols) > max(final_n_idx, final_m_idx):
                    num_text = cols[final_n_idx].get_text(separator=" ", strip=True)
                    msg_text = cols[final_m_idx].get_text(separator=" ", strip=True)
                    clean_num = re.sub(r'\D', '', num_text)
                    if clean_num and 5 <= len(clean_num) <= 18:
                        otp = extract_otp_code(msg_text)
                        if otp and len(msg_text) > 4:
                            results.append({"number": clean_num, "message": msg_text, "otp": otp})
    return results, html_text

# ==========================================
# 🔐 OTP EXTRACTION v7
# ==========================================
_OTP_ZW = re.compile(r'[\u200B-\u200F\u202A-\u202E\u2060\uFEFF]')
_OTP_KW = (r'(?:code|c[oóò]d(?:igo|ice|e|ighe)?|k[oó]d|kode|otp|pin|passcode|password|verification|verify|auth\w*|confirm\w*|'
           r'security|token|验证码|驗證碼|验证|驗證|确认码|確認碼|校验码|动态码|動態碼|密码|認証|認証コード|確認コード|코드|인증|인증번호|'
           r'код|кода|رمز|كود|কোড|কোডটি|कोड|κωδικ\w*|mã|m[aã]\s*x[aá]c)')
_DIG = r'(?<![\d])(?<!\d[-\s])(\d{4,8})(?![\d])(?![-\s]\d)'

_RE_PREFIXED = re.compile(r'(?<![A-Za-z0-9])(?:FB|IG|G|WA|TG|TT|SC|MS|AP)[-\s](\d{4,8})(?!\d)', re.I)
_RE_FB_BRACKET = re.compile(r'<#>\s*(\d{4,8})(?!\d)')
_RE_MULTI = re.compile(r'(?<!\d)(\d{3}[-\s]+\d{3}|\d{2}[-\s]+\d{2}[-\s]+\d{2})(?![-\s]*\d)')
_RE_KW_DIGITS = re.compile(_OTP_KW + r'[^\d\n]{0,32}?' + _DIG, re.I)
_RE_DIGITS_KW = re.compile(_DIG + r'[^\d\n]{0,24}?(?:is your|is the|is ur|es tu|es su|est votre|est ton|ist dein|é o seu|è il tuo|是您的|是你的|是|は|이|—|-|:)', re.I)
_RE_ANY = re.compile(_DIG)


def extract_otp_code(text):
    t = _OTP_ZW.sub('', str(text or ''))
    if not t.strip():
        return None
    m = _RE_PREFIXED.search(t)
    if m:
        return m.group(1)
    m = _RE_FB_BRACKET.search(t)
    if m:
        return m.group(1)
    m = _RE_MULTI.search(t)
    if m:
        return re.sub(r'\s+', '', m.group(1))
    m = _RE_KW_DIGITS.search(t)
    if m:
        return m.group(1)
    m = _RE_DIGITS_KW.search(t)
    if m:
        return m.group(1)
    cands = _RE_ANY.findall(t)
    if not cands:
        return None
    non_year = [c for c in cands if not (len(c) == 4 and c[:2] in ("19", "20"))]
    return (non_year or cands)[0]

def _pe(eid, char):
    if eid and not eid.startswith("REPLACE"):
        return f'<tg-emoji emoji-id="{eid}">{char}</tg-emoji>'
    return char

def get_owner_reward(session_data, act_num, clean_api_num):
    global_reward = float(bot_settings.get("otp_reward", 0.0))
    rewards = session_data.get("rewards", {})
    if not rewards:
        return global_reward

    if act_num in rewards:
        return float(rewards[act_num])

    act_clean = str(act_num).replace("+", "").replace(" ", "").replace("-", "").strip()
    for r_num, r_val in rewards.items():
        r_clean = str(r_num).replace("+", "").replace(" ", "").replace("-", "").strip()
        if len(r_clean) >= 8 and len(clean_api_num) >= 8:
            if r_clean.endswith(clean_api_num[-8:]) or clean_api_num.endswith(r_clean[-8:]):
                return float(r_val)
    return global_reward

def build_otp_message(num, otp, msg_text, service_name=None, is_group=False):
    SPARKLE_L = OTP_MSG_EMOJI.get("sparkle_left",  "")
    SPARKLE_R = OTP_MSG_EMOJI.get("sparkle_right", "")
    C_ICON    = OTP_MSG_EMOJI.get("country",       "")
    N_ICON    = OTP_MSG_EMOJI.get("number",        "")
    O_ICON    = OTP_MSG_EMOJI.get("otp",           "")
    S_ICON    = OTP_MSG_EMOJI.get("sender",        "")

    char, iso, flag_id = get_flag_info_from_num(num)
    country_name = iso
    clean_num_ = str(num).replace("+", "").replace(" ", "")
    for code, fdata in sorted(bot_settings.get("premium_flags", {}).items(), key=lambda kv: -len(kv[0])):
        if clean_num_.startswith(code):
            country_name = fdata.get("name", iso)
            break
    else:
        _bi = builtin_country(clean_num_)
        if _bi:
            country_name = _bi[1]

    if flag_id:
        country_flag_html = f'<tg-emoji emoji-id="{flag_id}">{char}</tg-emoji>'
    else:
        country_flag_html = char

    apps_db = bot_settings.get("premium_apps", {})
    # 1) SMS body decides  2) panel-supplied name is a fallback only when it is a known app
    detected = detect_service(msg_text) if msg_text else None
    final_service = "***"
    if detected:
        final_service = detected
    elif service_name:
        s_upper = str(service_name).upper().strip()
        if s_upper not in ("FIRSTROOT SERVICE", "VOLTX SERVICE", "STEX SERVICE", "ZENEX SERVICE", "STEXSMS SERVICE", "PANEL", "UNKNOWN", "") \
                and any(s_upper == str(k).upper() for k in apps_db.keys()):
            final_service = service_name

    app_full_name, app_icon_html = get_service_info_html(final_service, msg_text)
    if not app_full_name or app_full_name.upper().strip() in ["FIRSTROOT SERVICE", "VOLTX SERVICE", "STEX SERVICE", "ZENEX SERVICE", "STEXSMS SERVICE", "PANEL", "UNKNOWN", ""]:
        app_full_name, app_icon_html = "***", "📱"

    display_num = f"+{num}" if not str(num).startswith("+") else str(num)
    masked = mask_number(display_num) if is_group else display_num
    safe_msg = html.escape(str(msg_text)) if msg_text else ""

    if not is_group:
        svc = f"  ·  {app_icon_html} <b>{html.escape(app_full_name)}</b>" if app_full_name != "***" else f"  ·  {app_icon_html}"
        return f"{country_flag_html} <b>{country_name}</b>{svc}\n{_pe(N_ICON, '📞')} <code>{masked}</code>"

    if is_group:
        sparkle_l = _pe(SPARKLE_L, "✨")
        sparkle_r = _pe(SPARKLE_R, "✨")
        return (
            f"{sparkle_l} <b>NEW OTP ALERT</b> {sparkle_r}\n\n"
            f"{country_flag_html} <b>{html.escape(str(country_name))}</b>\n"
            f"{_pe(N_ICON, '📲')} <code>{masked}</code>\n"
            f"{_pe(O_ICON, '🔑')} ᴄᴏᴅᴇ: <code>{otp}</code>\n"
            f"{app_icon_html} ᴀᴘᴘ: <b>{html.escape(app_full_name)}</b>\n\n"
            f"<blockquote>{safe_msg}</blockquote>"
        )

def generate_emoji_txt(mode):
    content = ""
    if mode == "flags":
        for code, data in bot_settings.get("premium_flags", {}).items():
            content += f"{data.get('name')} ({code}) ({data.get('iso')}) {data.get('char')} {{{json.dumps({'emoji': data.get('char'), 'id': data.get('id')})}}}\n"
    else:
        for name, data in bot_settings.get("premium_apps", {}).items():
            content += f"{data.get('name')} {data.get('char')} {{{json.dumps({'emoji': data.get('char'), 'id': data.get('id')})}}}\n"
    return content

user_active_sessions = {}
NUMBER_ACTIVE_SECONDS = 60
grace_sessions = {}

def load_db():
    global bot_settings, number_batches, used_numbers_list, total_uploaded_stats, total_assigned_stats, recent_traffic, stex_assigned_numbers, voltx_assigned_numbers
    if db:
        try:
            doc = db.collection('settings').document('bot_config').get()
            if doc.exists:
                fs_data = doc.to_dict()
                for k in FS_KEYS:
                    if k in fs_data:
                        bot_settings[k] = fs_data[k]
                print("✅ Config Loaded from Firestore!")
            else:
                fs_data = {k: bot_settings[k] for k in FS_KEYS}
                db.collection('settings').document('bot_config').set(fs_data)
                print("✅ Firestore Config Initialized!")
        except Exception as e:
            print(f"❌ Error loading from Firestore: {e}")
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding='utf-8') as f:
                data = json.load(f)
                saved_settings = data.get("bot_settings", {})
                for key, val in saved_settings.items():
                    if key not in FS_KEYS:
                        if key == "custom_messages":
                            for m_key, m_val in val.items():
                                bot_settings["custom_messages"][m_key] = m_val
                        else:
                            bot_settings[key] = val
                for m_key, m_val in DEFAULT_CUSTOM_MESSAGES.items():
                    if m_key not in bot_settings["custom_messages"]:
                        bot_settings["custom_messages"][m_key] = m_val
                number_batches = data.get("number_batches", {})
                used_numbers_list = data.get("used_numbers_list", [])
                total_uploaded_stats = data.get("total_uploaded_stats", 0)
                total_assigned_stats = data.get("total_assigned_stats", 0)
                recent_traffic = data.get("recent_traffic", [])
                stex_assigned_numbers = data.get("stex_assigned_numbers", {})
                voltx_assigned_numbers = data.get("voltx_assigned_numbers", {})
            print("✅ Local Stock/UI DB Loaded Successfully!")
        except Exception as e:
            print(f"❌ Error loading local DB: {e}")
    
    _migrate_ui()
    bot_settings["w_group"] = WITHDRAW_GROUP_ID
    print(f"✅ [FORCE SET] w_group = '{bot_settings['w_group']}'")

def _write_local_db_now():
    """লোকাল ডাটাবেস ডিস্কে লেখে (কমপ্যাক্ট JSON + অ্যাটমিক রাইট)।"""
    data = None
    for _ in range(5):
        try:
            data = json.dumps({
                "bot_settings": {k: v for k, v in bot_settings.items() if k not in FS_KEYS},
                "number_batches": number_batches,
                "used_numbers_list": used_numbers_list,
                "total_uploaded_stats": total_uploaded_stats,
                "total_assigned_stats": total_assigned_stats,
                "recent_traffic": recent_traffic,
                "stex_assigned_numbers": stex_assigned_numbers,
                "voltx_assigned_numbers": voltx_assigned_numbers
            }, ensure_ascii=False)
            break
        except RuntimeError:
            time.sleep(0.05)  # অন্য থ্রেড ডাটা বদলাচ্ছিল, আবার চেষ্টা
    if data is None:
        return
    tmp = DB_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(data)
        os.replace(tmp, DB_FILE)
    except Exception:
        pass

# ⚡ ডিস্কে সেভ এখন ব্যাকগ্রাউন্ডে (ডিবাউন্স) — OTP ডেলিভারি ডিস্ক রাইটের জন্য আটকে থাকবে না
_save_event = threading.Event()

def save_local_db():
    _save_event.set()

def _local_db_writer():
    while True:
        _save_event.wait()
        time.sleep(0.4)
        _save_event.clear()
        try:
            _write_local_db_now()
        except Exception as e:
            print(f"⚠️ local db write error: {e}")

threading.Thread(target=_local_db_writer, daemon=True).start()
atexit.register(_write_local_db_now)

# ==========================================
# 📦 STOCK ENGINE
# নিয়ম: নাম্বারে OTP এলেই শুধু ফাইল/স্টক থেকে বাদ। OTP না এলে স্টকেই থাকে ও আবার দেওয়া হয়।
# ==========================================
stock_lock = threading.RLock()     # স্টকে নাম্বার দেওয়া/বাদ দেওয়া/অ্যাড করা — সব এই লকের ভেতরে
otp_lock = threading.Lock()        # processed_otps ডুপ্লিকেট-চেক
_dm_pool = ThreadPoolExecutor(max_workers=32)   # ইউজারের ইনবক্সে OTP — আলাদা পুল, যাতে গ্রুপ-সেন্ডের পেছনে না আটকায়
_bg_pool = ThreadPoolExecutor(max_workers=32)   # গ্রুপ ফরওয়ার্ড, Firestore রাইট ইত্যাদি
PANEL_POLL_INTERVAL = 0.2          # প্রতিটা প্যানেলের পোলিং বিরতি (সেকেন্ড) — কমালে আরও দ্রুত, বেশি কমালে প্যানেল ব্লক করতে পারে

OTP_DONE_FILE = "NL_otp_done.txt"
otp_done_numbers = set()           # যেসব নাম্বারে OTP এসেছে (এগুলো আর অ্যাড করা যাবে না)
otp_done_suffixes = set()          # কান্ট্রি-কোড ছাড়া ভার্সন (প্যানেল কোনো কোনো সময় কোড ছাড়া নাম্বার দেয়)
otp_done_lens = set()
_otp_done_file_lock = threading.Lock()
MIN_SUFFIX_LEN = 9                 # কান্ট্রি-কোড বাদ দিয়ে মেলানোর ন্যূনতম দৈর্ঘ্য (শেষ ৮ ডিজিটে ভুল মিল হয়, তাই ৯+)

def _sc(n):
    return str(n).replace("+", "").replace(" ", "").replace("-", "").strip()

def _life_of(s):
    """Lifetime of one session in seconds (bank sessions carry their own, longer window)."""
    try:
        if s.get("life"):
            return float(s["life"])
    except Exception:
        pass
    return number_active_seconds()

def _register_done_key(k):
    otp_done_numbers.add(k)
    otp_done_lens.add(len(k))
    for L in range(MIN_SUFFIX_LEN, len(k)):
        otp_done_suffixes.add(k[-L:])

def _load_otp_done():
    try:
        if os.path.exists(OTP_DONE_FILE):
            with open(OTP_DONE_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    k = line.strip()
                    if k:
                        _register_done_key(k)
        print(f"✅ OTP-received registry loaded: {len(otp_done_numbers)} numbers")
    except Exception as e:
        print(f"❌ Error loading OTP registry: {e}")

def _append_otp_done(keys):
    try:
        with _otp_done_file_lock:
            with open(OTP_DONE_FILE, "a", encoding="utf-8") as f:
                f.write("\n".join(keys) + "\n")
    except Exception as e:
        print(f"⚠️ OTP registry write error: {e}")

def is_otp_done(num):
    k = _sc(num)
    if k in otp_done_numbers or k in otp_done_suffixes:
        return True
    for L in otp_done_lens:
        if len(k) > L >= MIN_SUFFIX_LEN and k[-L:] in otp_done_numbers:
            return True
    return False

stock_reservations = {}   # নাম্বার দেওয়ার মুহূর্তেই রিজার্ভ — সেশন রেজিস্টার হওয়ার আগের ফাঁকে অন্য ইউজার যেন একই নাম্বার না পায়

def _held_map():
    """কোন নাম্বার এই মুহূর্তে কোন কোন ইউজারের অ্যাকটিভ উইন্ডোতে (বা রিজার্ভে) আছে।"""
    now = time.time()
    secs = number_active_seconds()
    entries = list(user_active_sessions.items())
    for uid, gl in list(grace_sessions.items()):
        for g in list(gl):
            entries.append((uid, g))
    held = {}
    for uid, s in entries:
        if now - s.get("assigned_at", 0) > _life_of(s):
            continue
        for n in s.get("nums", []):
            held.setdefault(_sc(n), set()).add(uid)
    for c in list(stock_reservations.keys()):
        alive = {u: ts for u, ts in stock_reservations[c].items() if now - ts <= secs}
        if alive:
            stock_reservations[c] = alive
            held.setdefault(c, set()).update(alive.keys())
        else:
            stock_reservations.pop(c, None)
    return held

def pick_stock_numbers(chat_id, count, service=None, country=None, prefix=None, exclusive=False):
    """
    স্টক থেকে নাম্বার দেয় — কিন্তু স্টক থেকে বাদ দেয় না (OTP এলে তবেই বাদ যাবে)।
    - ইউজারের নিজের চলমান নাম্বার আবার দেয় না (Change Number এ নতুন নাম্বার পায়)
    - অন্য ইউজারের অ্যাকটিভ উইন্ডোর নাম্বার দেয় না (NUM/SHARE সীমার বেশি হলে) — OTP ভুল ইউজারে যাওয়া ঠেকায়
    - আগে সেই নাম্বার, যা এই ইউজার আগে পায়নি; না থাকলে পুরোনোগুলোও আবার দেয়
    রিটার্ন: [(num, per_otp_reward), ...]
    """
    global total_assigned_stats
    max_share = max(1, int(bot_settings.get("num_share", 1) or 1))
    picked = []
    with stock_lock:
        held = _held_map()
        bank_locked = _bank_held_nums()
        fresh, seen = [], []
        for b_id, b in number_batches.items():
            if service is not None and b.get("service") != service:
                continue
            if country is not None and b.get("country") != country:
                continue
            for n_obj in b["numbers"]:
                c = _sc(n_obj["num"])
                if prefix and not c.startswith(prefix):
                    continue
                holders = held.get(c, ())
                if c in bank_locked or chat_id in holders or len(holders) >= max_share or (exclusive and holders):
                    continue
                if c in otp_done_numbers:
                    continue
                (seen if chat_id in n_obj.get("used_by", []) else fresh).append((b_id, n_obj))
        random.shuffle(fresh)
        random.shuffle(seen)
        for b_id, n_obj in fresh + seen:
            if len(picked) >= count:
                break
            n_obj["shares"] = n_obj.get("shares", 0) + 1
            ub = n_obj.setdefault("used_by", [])
            if chat_id not in ub:
                ub.append(chat_id)
            if len(ub) > 50:
                del ub[:-50]
            stock_reservations.setdefault(_sc(n_obj["num"]), {})[chat_id] = time.time()
            picked.append((n_obj["num"], number_batches[b_id].get("per_otp_reward", float(bot_settings.get("otp_reward", 0.0)))))
            total_assigned_stats += 1
    if picked:
        save_db()
    return picked

def mark_otps_received(nums):
    """
    এই নাম্বারগুলোতে OTP এসেছে: (১) রেজিস্ট্রিতে লিখে রাখে (আর অ্যাড করা যাবে না),
    (২) স্টকে থাকলে সেখান থেকে চিরতরে বাদ দেয়। যেগুলোতে OTP আসেনি সেগুলো স্টকে থাকে।
    ম্যাচ: হুবহু এক, অথবা একটা অন্যটার কান্ট্রি-কোড-ছাড়া রূপ (কমপক্ষে ৯ ডিজিট) — শেষ ৮ ডিজিটের আন্দাজি মিল নয়।
    """
    keys = {_sc(n) for n in nums if _sc(n)}
    if not keys:
        return 0
    bank_note_otps(keys)
    key_suffixes = set()
    for k in keys:
        for L in range(MIN_SUFFIX_LEN, len(k)):
            key_suffixes.add(k[-L:])
    key_lens = {len(k) for k in keys if len(k) >= MIN_SUFFIX_LEN}

    def hit(c):
        if c in keys or c in key_suffixes:
            return True
        for L in key_lens:
            if len(c) > L and c[-L:] in keys:
                return True
        return False

    removed = 0
    new_lines = []
    with stock_lock:
        for k in keys:
            if k not in otp_done_numbers:
                _register_done_key(k)
                new_lines.append(k)
        for b in number_batches.values():
            keep = []
            changed = False
            for n_obj in b["numbers"]:
                c = _sc(n_obj["num"])
                if hit(c):
                    changed = True
                    removed += 1
                    used_numbers_list.append(n_obj["num"])
                    if c not in otp_done_numbers:
                        _register_done_key(c)
                        new_lines.append(c)
                else:
                    keep.append(n_obj)
            if changed:
                b["numbers"] = keep
    if new_lines:
        _append_otp_done(new_lines)
    if removed:
        save_db()
    return removed

def add_stock_batch(filename, service, country, per_reward, raw_numbers):
    """
    ফাইলের নাম্বার স্টকে অ্যাড করে। বাদ পড়ে:
      - যে নাম্বারে আগে OTP এসেছে
      - যেটা এখনই স্টকে আছে
      - ফাইলের ভেতরের ডুপ্লিকেট
    যে নাম্বারে OTP আসেনি এবং স্টকে নেই, সেটা আবার অ্যাড করা যায়।
    রিটার্ন: (batch_id বা None, অ্যাড হওয়া নাম্বার লিস্ট, skips ডিকশনারি)
    """
    global total_uploaded_stats
    skips = {"otp": 0, "stock": 0, "dup": 0}
    clean_nums = []
    batch_id = None
    with stock_lock:
        in_stock = {_sc(n_obj["num"]) for b in number_batches.values() for n_obj in b["numbers"]}
        in_file = set()
        for num in raw_numbers:
            num = num.strip()
            key = _sc(num)
            if not key:
                continue
            if key in in_file:
                skips["dup"] += 1
                continue
            in_file.add(key)
            if is_otp_done(key):
                skips["otp"] += 1
                continue
            if key in in_stock:
                skips["stock"] += 1
                continue
            if not num.startswith("+"):
                num = "+" + num
            clean_nums.append(num)
        if clean_nums:
            batch_id = str(uuid.uuid4())[:8]
            number_batches[batch_id] = {
                "filename": filename,
                "service": service,
                "country": country,
                "per_otp_reward": per_reward,
                "numbers": [{"num": n, "shares": 0, "used_by": []} for n in clean_nums]
            }
            total_uploaded_stats += len(clean_nums)
            for _n in clean_nums:
                range_label_map[_sc(_n)] = country
    if clean_nums:
        save_db()
    return batch_id, clean_nums, skips

def _prefetch_user(uid):
    try:
        get_user(uid)
    except Exception:
        pass

_load_otp_done()

def _sync_fs():
    if not db: return
    fs_data = {k: bot_settings[k] for k in FS_KEYS if k in bot_settings}
    try:
        db.collection('settings').document('bot_config').set(fs_data)
    except: pass

def save_db():
    save_local_db()
    threading.Thread(target=_sync_fs, daemon=True).start()

load_db()
if _UI_MIGRATED:
    save_db()

recent_traffic.clear()
save_local_db()

user_states = {}
temp_data = {}
user_cooldowns = {}
pending_withdrawals = {}

# ==========================================
# Telegram API & Helpers
# ==========================================
tg_session = requests.Session()
tg_session.mount("https://", HTTPAdapter(pool_connections=16, pool_maxsize=128, max_retries=0))

def api_call(method, payload=None):
    url = f"{BASE_URL}/{method}"
    if payload and payload.get("reply_markup"):
        payload["reply_markup"] = style_markup(payload["reply_markup"])
    try:
        res = tg_session.post(url, json=payload, timeout=20).json()
        if (not res.get("ok")) and payload and payload.get("reply_markup"):
            low = str(res.get("description", "")).lower()
            if any(k in low for k in ("button", "style", "reply markup", "reply_markup", "keyboard")):
                p2 = dict(payload)
                p2["reply_markup"] = strip_button_style(payload["reply_markup"])
                res2 = tg_session.post(url, json=p2, timeout=20).json()
                if res2.get("ok"):
                    print("⚠️ Telegram rejected button colours; delivered without style")
                    return res2
        return res
    except Exception as e:
        print(f"⚠️ API call {method} failed: {e}")
        return {}

def _strip_button_icons(markup):
    """reply_markup থেকে icon_custom_emoji_id সরিয়ে দেয় (টেলিগ্রাম রিজেক্ট করলে fallback)।"""
    try:
        m = json.loads(json.dumps(markup))
        for key in ("inline_keyboard", "keyboard"):
            for row in m.get(key, []):
                for btn in row:
                    if isinstance(btn, dict):
                        btn.pop("icon_custom_emoji_id", None)
        return m
    except Exception:
        return markup

def send_message(chat_id, text, reply_markup=None, parse_mode="HTML", max_retries=3):
    if parse_mode == "HTML": text = ui_text(text)
    payload = {"chat_id": chat_id, "text": text, "parse_mode": parse_mode, "disable_web_page_preview": True}
    if not parse_mode: payload.pop("parse_mode", None)
    if reply_markup: payload["reply_markup"] = reply_markup

    res = {}
    for attempt in range(max_retries):
        res = api_call("sendMessage", payload)
        if res.get("ok"):
            return res

        err_desc = str(res.get("description", "Unknown error"))
        err_code = res.get("error_code", 0)
        low = err_desc.lower()

        # Rate limit
        if err_code == 429 or "too many requests" in low or "retry after" in low:
            match = re.search(r'retry after (\d+)', err_desc)
            wait_time = int(match.group(1)) + 1 if match else 5
            if wait_time <= 30 and attempt < max_retries - 1:
                print(f"⏳ Rate limited on {chat_id}, waiting {wait_time}s...")
                time.sleep(wait_time)
                continue
            print(f"❌ Rate limit exceeded for {chat_id}: {err_desc}")
            return res

        # বট ব্লক/চ্যাট নেই – রিট্রাই করে লাভ নেই
        if "bot was blocked" in low or "chat not found" in low or "user is deactivated" in low:
            print(f"⚠️ Cannot send to {chat_id}: {err_desc}")
            return res

        print(f"❌ sendMessage FAILED to {chat_id}: {err_desc}")

        # বাটনের কাস্টম ইমোজি আইকন রিজেক্ট হলে আইকন ছাড়া আবার পাঠাও
        if reply_markup and ("button" in low or "emoji" in low or "reply markup" in low or "reply_markup" in low or "icon" in low):
            payload["reply_markup"] = _strip_button_icons(reply_markup)
            fb = api_call("sendMessage", payload)
            if fb.get("ok"):
                print(f"   ✅ Sent without button icons to {chat_id}")
                return fb
            err_desc = str(fb.get("description", err_desc)); low = err_desc.lower()
            print(f"   ❌ Retry without icons failed: {err_desc}")

        # HTML/কাস্টম ইমোজি পার্স এরর হলে প্লেইন টেক্সটে পাঠাও
        if "parse entities" in low or "entities" in low or "emoji" in low or "tag" in low:
            plain_text = html.unescape(re.sub(r'<[^>]+>', '', text))
            payload_fb = {"chat_id": chat_id, "text": plain_text, "disable_web_page_preview": True}
            if reply_markup: payload_fb["reply_markup"] = _strip_button_icons(reply_markup)
            fb = api_call("sendMessage", payload_fb)
            if fb.get("ok"):
                print(f"   ✅ Fallback (plain text) sent to {chat_id}")
            else:
                print(f"   ❌ Plain fallback failed: {fb.get('description')}")
            return fb
        return res
    return res

def send_photo(chat_id, photo_url_or_file_id, caption="", reply_markup=None, parse_mode="HTML"):
    if parse_mode == "HTML": caption = ui_text(caption)
    payload = {"chat_id": chat_id, "photo": photo_url_or_file_id, "caption": caption, "parse_mode": parse_mode}
    if reply_markup: payload["reply_markup"] = reply_markup
    return api_call("sendPhoto", payload)

def edit_message(chat_id, message_id, text, reply_markup=None, parse_mode="HTML"):
    if parse_mode == "HTML": text = ui_text(text)
    payload = {"chat_id": chat_id, "message_id": message_id, "text": text, "parse_mode": parse_mode, "disable_web_page_preview": True}
    if reply_markup: payload["reply_markup"] = reply_markup
    return api_call("editMessageText", payload)

def delete_message(chat_id, message_id):
    return api_call("deleteMessage", {"chat_id": chat_id, "message_id": message_id})

def answer_callback(callback_id, text="", show_alert=False):
    api_call("answerCallbackQuery", {"callback_query_id": callback_id, "text": text, "show_alert": show_alert})

def send_document(chat_id, filename, text_content):
    url = f"{BASE_URL}/sendDocument"
    files = {'document': (filename, text_content)}
    data = {'chat_id': chat_id}
    try: requests.post(url, data=data, files=files)
    except: pass

all_known_users = set()

def sync_users_list():
    global all_known_users
    try:
        if os.path.exists("nluser_listjson"):
            with open("nluser_listjson", "r") as f:
                all_known_users = set(json.load(f))
        if not all_known_users and db:
            for doc in db.collection('users').select([]).stream():
                all_known_users.add(doc.id)
            with open("nluser_listjson", "w") as f:
                json.dump(list(all_known_users), f)
    except: pass

threading.Thread(target=sync_users_list, daemon=True).start()

def _save_users_list():
    try:
        with open("nluser_listjson", "w") as f:
            json.dump(list(all_known_users), f)
    except: pass

def register_user_local(uid):
    uid_str = str(uid)
    if uid_str not in all_known_users:
        all_known_users.add(uid_str)
        threading.Thread(target=_save_users_list, daemon=True).start()

def broadcast_copymessage(from_chat_id, msg_id):
    success = 0
    failed = 0
    users = list(all_known_users)
    b_session = requests.Session()
    url = f"{BASE_URL}/copyMessage"
    for user_id in users:
        payload = {"chat_id": user_id, "from_chat_id": from_chat_id, "message_id": msg_id}
        try:
            res = b_session.post(url, json=payload, timeout=5).json()
            if res.get("ok"): success += 1
            else: failed += 1
        except:
            failed += 1
        time.sleep(0.05)
    send_message(from_chat_id, render_body_text(f"📢 <b>Broadcast Completed!</b>\n✅ Success: {success}\n❌ Failed: {failed}\n👥 Total Sent: {len(users)}"))

def render_body_text(text):
    if not text: return str(text)
    parts = re.split(r'(<tg-emoji.*?</tg-emoji>)', str(text))
    for i in range(len(parts)):
        if not parts[i].startswith('<tg-emoji'):
            for normal_emj, prem_id in GLOBAL_BODY_EMOJIS.items():
                if normal_emj in parts[i]:
                    parts[i] = parts[i].replace(normal_emj, f'<tg-emoji emoji-id="{prem_id}">{normal_emj}</tg-emoji>')
    return "".join(parts)

def extract_premium_html(msg):
    text = msg.get("text", msg.get("caption", ""))
    entities = msg.get("entities", msg.get("caption_entities", []))
    if not entities: return text
    try:
        b_text = text.encode('utf-16-le')
        c_entities = [e for e in entities if e.get("type") == "custom_emoji"]
        c_entities.sort(key=lambda x: x["offset"], reverse=True)
        for ent in c_entities:
            offset = ent["offset"] * 2
            length = ent["length"] * 2
            eid = ent["custom_emoji_id"]
            emoji_char = b_text[offset:offset+length].decode('utf-16-le')
            html_tag = f'<tg-emoji emoji-id="{eid}">{emoji_char}</tg-emoji>'
            replacement = html_tag.encode('utf-16-le')
            b_text = b_text[:offset] + replacement + b_text[offset+length:]
        return b_text.decode('utf-16-le')
    except Exception as e:
        return text 

# ==========================================
# 🌍 BUILT-IN DIAL-CODE TABLE (fallback when the admin has not added a premium flag for a country)
# ==========================================
_DIAL_RAW = ("1:US:United States,7:RU:Russia,20:EG:Egypt,27:ZA:South Africa,30:GR:Greece,31:NL:Netherlands,32:BE:Belgium,33:FR:France,"
 "34:ES:Spain,36:HU:Hungary,39:IT:Italy,40:RO:Romania,41:CH:Switzerland,43:AT:Austria,44:GB:United Kingdom,45:DK:Denmark,46:SE:Sweden,"
 "47:NO:Norway,48:PL:Poland,49:DE:Germany,51:PE:Peru,52:MX:Mexico,53:CU:Cuba,54:AR:Argentina,55:BR:Brazil,56:CL:Chile,57:CO:Colombia,"
 "58:VE:Venezuela,60:MY:Malaysia,61:AU:Australia,62:ID:Indonesia,63:PH:Philippines,64:NZ:New Zealand,65:SG:Singapore,66:TH:Thailand,"
 "81:JP:Japan,82:KR:South Korea,84:VN:Vietnam,86:CN:China,90:TR:Turkey,91:IN:India,92:PK:Pakistan,93:AF:Afghanistan,94:LK:Sri Lanka,"
 "95:MM:Myanmar,98:IR:Iran,211:SS:South Sudan,212:MA:Morocco,213:DZ:Algeria,216:TN:Tunisia,218:LY:Libya,220:GM:Gambia,221:SN:Senegal,"
 "223:ML:Mali,224:GN:Guinea,225:CI:Ivory Coast,226:BF:Burkina Faso,227:NE:Niger,228:TG:Togo,229:BJ:Benin,230:MU:Mauritius,231:LR:Liberia,"
 "232:SL:Sierra Leone,233:GH:Ghana,234:NG:Nigeria,235:TD:Chad,236:CF:Central African Republic,237:CM:Cameroon,238:CV:Cape Verde,"
 "240:GQ:Equatorial Guinea,241:GA:Gabon,242:CG:Congo,243:CD:DR Congo,244:AO:Angola,245:GW:Guinea-Bissau,248:SC:Seychelles,249:SD:Sudan,"
 "250:RW:Rwanda,251:ET:Ethiopia,252:SO:Somalia,253:DJ:Djibouti,254:KE:Kenya,255:TZ:Tanzania,256:UG:Uganda,257:BI:Burundi,258:MZ:Mozambique,"
 "260:ZM:Zambia,261:MG:Madagascar,263:ZW:Zimbabwe,264:NA:Namibia,265:MW:Malawi,266:LS:Lesotho,267:BW:Botswana,268:SZ:Eswatini,"
 "351:PT:Portugal,352:LU:Luxembourg,353:IE:Ireland,354:IS:Iceland,355:AL:Albania,356:MT:Malta,357:CY:Cyprus,358:FI:Finland,359:BG:Bulgaria,"
 "370:LT:Lithuania,371:LV:Latvia,372:EE:Estonia,373:MD:Moldova,374:AM:Armenia,375:BY:Belarus,376:AD:Andorra,380:UA:Ukraine,381:RS:Serbia,"
 "382:ME:Montenegro,385:HR:Croatia,386:SI:Slovenia,387:BA:Bosnia,389:MK:North Macedonia,420:CZ:Czechia,421:SK:Slovakia,502:GT:Guatemala,"
 "503:SV:El Salvador,504:HN:Honduras,505:NI:Nicaragua,506:CR:Costa Rica,507:PA:Panama,509:HT:Haiti,591:BO:Bolivia,592:GY:Guyana,"
 "593:EC:Ecuador,595:PY:Paraguay,597:SR:Suriname,598:UY:Uruguay,852:HK:Hong Kong,853:MO:Macau,855:KH:Cambodia,856:LA:Laos,880:BD:Bangladesh,"
 "886:TW:Taiwan,960:MV:Maldives,961:LB:Lebanon,962:JO:Jordan,963:SY:Syria,964:IQ:Iraq,965:KW:Kuwait,966:SA:Saudi Arabia,967:YE:Yemen,"
 "968:OM:Oman,971:AE:UAE,972:IL:Israel,973:BH:Bahrain,974:QA:Qatar,975:BT:Bhutan,976:MN:Mongolia,977:NP:Nepal,992:TJ:Tajikistan,"
 "993:TM:Turkmenistan,994:AZ:Azerbaijan,995:GE:Georgia,996:KG:Kyrgyzstan,998:UZ:Uzbekistan")
_DIAL = {}
_ISO_NAME = {}
for _it in _DIAL_RAW.split(","):
    _c, _i, _n = _it.split(":")
    _DIAL[_c] = (_i, _n)
    _ISO_NAME[_i] = _n
_DIAL_LENS = sorted({len(k) for k in _DIAL}, reverse=True)

def _flag_char(iso):
    iso = str(iso).upper()
    if len(iso) != 2 or not iso.isalpha():
        return "🌍"
    return "".join(chr(0x1F1E6 + ord(c) - 65) for c in iso)

def builtin_country(num):
    """(iso, name) from the dial code, or None."""
    d = re.sub(r"\D", "", str(num))
    if d[:1] == "7" and d[1:2] in ("6", "7"):
        return ("KZ", "Kazakhstan")
    for L in _DIAL_LENS:
        hit = _DIAL.get(d[:L])
        if hit:
            return hit
    return None

def get_flag_info_from_num(num):
    clean = num.replace("+", "").replace(" ", "")
    sorted_codes = sorted(bot_settings.get("premium_flags", {}).keys(), key=len, reverse=True)
    for code in sorted_codes:
        if clean.startswith(code):
            data = bot_settings["premium_flags"][code]
            return data["char"], data.get("iso", "XX"), data.get("id")
    _bi = builtin_country(clean)
    if _bi:
        return _flag_char(_bi[0]), _bi[0], None
    return "🌍", "XX", None

def get_flag_and_code(num):
    char, iso, _ = get_flag_info_from_num(num)
    return char, iso

def get_flag_info_html(num_or_iso, return_full_name=False):
    if len(num_or_iso) == 2:
        for code, data in bot_settings.get("premium_flags", {}).items():
            if data.get("iso") == num_or_iso:
                eid = data.get("id")
                char = data.get("char")
                name = data.get("name", num_or_iso)
                if return_full_name: return name
                if eid: return f'<tg-emoji emoji-id="{eid}">{char}</tg-emoji>'
                return char
        if return_full_name: return _ISO_NAME.get(num_or_iso.upper(), num_or_iso)
        return _flag_char(num_or_iso)
    char, _, eid = get_flag_info_from_num(num_or_iso)
    if return_full_name:
        for code, data in bot_settings.get("premium_flags", {}).items():
            clean = num_or_iso.replace("+", "").replace(" ", "")
            if clean.startswith(code): return data.get("name", num_or_iso)
        _bi = builtin_country(clean)
        return _bi[1] if _bi else num_or_iso
    if eid:
        return f'<tg-emoji emoji-id="{eid}">{char}</tg-emoji>'
    return char

def mask_number(num):
    clean = num.replace("+", "").replace(" ", "")
    if len(clean) > 6: return f"{clean[:3]}***{clean[-3:]}"
    elif len(clean) > 2: return f"{clean[:1]}***{clean[-1:]}"
    return clean

LANG_MAP = {
    "#EN": "English", "#BN": "Bengali", "#AR": "Arabic", "#HI": "Hindi", 
    "#PA": "Punjabi", "#GU": "Gujarati", "#OR": "Odia", "#TA": "Tamil", 
    "#TE": "Telugu", "#KN": "Kannada", "#ML": "Malayalam", "#SI": "Sinhala", 
    "#TH": "Thai", "#LO": "Lao", "#BO": "Tibetan", "#MY": "Burmese", 
    "#AM": "Amharic", "#KM": "Khmer", "#KA": "Georgian", "#HY": "Armenian", 
    "#HE": "Hebrew", "#EL": "Greek", "#RU": "Russian", "#ZH": "Chinese", 
    "#JA": "Japanese", "#KO": "Korean", "#ID": "Indonesian", "#MS": "Malay", 
    "#VN": "Vietnamese", "#TL": "Filipino", "#ES": "Spanish", "#PT": "Portuguese", 
    "#FR": "French", "#DE": "German", "#IT": "Italian", "#PL": "Polish", 
    "#TR": "Turkish", "#NL": "Dutch", "#SV": "Swedish", "#DA": "Danish", 
    "#NO": "Norwegian", "#FI": "Finnish", "#CS": "Czech", "#SK": "Slovak", 
    "#HU": "Hungarian", "#RO": "Romanian", "#HR": "Croatian", "#BG": "Bulgarian", 
    "#UK": "Ukrainian", "#SW": "Swahili", "#AF": "Afrikaans"
}

# ==========================================
# 🔎 SERVICE DETECTION ENGINE v7
# - word-boundary matching (no more "ig" inside "código"/"còdighe", no "ms" inside "sms")
# - brand names beat short tokens; message BODY beats forwarded label lines
# - multi-language brand names (Chinese / Japanese / Korean / Russian / Arabic / Bengali / Hindi ...)
# ==========================================

# kw formats:  "word"      -> latin word, matched with word-boundaries (long brand names: plain substring)
#              "非ASCII"    -> plain substring (CJK / Arabic / Cyrillic ... have no word boundaries)
#              "re:..."    -> raw regex
SERVICE_SMS_KEYWORDS = {
    "whatsapp": ["whatsapp", "whatsapp business", "whatsap", "whatsa", "wa code",
                 "واتساب", "واتساپ", "واٹس ایپ", "व्हाट्सएप", "वाट्सएप", "वॉट्सऐप", "व्हाट्सप्प", "হোয়াটসঅ্যাপ", "হোটসঅ্যাপ",
                 "ватсап", "уотсап", "вотсап", "వాట్సాప్", "വാട്‌സആപ്പ്", "வாட்ஸ்அப்", "ವಾಟ್ಸಾಪ್", "વોટ્સએપ", "ਵਟਸਐਪ",
                 "ହ୍ଵାଟସ୍ ଆପ୍", "වට්ස්ඇප්", "วอตส์แอปป์", "วอทส์แอพ", "ဝက်စ်အက်ပ်", "វ៉តសាប់", "ວອດແອັບ", "ワッツアップ",
                 "왓츠앱", "וואטסאפ", "γουάτσαπ", "ዋትስአፕ", "ვოთსაფი", "վոթսափ", "微信商务"],
    "facebook": ["facebook", "fbook", "fb", "meta", "meta platforms", "fb code",
                 "فيسبوك", "فيس بوك", "فيسبك", "脸书", "臉書", "フェイスブック", "페이스북", "фейсбук", "फेसबुक", "ফেসবুক",
                 "เฟซบุ๊ก", "เฟสบุ๊ค", "ফেইসবুক", "re:(?<![a-z0-9])fb[-\\s]?\\d{4,8}"],
    "instagram": ["instagram", "insta", "ig", "ig code", "انستغرام", "انستقرام", "照片墙", "インスタグラム", "인스타그램",
                  "инстаграм", "इंस्टाग्राम", "ইনস্টাগ্রাম", "อินสตาแกรม", "re:(?<![a-z0-9])ins(?![a-z0-9])\\s*(?:验证码|code)"],
    "telegram": ["telegram", "tg", "t.me", "tg code", "تيليجرام", "تليجرام", "تلغرام", "телеграм", "电报", "電報",
                 "テレグラム", "텔레그램", "टेलीग्राम", "টেলিগ্রাম"],
    "tiktok": ["tiktok", "tik tok", "tikvideo", "tik code", "تيك توك", "抖音", "douyin", "тикток", "ティックトック", "틱톡", "टिकटॉक"],
    "snapchat": ["snapchat", "snap", "snap code", "سناب شات", "スナップチャット", "스냅챗", "снапчат"],
    "twitter": ["twitter", "x.com", "x code", "تويتر", "推特", "ツイッター", "트위터", "твиттер",
                "re:(?<![a-z0-9])x(?![a-z0-9])\\s*(?:confirmation|verification|code)"],
    "discord": ["discord", "discord code", "ديسكورد", "дискорд"],
    "viber": ["viber", "viber code", "فايبر", "вайбер", "ヴァイバー", "바이버"],
    "line": ["line code", "line verification", "line corp", "re:\\[line\\]", "re:(?<![a-z0-9])line(?![a-z0-9])\\s*(?:app|account|login)", "لاين", "ライン", "라인 인증"],
    "wechat": ["wechat", "we chat", "weixin", "wechat code", "微信", "وي تشات", "위챗", "ウィーチャット"],
    "signal": ["signal code", "signal verification", "re:(?<![a-z0-9])signal(?![a-z0-9])\\s*(?:code|verification|pin)", "سيجنال"],
    "linkedin": ["linkedin", "linked in", "لينكد إن", "领英", "領英"],
    "imo": ["imo code", "imo verification", "re:(?<![a-z0-9])imo(?![a-z0-9])", "ايمو"],
    "kakaotalk": ["kakao", "kakaotalk", "كاكاو", "카카오", "카카오톡", "カカオ"],
    "qq": ["tencent qq", "re:(?<![a-z0-9])qq(?![a-z0-9])", "腾讯", "騰訊", "qq邮箱", "手机qq"],
    "vk": ["vkontakte", "re:(?<![a-z0-9])vk(?![a-z0-9])", "вконтакте"],
    "google": ["google", "gmail", "youtube", "google voice", "re:(?<![a-z0-9])g-\\d{4,8}", "جوجل", "غوغل", "谷歌", "グーグル", "구글", "гугл"],
    "microsoft": ["microsoft", "outlook", "live.com", "hotmail", "msft", "re:(?<![a-z0-9])ms(?![a-z0-9])\\s*(?:account|security)", "微软", "微軟", "マイクロソフト", "마이크로소프트"],
    "apple": ["apple id", "icloud", "itunes", "apple", "苹果", "蘋果", "アップル", "애플"],
    "yahoo": ["yahoo", "ymail", "雅虎", "ヤフー"],
    "protonmail": ["protonmail", "proton mail", "re:(?<![a-z0-9])proton(?![a-z0-9])"],
    "binance": ["binance", "bnb", "币安", "幣安", "바이낸스", "бинанс"],
    "coinbase": ["coinbase"],
    "okx": ["okx", "okex", "欧易"],
    "kucoin": ["kucoin", "库币"],
    "bybit": ["bybit"],
    "huobi": ["huobi", "htx", "火币"],
    "mexc": ["mexc"],
    "trustwallet": ["trust wallet", "trustwallet"],
    "bkash": ["bkash", "b-kash", "বিকাশ"],
    "nagad": ["nagad", "নগদ"],
    "rocket": ["dutch bangla", "re:(?<![a-z0-9])rocket(?![a-z0-9])\\s*(?:code|pin|otp|account)"],
    "upay": ["upay"],
    "paypal": ["paypal", "pay pal", "贝宝"],
    "paytm": ["paytm"],
    "cashapp": ["cash app", "cashapp"],
    "wise": ["transferwise", "re:(?<![a-z0-9])wise(?![a-z0-9])\\s*(?:code|verification|transfer|account)"],
    "alipay": ["alipay", "支付宝", "支付寶", "アリペイ"],
    "taobao": ["taobao", "淘宝", "淘寶", "天猫", "tmall"],
    "baidu": ["baidu", "百度"],
    "weibo": ["weibo", "微博", "新浪"],
    "jd": ["京东", "京東", "re:(?<![a-z0-9])jd\\.com"],
    "pinduoduo": ["pinduoduo", "拼多多"],
    "alibaba": ["alibaba", "阿里巴巴", "1688", "阿里云"],
    "aliexpress": ["aliexpress", "ali express", "速卖通"],
    "amazon": ["amazon", "amzn", "亚马逊", "アマゾン"],
    "ebay": ["ebay"],
    "daraz": ["daraz"],
    "shopee": ["shopee", "虾皮"],
    "lazada": ["lazada", "来赞达"],
    "foodpanda": ["foodpanda", "food panda"],
    "grab": ["re:(?<![a-z0-9])grab(?![a-z0-9])\\s*(?:code|otp|verification|pin|app)", "grabtaxi"],
    "gojek": ["gojek"],
    "zalo": ["zalo"],
    "uber": ["uber eats", "re:(?<![a-z0-9])uber(?![a-z0-9])"],
    "pathao": ["pathao"],
    "netflix": ["netflix"],
    "spotify": ["spotify"],
    "steam": ["steam guard", "re:(?<![a-z0-9])steam(?![a-z0-9])\\s*(?:code|guard|login|account)"],
    "epicgames": ["epic games", "epicgames"],
    "roblox": ["roblox"],
    "riotgames": ["riot games", "valorant", "league of legends", "re:(?<![a-z0-9])riot(?![a-z0-9])"],
    "garena": ["garena", "free fire", "freefire"],
    "playstation": ["playstation", "re:(?<![a-z0-9])psn(?![a-z0-9])"],
    "1xbet": ["1xbet", "1x bet"],
    "melbet": ["melbet"],
    "linebet": ["linebet"],
    "bet365": ["bet365"],
    "megapari": ["megapari"],
    "tinder": ["tinder"],
    "bumble": ["bumble"],
    "badoo": ["badoo"],
    "truecaller": ["truecaller"],
    "bigo": ["bigo live", "bigolive", "re:(?<![a-z0-9])bigo(?![a-z0-9])"],
    "likee": ["likee"],
    "kwai": ["kwai", "快手"],
    "olx": ["re:(?<![a-z0-9])olx(?![a-z0-9])"],
    "careem": ["careem"],
}

_ASCII_WORD = re.compile(r'^[a-z0-9 .\-]+$')


def _compile_services():
    table = []   # (service, regex, strength)
    for service, kws in SERVICE_SMS_KEYWORDS.items():
        for kw in kws:
            kw_l = kw.lower()
            if kw_l.startswith("re:"):
                pat, strength = kw_l[3:], 1
            elif _ASCII_WORD.match(kw_l):
                body = re.escape(kw_l).replace(r"\ ", r"[\s_\-]?")
                letters = re.sub(r'[^a-z]', '', kw_l)
                if len(letters) >= 6 and " " not in kw_l and "." not in kw_l:
                    pat, strength = body, 3                          # long brand: substring is safe (facebook, instagram...)
                else:
                    pat = rf'(?<![a-z0-9]){body}(?![a-z0-9])'        # short token: whole word only
                    strength = 2 if len(letters) >= 4 else 1
            else:
                pat, strength = re.escape(kw_l), 3                    # CJK / Arabic / Cyrillic / Indic brand names
            try:
                table.append((service, re.compile(pat, re.I), strength))
            except re.error:
                pass
    return table


_SERVICE_TABLE = _compile_services()

# lines that are bot/forward decoration, not the SMS itself  (e.g. "🇮🇹 Italy · 📸 Instagram")
_LABEL_LINE = re.compile(
    r'^\s*(?:[^\w\s]{0,4}\s*)?(?:NEW\s+OTP\s+RECEIVED|OTP|NUMBER|COUNTRY|SERVICE|PHONE|YOUR\s+TOTAL|TOTAL\s+OTPS?|TIME|APP|SENDER|FROM)\b\s*[:›»>\-–]?.*$',
    re.I)
_FLAG_LINE = re.compile(r'^[^\n]{0,60}\s[·•|]\s[^\n]{0,40}$')
_PHONE_LINE = re.compile(r'^\s*[^\w\s]{0,3}\s*`?\+?\d[\d\s\-]{7,17}`?\s*$')
_YOUR_TOTAL = re.compile(r'^\s*[^\w\s]{0,3}\s*your total otps?.*$', re.I)


def _sms_body_only(text):
    keep = []
    for ln in str(text).split("\n"):
        s = ln.strip()
        if not s:
            continue
        if _LABEL_LINE.match(s) or _YOUR_TOTAL.match(s) or _PHONE_LINE.match(s) or _FLAG_LINE.match(s):
            continue
        keep.append(s)
    return "\n".join(keep)


def _best_service(text):
    low = text.lower()
    best = None   # (strength, -pos, service)
    for service, rx, strength in _SERVICE_TABLE:
        m = rx.search(low)
        if not m:
            continue
        cand = (strength, -m.start(), service)
        if best is None or cand > best:
            best = cand
    return best[2] if best else None


@functools.lru_cache(maxsize=8192)
def _detect_cached(text):
    if not text:
        return None
    body = _sms_body_only(text)
    found = _best_service(body) if body else None
    if found:
        return found
    return _best_service(text)          # last resort: label-only forwards (e.g. "SERVICE: Instagram")


def detect_service(text):
    """Returns the service key in UPPER case (e.g. 'FACEBOOK') or None."""
    try:
        r = _detect_cached(str(text or ""))
    except Exception:
        r = None
    return r.upper() if r else None


# ==========================================
# 🔐 OTP EXTRACTION v7
# ==========================================
_OTP_ZW = re.compile(r'[\u200B-\u200F\u202A-\u202E\u2060\uFEFF]')
_OTP_KW = (r'(?:code|c[oóò]d(?:igo|ice|e|ighe)?|k[oó]d|kode|otp|pin|passcode|password|verification|verify|auth\w*|confirm\w*|'
           r'security|token|验证码|驗證碼|验证|驗證|确认码|確認碼|校验码|动态码|動態碼|密码|認証|認証コード|確認コード|코드|인증|인증번호|'
           r'код|кода|رمز|كود|কোড|কোডটি|कोड|κωδικ\w*|mã|m[aã]\s*x[aá]c)')
_DIG = r'(?<![\d])(?<!\d[-\s])(\d{4,8})(?![\d])(?![-\s]\d)'

_RE_PREFIXED = re.compile(r'(?<![A-Za-z0-9])(?:FB|IG|G|WA|TG|TT|SC|MS|AP)[-\s](\d{4,8})(?!\d)', re.I)
_RE_FB_BRACKET = re.compile(r'<#>\s*(\d{4,8})(?!\d)')
_RE_MULTI = re.compile(r'(?<!\d)(\d{3}[-\s]+\d{3}|\d{2}[-\s]+\d{2}[-\s]+\d{2})(?![-\s]*\d)')
_RE_KW_DIGITS = re.compile(_OTP_KW + r'[^\d\n]{0,32}?' + _DIG, re.I)
_RE_DIGITS_KW = re.compile(_DIG + r'[^\d\n]{0,24}?(?:is your|is the|is ur|es tu|es su|est votre|est ton|ist dein|é o seu|è il tuo|是您的|是你的|是|は|이|—|-|:)', re.I)
_RE_ANY = re.compile(_DIG)


def extract_otp_code(text):
    t = _OTP_ZW.sub('', str(text or ''))
    if not t.strip():
        return None
    m = _RE_PREFIXED.search(t)
    if m:
        return m.group(1)
    m = _RE_FB_BRACKET.search(t)
    if m:
        return m.group(1)
    m = _RE_MULTI.search(t)
    if m:
        return re.sub(r'\s+', '', m.group(1))
    m = _RE_KW_DIGITS.search(t)
    if m:
        return m.group(1)
    m = _RE_DIGITS_KW.search(t)
    if m:
        return m.group(1)
    cands = _RE_ANY.findall(t)
    if not cands:
        return None
    non_year = [c for c in cands if not (len(c) == 4 and c[:2] in ("19", "20"))]
    return (non_year or cands)[0]

def get_service_info_html(service_text, msg_text=""):
    s = str(service_text).upper().strip()
    if s in ["", "***", "UNKNOWN", "NONE", "NULL", "HIDDEN",
             "FIRSTROOT SERVICE", "VOLTX SERVICE", "STEX SERVICE",
             "ZENEX SERVICE", "STEXSMS SERVICE", "PANEL"]:
        # no usable name from the panel -> try the SMS body before giving up
        s2 = detect_service(msg_text) if msg_text else None
        if not s2:
            return "***", "📱"
        s = s2

    apps = bot_settings.get("premium_apps", {})
    # the SMS body is the source of truth; the panel-supplied name is only a fallback
    detected_service = (detect_service(msg_text) if msg_text else None) or s

    clean_s = re.sub(r'[^\w\s]', '', detected_service).strip()
    for app_name, data in apps.items():
        an = str(app_name).upper()
        if an == detected_service or an == clean_s:
            full_name = data.get("name", app_name.title())
            char = data.get("char", "📱")
            eid = data.get("id")
            if eid:
                return full_name, f'<tg-emoji emoji-id="{eid}">{char}</tg-emoji>'
            return full_name, char
    # looser match (e.g. "FACEBOOK LITE" -> FACEBOOK) — whole-word only, never substrings
    for app_name, data in apps.items():
        an = str(app_name).upper()
        if re.search(rf'(?<![A-Z0-9]){re.escape(an)}(?![A-Z0-9])', detected_service):
            full_name = data.get("name", app_name.title())
            char = data.get("char", "📱")
            eid = data.get("id")
            if eid:
                return full_name, f'<tg-emoji emoji-id="{eid}">{char}</tg-emoji>'
            return full_name, char

    if len(detected_service) > 20:
        return "***", "📱"
    if detected_service == s and not detect_service(s):
        return "***", "📱"          # a sender name we do not recognise

    return detected_service.title(), "📱"

def detect_language(text):
    if not text: return "#EN"
    text_str = str(text)
    if any('\u0600' <= c <= '\u06ff' for c in text_str): return "#AR"
    if any('\u0980' <= c <= '\u09ff' for c in text_str): return "#BN"
    if any('\u0900' <= c <= '\u097f' for c in text_str): return "#HI"
    if any('\u0a00' <= c <= '\u0a7f' for c in text_str): return "#PA"
    if any('\u0a80' <= c <= '\u0aff' for c in text_str): return "#GU"
    if any('\u0b00' <= c <= '\u0b7f' for c in text_str): return "#OR"
    if any('\u0b80' <= c <= '\u0bff' for c in text_str): return "#TA"
    if any('\u0c00' <= c <= '\u0c7f' for c in text_str): return "#TE"
    if any('\u0c80' <= c <= '\u0cff' for c in text_str): return "#KN"
    if any('\u0d00' <= c <= '\u0d7f' for c in text_str): return "#ML"
    if any('\u0d80' <= c <= '\u0dff' for c in text_str): return "#SI"
    if any('\u0e00' <= c <= '\u0e7f' for c in text_str): return "#TH"
    if any('\u0e80' <= c <= '\u0eff' for c in text_str): return "#LO"
    if any('\u0f00' <= c <= '\u0fff' for c in text_str): return "#BO"
    if any('\u1000' <= c <= '\u109f' for c in text_str): return "#MY"
    if any('\u1200' <= c <= '\u137f' for c in text_str): return "#AM"
    if any('\u1780' <= c <= '\u17ff' for c in text_str): return "#KM"
    if any('\u10a0' <= c <= '\u10ff' for c in text_str): return "#KA"
    if any('\u0530' <= c <= '\u058f' for c in text_str): return "#HY"
    if any('\u0590' <= c <= '\u05ff' for c in text_str): return "#HE"
    if any('\u0370' <= c <= '\u03ff' for c in text_str): return "#EL"
    if any('\u0400' <= c <= '\u04ff' for c in text_str): return "#RU"
    if any('\u4e00' <= c <= '\u9fff' for c in text_str): return "#ZH"
    if any('\u3040' <= c <= '\u309f' or '\u30a0' <= c <= '\u30ff' for c in text_str): return "#JA"
    if any('\uac00' <= c <= '\ud7af' for c in text_str): return "#KO"
    text_lower = text_str.lower()
    if any(w in text_lower for w in ["kode verifikasi", "jangan bagikan", "rahasia"]): return "#ID"
    if any(w in text_lower for w in ["kod pengesahan", "jangan kongsi"]): return "#MS"
    if any(w in text_lower for w in ["mã của bạn", "không chia sẻ", "mã xác minh"]): return "#VN"
    if any(w in text_lower for w in ["ang iyong code", "huwag ibahagi"]): return "#TL"
    if any(w in text_lower for w in ["código", "tu código", "verificación", "no compartas"]): return "#ES"
    if any(w in text_lower for w in ["seu código", "código de verificação", "não compartilhe"]): return "#PT"
    if any(w in text_lower for w in ["code secret", "ne partagez pas", "votre code"]): return "#FR"
    if any(w in text_lower for w in ["dein code", "bestätigungscode", "nicht teilen"]): return "#DE"
    if any(w in text_lower for w in ["il tuo codice", "codice di verifica", "non condividere"]): return "#IT"
    if any(w in text_lower for w in ["twój kod", "nie udostępniaj", "kod weryfikacyjny"]): return "#PL"
    if any(w in text_lower for w in ["doğrulama kodu", "paylaşmayın", "onay kodu"]): return "#TR"
    if any(w in text_lower for w in ["jouw code", "verificatiecode", "niet delen"]): return "#NL"
    if any(w in text_lower for w in ["din kod", "verifieringskod", "dela inte"]): return "#SV"
    if any(w in text_lower for w in ["bekræftelseskode", "del ikke"]): return "#DA"
    if any(w in text_lower for w in ["bekreftelseskode", "ikke del"]): return "#NO"
    if any(w in text_lower for w in ["vahvistuskoodi", "älä jaa"]): return "#FI"
    if any(w in text_lower for w in ["váš kód", "ověřovací kód", "nesdílejte"]): return "#CS"
    if any(w in text_lower for w in ["overovací kód", "nezdieľajte"]): return "#SK"
    if any(w in text_lower for w in ["ellenőrző kód", "ne oszd meg"]): return "#HU"
    if any(w in text_lower for w in ["codul tău", "codul de verificare", "nu partaja"]): return "#RO"
    if any(w in text_lower for w in ["kontrolni kod", "kod za potvrdu", "ne delite"]): return "#HR"
    if any(w in text_lower for w in ["код за потвърждение", "не споделяйте"]): return "#BG"
    if any(w in text_lower for w in ["ваш код", "код підтвердження"]): return "#UK"
    if any(w in text_lower for w in ["msimbo wako", "usishiriki"]): return "#SW"
    if any(w in text_lower for w in ["verifikasiekode", "moenie deel nie"]): return "#AF"
    return "#EN"

def parse_chat_id(text):
    text = text.strip()
    if text.startswith("-100") or (text.startswith("-") and text[1:].isdigit()):
        return text
    if "t.me/" in text:
        parts = text.split("/")
        username = parts[-1]
        if username: return "@" + username if not username.startswith("@") else username
    if text.startswith("@"):
        return text
    return "@" + text

def is_admin(user_id):
    return user_id in bot_settings["admins"] or user_id == OWNER_ID

def check_force_join(user_id):
    if not bot_settings["fj_on"] or not bot_settings["fj_channels"]: return True
    if is_admin(user_id): return True
    for ch in bot_settings["fj_channels"]:
        res = api_call("getChatMember", {"chat_id": ch, "user_id": user_id})
        if res.get("ok") and res["result"]["status"] not in ["left", "kicked"]: continue
        else: return False
    return True

def send_force_join_msg(chat_id):
    kb = []
    for ch in bot_settings["fj_channels"]:
        url = f"https://t.me/{ch.replace('@', '')}" if ch.startswith("@") else ch
        kb.append([{"text": "Join Channel", "icon_custom_emoji_id": "5789428375261023681", "url": url, "style": "primary"}])
    kb.append([{"text": "Check Joined", "icon_custom_emoji_id": "5352694861990501856", "callback_data": "check_fj", "style": "success"}])
    txt = (_card("🔒 JOIN REQUIRED")
           + "<blockquote>Join all channels below to unlock the bot.</blockquote>\n"
           + ui_note("After joining, tap Check Joined."))
    send_message(chat_id, render_body_text(txt), reply_markup={"inline_keyboard": kb})

def is_user_banned(user_id):
    if is_admin(user_id): return False
    if user_id in user_banned_cache and time.time() - user_banned_cache[user_id]['time'] < 60:
        return user_banned_cache[user_id]['banned']
    banned = False
    if db:
        try:
            doc = db.collection('users').document(str(user_id)).get()
            banned = doc.exists and doc.to_dict().get("banned", False)
        except: pass
    user_banned_cache[user_id] = {'banned': banned, 'time': time.time()}
    return banned

def parse_panel_response(response_text, p_config=None):
    results = []
    p_type = p_config.get("type", "API Panel") if p_config else "API Panel"
    n_col_name = p_config.get("num_col_name", "number").lower() if p_config else "number"
    m_col_name = p_config.get("msg_col_name", "message").lower() if p_config else "message"
    n_idx = int(p_config.get("num_col_idx", 1)) - 1 if p_config and p_config.get("num_col_idx") else 1
    m_idx = int(p_config.get("msg_col_idx", 2)) - 1 if p_config and p_config.get("msg_col_idx") else 2
    if p_type == "Auto Captcha Panel":
        try:
            soup = BeautifulSoup(response_text, 'html.parser')
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                if not rows: continue
                final_n_idx = n_idx
                final_m_idx = m_idx
                header_cells = rows[0].find_all(['th', 'td'])
                for i, cell in enumerate(header_cells):
                    c_text = cell.get_text(strip=True).lower()
                    if n_col_name in c_text: final_n_idx = i
                    if m_col_name in c_text: final_m_idx = i
                for row in rows:
                    cols = row.find_all(['td', 'th'])
                    if all(c.name == 'th' for c in cols): continue
                    if len(cols) > max(final_n_idx, final_m_idx):
                        num_text = cols[final_n_idx].get_text(separator=" ", strip=True)
                        msg_text = cols[final_m_idx].get_text(separator=" ", strip=True)
                        clean_num = re.sub(r'\D', '', num_text)
                        if clean_num and 5 <= len(clean_num) <= 18:
                            otp = extract_otp_code(msg_text)
                            if otp and len(msg_text) > 4:
                                results.append({"number": clean_num, "message": msg_text, "otp": otp})
        except Exception as e:
            pass
    else:
        try:
            data = json.loads(response_text)
            temp_results = []
            def process_item(item):
                pot_nums_list = []
                pot_msg = None
                values = []
                if isinstance(item, dict):
                    lower_keys = {str(k).lower(): v for k, v in item.items()}
                    for k in ["number", "num", "phone", "msisdn", "sender"]:
                        if k in lower_keys:
                            clean_val = re.sub(r'\D', '', str(lower_keys[k]))
                            if 5 <= len(clean_val) <= 18:
                                if clean_val not in pot_nums_list: pot_nums_list.append(clean_val)
                    for k in ["message", "msg", "sms", "content", "text"]:
                        if k in lower_keys:
                            val = str(lower_keys[k])
                            if len(val) > 4:
                                pot_msg = val
                                break
                    values = list(item.values())
                elif isinstance(item, list):
                    values = item
                for v in values:
                    if isinstance(v, (dict, list)) or v is None: continue
                    v_str = str(v).strip()
                    clean_v = re.sub(r'\D', '', v_str)
                    if 7 <= len(clean_v) <= 18 and re.fullmatch(r'\+?[\d\s\-().]{7,25}', v_str):
                        if not re.search(r'\d{4}[-/]\d{2}[-/]\d{2}', v_str) and not re.search(r'\d{2}:\d{2}:\d{2}', v_str) and "." not in v_str:
                            if clean_v not in pot_nums_list:
                                pot_nums_list.append(clean_v)
                    if len(v_str) > 4 and not v_str.isdigit():
                        if extract_otp_code(v_str):
                            if pot_msg is None or len(v_str) > len(pot_msg):
                                pot_msg = v_str
                pot_num = None
                if pot_nums_list:
                    matched_user_num = None
                    for n in pot_nums_list:
                        if n in stex_assigned_numbers or any(n in str(key) for key in stex_assigned_numbers.keys()):
                            matched_user_num = n
                            break
                    if matched_user_num:
                        pot_num = matched_user_num
                    elif len(pot_nums_list) >= 2:
                        pot_num = pot_nums_list[1]
                    else:
                        pot_num = pot_nums_list[0]
                if pot_num and pot_msg:
                    otp = extract_otp_code(pot_msg)
                    if otp:
                        temp_results.append({"number": pot_num, "message": pot_msg, "otp": otp})
            def traverse_json(node):
                if isinstance(node, list):
                    if len(node) > 0 and not isinstance(node[0], (dict, list)):
                        process_item(node)
                    for child in node:
                        if isinstance(child, (dict, list)):
                            traverse_json(child)
                elif isinstance(node, dict):
                    process_item(node)
                    for val in node.values():
                        if isinstance(val, (dict, list)):
                            traverse_json(val)
            traverse_json(data)
            seen = set()
            for r in temp_results:
                uid = f"{r['number']}_{r['otp']}"
                if uid not in seen:
                    seen.add(uid)
                    results.append(r)
        except: pass
    return results

def attempt_auto_login(p, idx):
    login_url = p.get("login_url", "").strip()
    if not login_url.startswith("http"):
        login_url = "http://" + login_url
    if not login_url.lower().endswith('/login') and not login_url.lower().endswith('.php'):
        login_url = f"{login_url.rstrip('/')}/login"
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
    })
    try:
        res = session.get(login_url, timeout=15)
        soup = BeautifulSoup(res.text, 'html.parser')
        all_text = res.text
        captcha_match = re.search(r'(\d+\s*[\+\-\*]\s*\d+)\s*[=\?:]', all_text)
        if not captcha_match:
            captcha_match = re.search(r'what is\s*(\d+\s*[\+\-\*]\s*\d+)', all_text, re.I)
        if not captcha_match:
            elements = soup.find_all(["label", "div", "span", "p", "strong"])
            for el in elements:
                txt = el.get_text(separator=" ", strip=True)
                if any(op in txt for op in ["+", "-", "*"]):
                    m = re.search(r'(\d+\s*[\+\-\*]\s*\d+)', txt)
                    if m:
                        captcha_match = m
                        break
        captcha_text = captcha_match.group(1) if captcha_match else "0 + 0"
        answer = "0"
        m2 = re.search(r'(\d+)\s*([\+\-\*])\s*(\d+)', captcha_text)
        if m2:
            a, op, b = int(m2.group(1)), m2.group(2), int(m2.group(3))
            if op == '+': answer = str(a + b)
            elif op == '-': answer = str(a - b)
            elif op == '*': answer = str(a * b)
        form = soup.find("form")
        if not form:
            p["login_status"] = "❌ No login form found"
            return False
        action = form.get("action")
        post_url = urljoin(login_url, action) if action else login_url
        form_data = {}
        for hidden in form.find_all("input", type="hidden"):
            name = hidden.get("name")
            if name: form_data[name] = hidden.get("value") or ""
        user_input = None
        for inp in form.find_all("input"):
            name = (inp.get("name") or "").lower()
            if name in ("user", "email", "id", "username"):
                user_input = inp
                break
        if not user_input:
            for inp in form.find_all("input", type="text"):
                placeholder = (inp.get("placeholder") or "").lower()
                if "user" in placeholder or "email" in placeholder:
                    user_input = inp
                    break
        if not user_input:
            user_input = form.find("input", type="text")
        pass_input = None
        for inp in form.find_all("input"):
            name = (inp.get("name") or "").lower()
            if "pass" in name:
                pass_input = inp
                break
        if not pass_input:
            pass_input = form.find("input", type="password")
        captcha_input = None
        for inp in form.find_all("input"):
            placeholder = (inp.get("placeholder") or "").lower()
            name = (inp.get("name") or "").lower()
            if "captcha" in placeholder or "verification" in placeholder or "ans" in placeholder or "code" in placeholder:
                captcha_input = inp
                break
        if not captcha_input:
            for inp in form.find_all("input"):
                name = (inp.get("name") or "").lower()
                if name in ("captcha", "verification", "answer", "code"):
                    captcha_input = inp
                    break
        user_field = user_input.get("name") if user_input else "username"
        pass_field = pass_input.get("name") if pass_input else "password"
        captcha_field = captcha_input.get("name") if captcha_input else "answer"
        form_data[user_field] = p.get("username", "")
        form_data[pass_field] = p.get("password", "")
        if captcha_field:
            form_data[captcha_field] = answer
        login_req = session.post(post_url, data=form_data, allow_redirects=True, timeout=15)
        msg_link = p.get("msg_link", "").strip()
        if not msg_link.startswith("http") and msg_link != "":
            msg_link = "http://" + msg_link
        check_url = msg_link if msg_link else f"{login_url.split('/login')[0]}/client/SMSCDRStats"
        check_res = session.get(check_url, timeout=10)
        if 'logout' in login_req.text.lower() or 'logout' in check_res.text.lower() or 'sms reports' in check_res.text.lower() or 'dashboard' in check_res.text.lower() or 'cdrs' in check_res.text.lower():
            panel_sessions[idx] = session
            p["login_status"] = "✅ Active & Fetching"
            return True
        else:
            p["login_status"] = f"❌ Login Failed (Math: {captcha_text} = {answer})"
            return False
    except Exception as e:
        p["login_status"] = f"❌ Error: {str(e)[:20]}"
    return False

_panel_workers = {}

def _panel_index(p):
    for i, x in enumerate(bot_settings.get("panels", [])):
        if x is p:
            return i
    return None

# ==========================================
# 🔌 BASHA API PANEL (provider: basha)
# ==========================================
BASHA_BASE = "https://basha.cc"
BASHA_MIN_GAP = 3.0   # token er 5 req/s limit er moddhe thakar jonno

def _basha_fetch(idx, p, http):
    now = time.time()
    if now - p.get("basha_last", 0) < BASHA_MIN_GAP:
        return []
    p["basha_last"] = now
    token = str(p.get("token", "")).strip()
    if not token:
        return []
    try:
        r = http.get(f"{BASHA_BASE}/api/legacy/recent-sms", params={"limit": 50},
                     headers={"Authorization": f"Bearer {token}"}, timeout=10)
    except Exception:
        return []
    if r.status_code == 429:
        p["basha_last"] = now + 2
        return []
    if r.status_code != 200:
        return []
    try:
        msgs = (r.json() or {}).get("messages", [])
    except Exception:
        return []
    items = []
    for m in msgs:
        num = re.sub(r"\D", "", str(m.get("destination_number", "")))
        text_ = str(m.get("message_text", ""))
        otp = extract_otp_code(text_)
        if num and otp:
            items.append({"number": num, "otp": otp, "message": text_})
    # প্যানেল প্রথমবার যোগ হলে আগের OTP গুলো শুধু 'দেখা' হিসেবে মার্ক হবে, কাউকে পাঠানো হবে না
    if not p.get("basha_seeded"):
        with otp_lock:
            for it in items:
                processed_otps.add(f"{it['number']}_{it['otp']}")
        p["basha_seeded"] = True
        save_db()
        return []
    return items

def _fetch_panel_data(idx, p, http):
    """একটা প্যানেল থেকে নতুন ডাটা আনে। ডাটা না থাকলে/এরর হলে [] ফেরত দেয়।"""
    if p.get("type") == "Auto Captcha Panel":
        sess = panel_sessions.get(idx)
        if not sess:
            now = time.time()
            if now - p.get("last_login_attempt", 0) < 30:
                return []
            p["last_login_attempt"] = now
            success = attempt_auto_login(p, idx)
            save_db()
            if not success:
                return []
            sess = panel_sessions.get(idx)
        try:
            parsed_data, _ = fetch_cpt_panel_cdrs(p, sess, p["msg_link"])
            p["login_status"] = "✅ Active & Fetching"
            return parsed_data
        except Exception:
            p["login_status"] = "❌ Session Expired (Retrying...)"
            panel_sessions.pop(idx, None)
            save_db()
            return []
    if p.get("provider") == "basha":
        return _basha_fetch(idx, p, http)
    if not (p.get("api_url") or p.get("full_api_url")):
        return []
    full_url = p.get("full_api_url", "").strip()
    url = p.get("api_url", "").strip()
    token = p.get("token", "").strip()
    if not full_url and not url:
        return []
    urls_to_try = []
    if full_url:
        urls_to_try.append(full_url)
    else:
        if "{token}" in url or "{key}" in url:
            urls_to_try.append(url.replace("{token}", token).replace("{key}", token))
        elif "token=" in url or "key=" in url:
            urls_to_try.append(url)
        else:
            sep = '&' if '?' in url else '?'
            urls_to_try.append(f"{url}{sep}token={token}")
            urls_to_try.append(f"{url}{sep}key={token}&start=0")
            urls_to_try.append(f"{url}{sep}key={token}")
    parsed_data = []
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
    for try_url in urls_to_try:
        try:
            res = http.get(try_url, headers=headers, timeout=10)
            parsed_data = parse_panel_response(res.text, p)
            if parsed_data:
                if not full_url and try_url != url and token:
                    p["api_url"] = try_url.replace(token, "{token}")
                    save_db()
                break
        except Exception:
            continue
    limit = p.get("records", 0)
    if limit > 0:
        parsed_data = parsed_data[:limit]
    return parsed_data

def _send_user_otp(owner_id, owner_reward, num, otp, msg_text):
    """ইউজারের ইনবক্সে কম্প্যাক্ট OTP (সবার আগে, আলাদা পুলে)।"""
    try:
        get_user(owner_id)
        inbox_msg = build_otp_message(num, otp, msg_text, None, is_group=False)
        if owner_reward > 0:
            update_balance(owner_id, owner_reward)
            bal = get_user(owner_id).get("balance", 0.0)
            inbox_msg += f"\n{PEM['money']} <b>+{fmt_usd(owner_reward)} USD</b> {PEM['ok']} = <b>{fmt_usd(round(bal, 4))} USD</b>"
        # same copy-button icon the group message already uses (proven to work)
        inbox_kb = {"inline_keyboard": [[{"text": f"{otp}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": otp}, "style": "success"}]]}
        res = send_message(owner_id, render_body_text(inbox_msg), reply_markup=inbox_kb)
        if not (res and res.get("ok")):
            print(f"⚠️ inbox OTP failed for {owner_id}: {res.get('description') if res else res} -> retrying plain")
            plain = f"🔑 {otp}\n+{num}"
            res = send_message(owner_id, plain, reply_markup={"inline_keyboard": [[{"text": f"{otp}", "copy_text": {"text": otp}}]]}, parse_mode=None)
            if not (res and res.get("ok")):
                print(f"❌ inbox OTP plain retry failed for {owner_id}: {res.get('description') if res else res}")
        if db:
            bump_otp_count(owner_id)
    except Exception as e:
        print(f"❌ user OTP send error ({owner_id}): {e}")

def _forward_to_groups(num, otp, msg_text):
    """OTP গ্রুপে ফরওয়ার্ড (ব্যাকগ্রাউন্ডে — ইউজারের ডেলিভারি আটকায় না)।"""
    try:
        display_msg = build_otp_message(num, otp, msg_text, None, is_group=True)
        for fw in list(bot_settings.get("fw_groups", [])):
            kb = []
            temp_row = [{"text": f"{otp}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": otp}}]
            for btn in fw.get("buttons", []):
                b_obj = {"text": btn["text"], "url": btn["url"]}
                if "icon_custom_emoji_id" in btn:
                    b_obj["icon_custom_emoji_id"] = btn["icon_custom_emoji_id"]
                temp_row.append(b_obj)
                if len(temp_row) == 2:
                    kb.append(temp_row)
                    temp_row = []
            if temp_row:
                kb.append(temp_row)
            _bg_pool.submit(send_message, fw["chat_id"], display_msg, reply_markup={"inline_keyboard": kb})
    except Exception as e:
        print(f"❌ group forward error: {e}")

def _deliver_panel_otp(item, routes=None):
    num = item["number"]
    otp = item["otp"]
    msg_text = item["message"]
    clean_api_num = _sc(num)
    owners_rewards = {}
    for uid, session_data in (routes if routes is not None else routing_sessions()).items():
        for act_num in session_data.get("nums", []):
            act_clean = _sc(act_num)
            if act_clean == clean_api_num or (len(act_clean) >= 8 and act_clean.endswith(clean_api_num[-8:])) or (len(clean_api_num) >= 8 and clean_api_num.endswith(act_clean[-8:])):
                if uid not in owners_rewards:
                    owners_rewards[uid] = get_owner_reward(session_data, act_num, clean_api_num)
                break
    if not owners_rewards:
        for stex_n, n_owner in list(stex_assigned_numbers.items()):
            clean_stex = _sc(stex_n)
            if clean_stex == clean_api_num or (len(clean_stex) >= 8 and clean_stex.endswith(clean_api_num[-8:])) or (len(clean_api_num) >= 8 and clean_api_num.endswith(clean_stex[-8:])):
                owners_rewards[n_owner] = float(bot_settings.get("otp_reward", 0.0))
                break
    # ১) আগে ইউজার, ২) তারপর গ্রুপ
    for owner_id, owner_reward in owners_rewards.items():
        _dm_pool.submit(_send_user_otp, owner_id, owner_reward, num, otp, msg_text)
    _bg_pool.submit(_forward_to_groups, num, otp, msg_text)
    _bg_pool.submit(record_traffic, num, msg_text)

def _process_panel_items(parsed_data):
    fresh = []
    with otp_lock:
        for item in parsed_data:
            uid_ = f"{item['number']}_{item['otp']}"
            if uid_ in processed_otps:
                continue
            processed_otps.add(uid_)
            fresh.append(item)
        if len(processed_otps) > 20000:
            for o in list(processed_otps)[:5000]:
                processed_otps.discard(o)
    if not fresh:
        return
    routes = routing_sessions()          # built once per batch instead of once per OTP
    for item in fresh:
        try:
            _deliver_panel_otp(item, routes)
        except Exception as e:
            print(f"❌ OTP deliver error: {e}")
    # OTP আসা নাম্বারগুলো স্টক থেকে বাদ + রেজিস্ট্রিতে (আর অ্যাড করা যাবে না)
    try:
        mark_otps_received([i["number"] for i in fresh])
    except Exception as e:
        print(f"❌ stock consume error: {e}")

def _panel_worker(p):
    http = requests.Session()
    http.mount("http://", HTTPAdapter(pool_connections=4, pool_maxsize=8, max_retries=0))
    http.mount("https://", HTTPAdapter(pool_connections=4, pool_maxsize=8, max_retries=0))
    errors = 0
    while True:
        try:
            idx = _panel_index(p)
            if idx is None:      # প্যানেল ডিলিট হয়েছে
                break
            if p.get("status") == "ON":
                t0 = time.time()
                data = _fetch_panel_data(idx, p, http)
                if data:
                    _process_panel_items(data)
                errors = 0
        except Exception as e:
            errors += 1
            print(f"⚠️ panel worker error ({p.get('name')}): {e}")
        # fast when healthy; gentle back-off (max 5s) when a panel keeps failing so it never gets us banned
        time.sleep(PANEL_POLL_INTERVAL if errors == 0 else min(5.0, PANEL_POLL_INTERVAL * (2 ** min(errors, 5))))
    _panel_workers.pop(id(p), None)

def panel_monitor_thread():
    """ম্যানেজার: প্রতিটা প্যানেলের জন্য আলাদা ওয়ার্কার থ্রেড — একটা স্লো প্যানেল বাকিদের আটকায় না।"""
    while True:
        try:
            for p in list(bot_settings.get("panels", [])):
                w = _panel_workers.get(id(p))
                if w is None or not w.is_alive():
                    t = threading.Thread(target=_panel_worker, args=(p,), daemon=True)
                    _panel_workers[id(p)] = t
                    t.start()
        except Exception as e:
            print(f"⚠️ panel monitor error: {e}")
        time.sleep(2)

user_cache = {}

def get_user(user_id):
    if user_id in user_cache: return user_cache[user_id]
    if not db: return {"user_id": user_id, "balance": 0.0, "total_refers": 0, "total_otps": 0}
    doc_ref = db.collection('users').document(str(user_id))
    doc = doc_ref.get()
    if doc.exists: 
        data = doc.to_dict()
        if "total_otps" not in data: data["total_otps"] = 0
        if "banned" not in data: data["banned"] = False
        if "verified" not in data: data["verified"] = False
        user_cache[user_id] = data
        return data
    else:
        new_user = {"user_id": user_id, "balance": 0.0, "total_refers": 0, "total_otps": 0, "banned": False, "verified": False}
        doc_ref.set(new_user)
        user_cache[user_id] = new_user
        return new_user

def update_balance(user_id, amount):
    if user_id in user_cache:
        user_cache[user_id]["balance"] = user_cache[user_id].get("balance", 0.0) + float(amount)
    if not db: return
    def _fs_write():
        try:
            doc_ref = db.collection('users').document(str(user_id))
            doc_ref.set({"user_id": user_id, "balance": firestore.Increment(float(amount))}, merge=True)
        except: pass
    _bg_pool.submit(_fs_write)

def _credit_inviter(inviter, reward):
    """Pays one referral reward. Writes balance + refer count to Firestore in one call (not fire-and-forget),
    logs any failure instead of swallowing it, and refreshes the in-memory cache from the DB."""
    inviter = int(inviter)
    reward = float(reward)
    if not db:
        update_balance(inviter, reward)
        return True
    ref = db.collection('users').document(str(inviter))
    try:
        ref.set({"user_id": inviter, "balance": firestore.Increment(reward),
                 "total_refers": firestore.Increment(1)}, merge=True)
    except Exception as e:
        print(f"❌ referral credit failed for {inviter}: {e}")
        return False
    try:
        fresh = ref.get().to_dict() or {}
        if inviter in user_cache:
            user_cache[inviter].update(balance=fresh.get("balance", 0.0), total_refers=fresh.get("total_refers", 0))
    except Exception as e:
        print(f"⚠️ referral cache refresh failed for {inviter}: {e}")
    return True


@_fs_transactional
def _claim_referral_tx(transaction, ref):
    snap = ref.get(transaction=transaction)
    d = snap.to_dict() or {}
    inviter = d.get("referred_by")
    if not inviter or d.get("ref_paid"):
        return None
    transaction.update(ref, {"ref_paid": True})
    return inviter


def pay_referral_if_due(uid):
    """ইউজারের inviter কে একবারই পেমেন্ট দেয়। যেকোনো active পথ থেকে কল করা যায়, double pay হয় না।"""
    if not db:
        return
    try:
        ref = db.collection('users').document(str(uid))
        inviter = _claim_referral_tx(db.transaction(), ref)
    except Exception as e:
        print(f"❌ referral claim failed for {uid}: {e}")
        return
    if not inviter:
        return
    reward = float(bot_settings.get("refer_reward", 0.002))
    if _credit_inviter(inviter, reward):
        send_message(int(inviter), render_body_text(ref_notice_text(reward, uid)))
    else:
        try:
            db.collection('users').document(str(uid)).update({"ref_paid": False})
        except Exception as e:
            print(f"❌ referral rollback failed for {uid}: {e}")


def _unused_add_referral(inviter_id, new_user_id):
    if not db.collection('users').document(str(new_user_id)).get().exists:
        get_user(new_user_id) 
        reward = bot_settings.get("refer_reward", 0.002)
        _credit_inviter(inviter_id, reward)
        ref_msg = ref_notice_text(reward, new_user_id)
        send_message(inviter_id, render_body_text(ref_msg))

def get_cancel_kb():
    return {"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "cancel_state"}]]}

def main_menu(user_id):
    def b(t, ico, st):
        return {"text": t, "icon_custom_emoji_id": ico, "style": st}
    kb = [
        [b(BTN_GET, "6204108584381322968", "success")],
        [b(BTN_TRAFFIC, "5228875876879318811", "primary"), b(BTN_LEADER, "5353032893096567467", "primary")],
        [b(BTN_STATUS, "5352877703043258544", "primary"), b(BTN_ACCOUNT, "6190336264940559752", "success")],
        [b(BTN_REFER, "5420145051336485498", "success"), b(BTN_2FA, "5353022963132174959", "primary")],
        [b(BTN_SUPPORT, "5303138782004924588", "danger")],
    ]
    if is_admin(user_id):
        kb.append([b(BTN_ADMIN, "5420155432272438703", "danger")])
    return {"keyboard": kb, "resize_keyboard": True, "input_field_placeholder": "Select an option…"}

def get_admin_text():
    users_count = len(all_known_users)
    total_files = len(number_batches)
    available_nums = sum(len(b["numbers"]) for b in number_batches.values())
    frac = (available_nums / total_uploaded_stats) if total_uploaded_stats else 0
    maint = "🔴 <b>ON</b>" if bot_settings.get("maintenance_on") else "🟢 <b>OFF</b>"
    bc = "🟢 <b>ON</b>" if bot_settings.get("broadcast_on", True) else "🔴 <b>OFF</b>"
    txt = (
        _card("📊 ADMIN CONTROL PANEL")
        + ui_row(PEM['user'], "USERS", f"<b>{users_count}</b>")
        + ui_row(PEM['file'], "FILES", f"<b>{total_files}</b>")
        + ui_row(PEM['num'], "NUMBERS", f"<b>{total_uploaded_stats}</b>")
        + ui_row(PEM['ok'], "ASSIGNED", f"<b>{total_assigned_stats}</b>")
        + ui_row(PEM['rocket'], "AVAILABLE", f"<b>{available_nums}</b>")
        + f"<blockquote>{ui_bar(frac)} <b>{int(frac * 100)}%</b> of stock free</blockquote>\n"
        + ui_row("⏳", "PENDING WITHDRAWALS", f"<b>{len(pending_withdrawals)}</b>")
        + ui_row("📢", "NEW-NUMBER BROADCAST", bc)
        + ui_row("🛠", "MAINTENANCE", maint)
        + ui_note(f"Updated {_stamp()}")
    )
    return render_body_text(txt)

def admin_panel_keyboard():
    return {"inline_keyboard": [
        [{"text": "Live Control", "icon_custom_emoji_id": "5193100774988617665", "callback_data": "dxa_control"},
         {"text": "Leaderboard", "icon_custom_emoji_id": "5353032893096567467", "callback_data": "lb_main", "style": "success"}],
        [{"text": "Download Numbers", "icon_custom_emoji_id": "5257969839313526622", "callback_data": "dl_files"}],
        [{"text": "Upload Number", "icon_custom_emoji_id": "5353001161878182134", "callback_data": "upload_num"},
         {"text": "Delete Files", "icon_custom_emoji_id": "5422557736330106570", "callback_data": "delete_files"}],
        [{"text": "Edit OTP Rate", "icon_custom_emoji_id": "5395444784611480792", "callback_data": "edit_file_rewards"},
         {"text": "Broadcast", "icon_custom_emoji_id": "5789428375261023681", "callback_data": "broadcast_msg", "style": "success"}],
        [{"text": f"New-Number Broadcast: {'ON' if bot_settings.get('broadcast_on', True) else 'OFF'}", "icon_custom_emoji_id": "5789428375261023681", "callback_data": "toggle_bcast", "style": "success" if bot_settings.get("broadcast_on", True) else "danger"}],
        [{"text": "System", "icon_custom_emoji_id": "5420155432272438703", "callback_data": "system_settings"}],
        [{"text": "Used Numbers", "icon_custom_emoji_id": "5352694861990501856", "callback_data": "show_used"},
         {"text": "Unused Numbers", "icon_custom_emoji_id": "5352597830089347330", "callback_data": "show_unused"}],
        [{"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]]}

def system_settings_keyboard():
    return {"inline_keyboard": [
        [{"text": "StexSMS Control", "icon_custom_emoji_id": "5336972142066047577", "callback_data": "stex_control"},
         {"text": "Voltx Control", "icon_custom_emoji_id": "5336972142066047577", "callback_data": "voltx_control"}],
        [{"text": "First Root (Fast OTP)", "icon_custom_emoji_id": "5336972142066047577", "callback_data": "firstroot_control"},
         {"text": "Zenex Control", "icon_custom_emoji_id": "5336972142066047577", "callback_data": "zenex_control"}],
        [{"text": "Force Join System", "icon_custom_emoji_id": "5420517437885943844", "callback_data": "manage_fj"},
         {"text": "Admin Management", "icon_custom_emoji_id": "5420145051336485498", "callback_data": "manage_admins"}],
        [{"text": "OTP Group", "icon_custom_emoji_id": "5190447043545438788", "callback_data": "manage_otp_groups"},
         {"text": "User Management", "icon_custom_emoji_id": "5193063022226086560", "callback_data": "user_management"}],
        [{"text": "Subscription", "icon_custom_emoji_id": "5190899075968441286", "callback_data": "dummy_alert"},
         {"text": "AF Control", "icon_custom_emoji_id": "5193100774988617665", "callback_data": "dxa_control"}],
        [{"text": "Bank Numbers", "icon_custom_emoji_id": "5445221832074483553", "callback_data": "bk_admin"}],
        [{"text": "Premium Emoji", "icon_custom_emoji_id": "5352552689983067014", "callback_data": "manage_emojis"},
         {"text": "Test", "icon_custom_emoji_id": "5190781475468915802", "callback_data": "test_message_flow"}],
        [{"text": f"Maintenance: {'ON' if bot_settings.get('maintenance_on') else 'OFF'}", "icon_custom_emoji_id": "5190447043545438788", "callback_data": "toggle_maint", "style": "danger" if bot_settings.get("maintenance_on") else "success"}],
        [{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "back_to_admin"}]]}

def eduras_menu_keyboard():
    return {"inline_keyboard": [
        [{"text": "Add Basha Panel", "icon_custom_emoji_id": "5420396762189831222", "callback_data": "eduras_add_basha"}],
        [{"text": "Panel MANAGEMENT", "icon_custom_emoji_id": "5336879280578138635", "callback_data": "manage_panels"}],
        [{"text": "Menu Design", "icon_custom_emoji_id": "5190751148704833975", "callback_data": "menu_design_list"}],
        [{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}]]}

def get_user_management_text():
    total = len(all_known_users)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    txt = f"""➖➖➖➖➖➖➖➖
《 👋 USER VIEW 》
➖➖➖➖➖➖➖➖
📊 LIVE STATISTICS:
➖➖➖➖➖➖➖➖
🫂 TOTAL USERS: {total}
✅ VERIFIED USERS: (Hidden to save DB Cost)
🚫 BANNED USERS: (Hidden to save DB Cost)
➖➖➖➖➖➖➖➖
⌛ UPDATED: {now_str}"""
    return render_body_text(txt)

def user_management_keyboard():
    return {"inline_keyboard": [
        [{"text": "Manage Balance", "icon_custom_emoji_id": "5190576863226933563", "callback_data": "um_manage_balance"},
         {"text": "Ban/Unban User", "icon_custom_emoji_id": "5334807341109908955", "callback_data": "um_ban_unban"}],
        [{"text": "User Profile", "icon_custom_emoji_id": "5352861489541714456", "callback_data": "um_user_profile"}],
        [{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}]]}

def menu_design_list_keyboard():
    return {"inline_keyboard": [
        [{"text": "Edit /start Menu", "icon_custom_emoji_id": "5395444784611480792", "callback_data": "md_edit_start"}],
        [{"text": "Edit Get Number", "icon_custom_emoji_id": "5337132498965010628", "callback_data": "md_edit_get_number"},
         {"text": "Edit Search Number", "icon_custom_emoji_id": "5190645917711114179", "callback_data": "md_edit_search_number"}],
        [{"text": "Edit Select Country", "icon_custom_emoji_id": "5336972142066047577", "callback_data": "md_edit_select_country"}],
        [{"text": "Edit Traffic", "icon_custom_emoji_id": "5353032893096567467", "callback_data": "md_edit_traffic"},
         {"text": "Edit Refer", "icon_custom_emoji_id": "5420396762189831222", "callback_data": "md_edit_refer"}],
        [{"text": "Edit WITHDRAWAL", "icon_custom_emoji_id": "5352585194295564660", "callback_data": "md_edit_withdrawal"},
         {"text": "Edit SUPPORT", "icon_custom_emoji_id": "5420145051336485498", "callback_data": "md_edit_support"}],
        [{"text": "Reset Defaults", "icon_custom_emoji_id": "5192812028632274956", "callback_data": "md_reset_defaults"}],
        [{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}]]}

def menu_edit_options_keyboard(menu_key):
    return {"inline_keyboard": [
        [{"text": "Edit Body (Text)", "icon_custom_emoji_id": "5395444784611480792", "callback_data": f"md_text_{menu_key}"}],
        [{"text": "Edit Inline Buttons", "icon_custom_emoji_id": "5420155432272438703", "callback_data": f"md_btns_{menu_key}"}],
        [{"text": "Back to Menus", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "menu_design_list"}]]}

def menu_buttons_list_keyboard(menu_key):
    kb = []
    btns = bot_settings["custom_messages"].get(menu_key, {}).get("buttons", [])
    for idx, btn in enumerate(btns):
        kb.append([{"text": f"Del: {btn['text']}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"md_delbtn_{menu_key}_{idx}"}])
    kb.append([{"text": "Add Inline Button", "icon_custom_emoji_id": "5420323438508155202", "callback_data": f"md_addbtn_{menu_key}"}])
    kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"md_edit_{menu_key}"}])
    return {"inline_keyboard": kb}

def emoji_settings_keyboard():
    return {"inline_keyboard": [
        [{"text": "Upload Flags (TXT)", "icon_custom_emoji_id": "5353001161878182134", "callback_data": "up_flags_txt"},
         {"text": "Download Flags", "icon_custom_emoji_id": "5257969839313526622", "callback_data": "dl_flags_txt"}],
        [{"text": "Upload Services (TXT)", "icon_custom_emoji_id": "5353001161878182134", "callback_data": "up_apps_txt"},
         {"text": "Download Services", "icon_custom_emoji_id": "5257969839313526622", "callback_data": "dl_apps_txt"}],
        [{"text": "Delete All Flags", "icon_custom_emoji_id": "5422557736330106570", "callback_data": "del_all_flags"},
         {"text": "Add Single Emoji", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "add_single_emoji"}],
        [{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}]]}

def fj_settings_keyboard():
    status_text = 'ON' if bot_settings['fj_on'] else 'OFF'
    status_icon = "5352694861990501856" if bot_settings['fj_on'] else "5318840353510408444"
    kb = [[{"text": f"STATUS: {status_text}", "icon_custom_emoji_id": status_icon, "callback_data": "toggle_fj"}]]
    for idx, ch in enumerate(bot_settings["fj_channels"]):
        kb.append([{"text": f"Delete: {ch}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"del_fj_{idx}"}])
    kb.append([{"text": "Add Channel", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "add_fj"}])
    kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}])
    return {"inline_keyboard": kb}

def admin_settings_keyboard():
    kb = []
    for idx, adm in enumerate(bot_settings["admins"]):
        text_btn = f"Owner: {adm}" if adm == OWNER_ID else f"Delete: {adm}"
        icon_id = "5353032893096567467" if adm == OWNER_ID else "5420130255174145507"
        cb_data = "ignore" if adm == OWNER_ID else f"del_adm_{idx}"
        kb.append([{"text": text_btn, "icon_custom_emoji_id": icon_id, "callback_data": cb_data}])
    kb.append([{"text": "Add Admin", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "add_adm"}])
    kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}])
    return {"inline_keyboard": kb}

def otp_groups_list_keyboard():
    kb = [[{"text": "Edit OTP Button Link", "icon_custom_emoji_id": "5420517437885943844", "callback_data": "edit_otp_link"}]]
    for idx, fg in enumerate(bot_settings["fw_groups"]):
        kb.append([{"text": f"Group: {fg['chat_id']}", "icon_custom_emoji_id": "5193063022226086560", "callback_data": f"manage_fw_{idx}"}])
    kb.append([{"text": "Add Forward Group", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "add_fw"}])
    kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}])
    return {"inline_keyboard": kb}

def stex_control_keyboard():
    auto_status = "ON" if bot_settings.get("stex_auto", False) else "OFF"
    auto_emoji = "5352694861990501856" if auto_status == "ON" else "5420130255174145507"
    return {"inline_keyboard": [
        [{"text": "Add StexSMS Key", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "add_stex_key"},
         {"text": "View/Del Keys", "icon_custom_emoji_id": "5422557736330106570", "callback_data": "view_stex_keys"}],
        [{"text": "Manage StexSMS Services", "icon_custom_emoji_id": "5192739271886282680", "callback_data": "manage_stex_srv"}],
        [{"text": "Search Country", "icon_custom_emoji_id": "5336972142066047577", "callback_data": "stex_search_country"}],
        [{"text": f"Auto Range: {auto_status}", "icon_custom_emoji_id": auto_emoji, "callback_data": "toggle_stex_auto"}],
        [{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}]]}

def voltx_control_keyboard():
    auto_status = "ON" if bot_settings.get("voltx_auto", False) else "OFF"
    auto_emoji = "5352694861990501856" if auto_status == "ON" else "5420130255174145507"
    return {"inline_keyboard": [
        [{"text": "Add Voltx Key", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "add_voltx_key"},
         {"text": "View/Del Keys", "icon_custom_emoji_id": "5422557736330106570", "callback_data": "view_voltx_keys"}],
        [{"text": "Manage Voltx Services", "icon_custom_emoji_id": "5192739271886282680", "callback_data": "manage_voltx_srv"}],
        [{"text": f"Auto Range: {auto_status}", "icon_custom_emoji_id": auto_emoji, "callback_data": "toggle_voltx_auto"},
         {"text": "Search Country", "icon_custom_emoji_id": "5336972142066047577", "callback_data": "voltx_search_country"}],
        [{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}]]}

def firstroot_control_keyboard():
    auto_status = "ON" if bot_settings.get("firstroot_auto", False) else "OFF"
    auto_emoji = "5352694861990501856" if auto_status == "ON" else "5420130255174145507"
    return {"inline_keyboard": [
        [{"text": "Add Fast OTP Key", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "add_firstroot_key"},
         {"text": "View/Del Keys", "icon_custom_emoji_id": "5422557736330106570", "callback_data": "view_firstroot_keys"}],
        [{"text": "Manage Services", "icon_custom_emoji_id": "5192739271886282680", "callback_data": "manage_firstroot_srv"}],
        [{"text": f"Auto Range: {auto_status}", "icon_custom_emoji_id": auto_emoji, "callback_data": "toggle_firstroot_auto"},
         {"text": "Search Country", "icon_custom_emoji_id": "5336972142066047577", "callback_data": "firstroot_search_country"}],
        [{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}]]}

def zenex_control_keyboard():
    auto_status = "ON" if bot_settings.get("zenex_auto", False) else "OFF"
    auto_emoji = "5352694861990501856" if auto_status == "ON" else "5420130255174145507"
    return {"inline_keyboard": [
        [{"text": "Add Zenex Key", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "add_zenex_key"},
         {"text": "View/Del Keys", "icon_custom_emoji_id": "5422557736330106570", "callback_data": "view_zenex_keys"}],
        [{"text": "Manage Zenex Services", "icon_custom_emoji_id": "5192739271886282680", "callback_data": "manage_zenex_srv"}],
        [{"text": f"Auto Range: {auto_status}", "icon_custom_emoji_id": auto_emoji, "callback_data": "toggle_zenex_auto"},
         {"text": "Search Country", "icon_custom_emoji_id": "5336972142066047577", "callback_data": "zenex_search_country"}],
        [{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}]]}

def specific_fw_group_keyboard(idx):
    group = bot_settings["fw_groups"][idx]
    kb = []
    for b_idx, btn in enumerate(group.get("buttons", [])):
        kb.append([{"text": f"Del: {btn['text']}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"del_fwbtn_{idx}_{b_idx}"}])
    kb.append([{"text": "Add Inline Button", "icon_custom_emoji_id": "5420323438508155202", "callback_data": f"add_fwbtn_{idx}"}])
    kb.append([{"text": "Delete Entire Group", "icon_custom_emoji_id": "5422557736330106570", "callback_data": f"del_fw_{idx}"}])
    kb.append([{"text": "Back to Groups", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "manage_otp_groups"}])
    return {"inline_keyboard": kb}

def dxa_control_keyboard():
    w_status = "ON" if bot_settings["withdraw_on"] else "OFF"
    sup_status = "ON" if bot_settings.get("support_link") else "OFF"
    grp_status = "ON" if bot_settings.get("w_group") else "OFF"
    rep_status = "ON" if bot_settings.get("live_report_on", True) else "OFF"
    return {"inline_keyboard": [
        [{"text": f"WITHDRAW: {w_status}", "icon_custom_emoji_id": "5445221832074483553", "callback_data": "dxa_toggle_w"}],
        [{"text": f"MIN WITHDRAW: ${bot_settings['min_withdraw']} USDT", "icon_custom_emoji_id": "5352877703043258544", "callback_data": "dxa_min_w"},
         {"text": f"OTP REWARD: ${bot_settings['otp_reward']} USDT", "icon_custom_emoji_id": "5190576863226933563", "callback_data": "dxa_otp_r"}],
        [{"text": f"REFER REWARD: ${bot_settings['refer_reward']} USDT", "icon_custom_emoji_id": "5420396762189831222", "callback_data": "dxa_ref_r"},
         {"text": f"COOLDOWN: {bot_settings['cooldown']}s", "icon_custom_emoji_id": "5337172996211648018", "callback_data": "dxa_cool"}],
        [{"text": f"NUM/REQ: {bot_settings['num_req']}", "icon_custom_emoji_id": "5337132498965010628", "callback_data": "dxa_num_req"},
         {"text": f"NUM/SHARE: {bot_settings['num_share']}", "icon_custom_emoji_id": "5352862640592949843", "callback_data": "dxa_num_share"}],
        [{"text": f"LB REFRESH: {lb_refresh_hours()}H", "icon_custom_emoji_id": "5352877703043258544", "callback_data": "dxa_lb_h"}],
        [{"text": f"NUMBER LIFE: {number_active_seconds()}s", "icon_custom_emoji_id": "5337172996211648018", "callback_data": "dxa_life"},
         {"text": f"REPORT EVERY: {live_report_interval()} MIN", "icon_custom_emoji_id": "5352877703043258544", "callback_data": "dxa_rep_int"}],
        [{"text": f"LIVE REPORT: {rep_status}", "icon_custom_emoji_id": "5352877703043258544", "callback_data": "dxa_rep_toggle"},
         {"text": "SEND REPORT NOW", "icon_custom_emoji_id": "5352597830089347330", "callback_data": "dxa_rep_now"}],
        [{"text": f"SUPPORT LINK: {sup_status}", "icon_custom_emoji_id": "5420145051336485498", "callback_data": "dxa_sup_link"},
         {"text": "W. METHODS", "icon_custom_emoji_id": "5190899075968441286", "callback_data": "manage_w_methods"}],
        [{"text": f"W. GROUP: {grp_status}", "icon_custom_emoji_id": "5420517437885943844", "callback_data": "dxa_w_group"},
         {"text": "BACK", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}]
    ]}

def w_methods_keyboard():
    kb = []
    for idx, m in enumerate(bot_settings["w_methods"]):
        kb.append([{"text": f"Delete: {m}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"del_wm_{idx}"}])
    kb.append([{"text": "Add Method", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "add_wm"}])
    kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "dxa_control"}])
    return {"inline_keyboard": kb}

def typed_panels_list_keyboard(p_type):
    kb = []
    for idx, p in enumerate(bot_settings["panels"]):
        if p.get("type", "API Panel") != p_type: continue
        action_text = f"Turn OFF {p['name']}" if p['status'] == 'ON' else f"Turn ON {p['name']}"
        action_icon = "5318840353510408444" if p['status'] == 'ON' else "5192812028632274956"
        icon_id = "5420155432272438703" 
        kb.append([
            {"text": action_text, "icon_custom_emoji_id": action_icon, "callback_data": f"tog_pnl_{idx}"},
            {"text": f"{p['name']}", "icon_custom_emoji_id": icon_id, "callback_data": f"conf_pnl_{idx}"}
        ])
    add_cb = "add_api_panel" if p_type == "API Panel" else "add_cpt_panel"
    kb.append([{"text": "Add New Provider", "icon_custom_emoji_id": "5420323438508155202", "callback_data": add_cb}])
    kb.append([{"text": "Delete Provider", "icon_custom_emoji_id": "5336944168944047463", "callback_data": f"list_del_{'api' if p_type=='API Panel' else 'cpt'}"}])
    kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "manage_panels"}])
    return {"inline_keyboard": kb}

def panel_config_keyboard(idx):
    p = bot_settings["panels"][idx]
    kb = []
    action_text = "Turn OFF" if p['status'] == 'ON' else "Turn ON"
    action_icon = "5318840353510408444" if p['status'] == 'ON' else "5192812028632274956"
    kb.append([{"text": action_text, "icon_custom_emoji_id": action_icon, "callback_data": f"tog_pnl_{idx}"}])
    if p["type"] != "Auto Captcha Panel":
        rec_count_text = "All (Unlimited)" if p.get('records', 0) == 0 else str(p.get('records'))
        kb.append([{"text": "Set API URL", "icon_custom_emoji_id": "5420517437885943844", "callback_data": f"set_p_api_{idx}"}])
        kb.append([{"text": "Set Token", "icon_custom_emoji_id": "5353022963132174959", "callback_data": f"set_p_tok_{idx}"}])
        kb.append([{"text": "🌐 Full API (URL+Token)", "icon_custom_emoji_id": "5420517437885943844", "callback_data": f"set_p_fapi_{idx}"}])
        kb.append([{"text": f"Set Records Count: {rec_count_text}", "icon_custom_emoji_id": "5192739271886282680", "callback_data": f"set_p_rec_{idx}"}])
    kb.append([{"text": "Test Connection", "icon_custom_emoji_id": "5352694861990501856", "callback_data": f"test_p_conn_{idx}"}])
    back_data = "manage_api_panels" if p.get("type", "API Panel") == "API Panel" else "manage_cpt_panels"
    kb.append([{"text": "Back to Providers", "icon_custom_emoji_id": "5267490665117275176", "callback_data": back_data}])
    return {"inline_keyboard": kb}

# ==========================================
# 🔥 GROUP-BASED TRAFFIC TRACKING
# ==========================================
group_otp_dedup = {}

def parse_otp_from_group_msg(text):
    """FW group message থেকে OTP, service, ISO parse করে।"""
    if not text:
        return None
    
    # ১. OTP বের করা
    otp = extract_otp_code(text)
    if not otp:
        return None
    
    # ২. সার্ভিস বের করা (মেসেজের <b>ট্যাগ</b> থেকে)
    service = "***"
    srv_match = re.search(r'SERVICE\s*:\s*.*?<b>([^<]+)</b>', text, re.IGNORECASE)
    if srv_match:
        service = srv_match.group(1).strip()
    else:
        detected = detect_service(text)
        if detected:
            service = detected

    # ৩. কান্ট্রি বের করা (মেসেজের <b>ট্যাগ</b> থেকে)
    iso = "XX"
    c_match = re.search(r'COUNTRY\s*:\s*.*?<b>([^<]+)</b>', text, re.IGNORECASE)
    if c_match:
        country_name = c_match.group(1).strip()
        for code, fdata in bot_settings.get("premium_flags", {}).items():
            if fdata.get("name", "").lower() == country_name.lower():
                iso = fdata.get("iso", "XX")
                break
    else:
        # যদি নাম না পাওয়া যায়, তবে ইমোজি দিয়ে খোঁজার চেষ্টা করবে
        for code, fdata in bot_settings.get("premium_flags", {}).items():
            if fdata.get("char") in text:
                iso = fdata.get("iso", "XX")
                break
    
    return {"otp": otp, "service": service, "iso": iso}

def track_group_message(msg):
    """FW গ্রুপের মেসেজ থেকে OTP পার্স করে ট্রাফিক লিস্টে সেভ করে।"""
    global recent_traffic
    text = msg.get("text") or msg.get("caption") or ""
    parsed = parse_otp_from_group_msg(text)
    if not parsed:
        return
    otp, service, iso = parsed["otp"], parsed["service"], parsed["iso"]

    # ডুপ্লিকেট চেক (একই OTP ৫ মিনিটে একবারই কাউন্ট হবে)
    dedup_key = f"{otp}_{service}_{iso}"
    now = time.time()
    if dedup_key in group_otp_dedup and now - group_otp_dedup[dedup_key] < 300:
        return
    group_otp_dedup[dedup_key] = now
    for k in [k for k, v in group_otp_dedup.items() if now - v > 300]:
        group_otp_dedup.pop(k, None)

    # ট্রাফিক লিস্টে সেভ করা
    app_full_name, _ = get_service_info_html(service, text)
    recent_traffic.append({"service": app_full_name, "iso": iso, "time": now})
    recent_traffic = [t for t in recent_traffic if now - t.get("time", 0) <= 900]
    save_local_db()

# ==========================================
# 🧹 AUTO TRAFFIC CLEANER (Every 10 Min)
# ==========================================
def traffic_cleaner_thread():
    """প্রতি ১ মিনিটে চেক করবে, ১০ মিনিটের পুরনো ডাটা অটো-ডিলিট করবে।"""
    global recent_traffic
    while True:
        try:
            time.sleep(60)  # প্রতি ১ মিনিট পর পর চেক
            now = time.time()
            before = len(recent_traffic)
            # শুধু শেষ ১০ মিনিটের ডাটা রাখো
            recent_traffic = [t for t in recent_traffic if now - t.get("time", 0) <= traffic_window_seconds()]
            if len(recent_traffic) != before:
                save_local_db()
        except Exception as e:
            pass
# ==========================================

def _handle_message_impl(msg):
    global total_uploaded_stats
    chat_id = msg["chat"]["id"]
    chat_type = msg["chat"].get("type", "private")
    if chat_type == "private" and msg.get("from"):
        sync_user_identity(msg["from"])
    
    # 🔥 গ্রুপ মেসেজ স্ক্যানার
    if chat_type in ["group", "supergroup"]:
        for fw in bot_settings.get("fw_groups", []):
            if str(fw.get("chat_id")) == str(chat_id):
                track_group_message(msg)
                break
        return
    
    if chat_type != "private":
        return
    
    if chat_type != "private":
        return
    text = msg.get("text", "") or ""
    text = LEGACY_MENU_MAP.get(text, text)
    register_user_local(chat_id)
    if is_user_banned(chat_id):
        send_message(chat_id, render_body_text(ban_text()))
        return
    if bot_settings.get("maintenance_on") and not is_admin(chat_id):
        send_message(chat_id, render_body_text(maintenance_text()))
        return
    if text.startswith("/start"):
        parts = text.split()
        if len(parts) > 1 and parts[1].isdigit():
            inviter = int(parts[1])
            if inviter != chat_id:
                if db:
                    doc = db.collection('users').document(str(chat_id)).get()
                    d0 = doc.to_dict() or {}
                    if "balance" not in d0 and "referred_by" not in d0:
                        get_user(chat_id)
                        db.collection('users').document(str(chat_id)).set({"referred_by": inviter, "ref_paid": False}, merge=True)
    if not check_force_join(chat_id):
        send_force_join_msg(chat_id)
        return
    if bank_handle_message(chat_id, text, msg):      # 🏦 private bank command + its input states
        return
    MAIN_MENU_CMDS = ALL_MENU_BTNS
    is_main_cmd = False
    if text in MAIN_MENU_CMDS or text.startswith("/start"):
        if chat_id in user_states: del user_states[chat_id]
        if chat_id in temp_data: del temp_data[chat_id]
        is_main_cmd = True
    if chat_id in user_states and not is_main_cmd:
        state = user_states[chat_id]
        if state == "wait_for_cpanel_url" and text:
            temp_data[chat_id]["p_data"]["login_url"] = text.strip()
            user_states[chat_id] = "wait_for_cpanel_user"
            send_message(chat_id, render_body_text("2️⃣ <b>Username</b>\n➡️ Panel এর Username দিন:"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_cpanel_user" and text:
            temp_data[chat_id]["p_data"]["username"] = text.strip()
            user_states[chat_id] = "wait_for_cpanel_pass"
            send_message(chat_id, render_body_text("3️⃣ <b>Password</b>\n➡️ Panel এর Password দিন:"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_cpanel_pass" and text:
            temp_data[chat_id]["p_data"]["password"] = text.strip()
            user_states[chat_id] = "wait_for_cpanel_msg_link"
            send_message(chat_id, render_body_text("4️⃣ <b>Message Link</b>\n➡️ যেখান থেকে SMS/OTP ডাটা (JSON) আসবে সেই Link দিন:"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_cpanel_msg_link" and text:
            temp_data[chat_id]["p_data"]["msg_link"] = text.strip()
            user_states[chat_id] = "wait_for_cpanel_num_col_name"
            send_message(chat_id, render_body_text("5️⃣ <b>Number Column Name</b>\n➡️ Data তে Number column এর নাম কী? (যেমন: number, phone):"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_cpanel_num_col_name" and text:
            temp_data[chat_id]["p_data"]["num_col_name"] = text.strip()
            user_states[chat_id] = "wait_for_cpanel_num_col_idx"
            send_message(chat_id, render_body_text("6️⃣ <b>Number Column Serial</b>\n➡️ Number Column এর Serial Number কত? (যেমন: 3, 5):"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_cpanel_num_col_idx" and text:
            if text.isdigit():
                temp_data[chat_id]["p_data"]["num_col_idx"] = int(text)
                user_states[chat_id] = "wait_for_cpanel_msg_col_name"
                send_message(chat_id, render_body_text("7️⃣ <b>Message Column Name</b>\n➡️ Message/OTP column এর নাম কী? (যেমন: message, sms):"), reply_markup=get_cancel_kb())
            else:
                send_message(chat_id, render_body_text("❌ Please enter a valid number serial!"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_cpanel_msg_col_name" and text:
            temp_data[chat_id]["p_data"]["msg_col_name"] = text.strip()
            user_states[chat_id] = "wait_for_cpanel_msg_col_idx"
            send_message(chat_id, render_body_text("8️⃣ <b>Message Column Serial</b>\n➡️ Message Column এর Serial Number কত? (যেমন: 5, 7):"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_add_firstroot_key" and text:
            bot_settings["firstroot_keys"].append(text.strip())
            save_db()
            delete_message(chat_id, msg["message_id"])
            edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text(f"✅ Fast OTP API Key Added! Total Keys: {len(bot_settings.get('firstroot_keys', []))}"), reply_markup=firstroot_control_keyboard())
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_add_frsc" and text:
            code = text.strip().replace("+", "")
            if "firstroot_search_countries" not in bot_settings:
                bot_settings["firstroot_search_countries"] = []
            bot_settings["firstroot_search_countries"].append(code)
            save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": "firstroot_search_country", "id": "internal"})
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_fr_srv_name" and text:
            srv = text.strip().upper()
            if "firstroot_services" not in bot_settings:
                bot_settings["firstroot_services"] = {}
            if srv not in bot_settings["firstroot_services"]:
                bot_settings["firstroot_services"][srv] = {}
            save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": "manage_firstroot_srv", "id": "internal"})
            del user_states[chat_id]
            return
        elif state == "wait_fr_cnt_name" and text:
            cnt = text.strip()
            srv = temp_data[chat_id]["srv"]
            if cnt not in bot_settings["firstroot_services"][srv]:
                bot_settings["firstroot_services"][srv][cnt] = []
            save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": f"fr_srv_{srv}", "id": "internal"})
            del user_states[chat_id]
            return
        elif state == "wait_fr_addr" and text:
            srv, cnt = temp_data[chat_id]["srv"], temp_data[chat_id]["cnt"]
            new_range = text.strip().replace("+", "")
            if new_range not in bot_settings["firstroot_services"][srv][cnt]:
                bot_settings["firstroot_services"][srv][cnt].append(new_range)
                if "firstroot_search_countries" not in bot_settings:
                    bot_settings["firstroot_search_countries"] = []
                if new_range not in bot_settings["firstroot_search_countries"]:
                    bot_settings["firstroot_search_countries"].append(new_range)
                save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": f"fr_cnt_{srv}_{cnt}", "id": "internal"})
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_cpanel_msg_col_idx" and text:
            if text.isdigit():
                temp_data[chat_id]["p_data"]["msg_col_idx"] = int(text)
                temp_data[chat_id]["p_data"]["login_status"] = "⏳ Pending Auto-Login..."
                bot_settings["panels"].append(temp_data[chat_id]["p_data"])
                save_db()
                send_message(chat_id, render_body_text(f"{PEM['ok']} <b>Auto Captcha Panel Added Successfully!</b>\nবট এখন থেকে নিজেই ব্যাকগ্রাউন্ডে ক্যাপচা সলভ করে লগিন করে নিবে।"), reply_markup=main_menu(chat_id))
                msg_id = temp_data[chat_id]["msg_id"]
                handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "manage_cpt_panels", "id": "internal"})
                del user_states[chat_id]
                del temp_data[chat_id]
            else:
                send_message(chat_id, render_body_text("❌ Please enter a valid number serial!"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_um_bal_uid" and text:
            target_uid_str = text.strip()
            if not target_uid_str.isdigit():
                send_message(chat_id, render_body_text("❌ Invalid ID! Please send a numeric User ID."), reply_markup=get_cancel_kb())
                return
            target_uid = int(target_uid_str)
            if db:
                doc = db.collection('users').document(str(target_uid)).get()
                if not doc.exists:
                    send_message(chat_id, render_body_text("❌ User not found in database!"), reply_markup=get_cancel_kb())
                    return
                current_bal = doc.to_dict().get('balance', 0.0)
                temp_data[chat_id]["target_uid"] = target_uid
                user_states[chat_id] = "wait_for_um_bal_amt"
                send_message(chat_id, render_body_text(f"✅ User found!\n💰 Current Balance: ${current_bal} USDT\n\n📝 Send the amount to ADD (e.g. 0.5) or REMOVE (e.g. -0.5):"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_um_bal_amt" and text:
            try:
                amt = float(text.strip())
                target_uid = temp_data[chat_id]["target_uid"]
                update_balance(target_uid, amt)
                send_message(chat_id, render_body_text(f"{PEM['ok']} Balance updated successfully for {target_uid}!"), reply_markup=main_menu(chat_id))
                send_message(target_uid, render_body_text(f"🔔 Your balance has been adjusted by <b>${amt} USDT</b> by an Admin."))
                del user_states[chat_id]
                del temp_data[chat_id]
            except ValueError:
                send_message(chat_id, render_body_text("❌ Invalid amount! Please send a number."), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_um_ban_uid" and text:
            target_uid_str = text.strip()
            if not target_uid_str.isdigit():
                send_message(chat_id, render_body_text("❌ Invalid ID!"), reply_markup=get_cancel_kb())
                return
            target_uid = int(target_uid_str)
            if db:
                doc_ref = db.collection('users').document(str(target_uid))
                doc = doc_ref.get()
                if not doc.exists:
                    send_message(chat_id, render_body_text("❌ User not found in database!"), reply_markup=get_cancel_kb())
                    return
                current_status = doc.to_dict().get("banned", False)
                new_status = not current_status
                doc_ref.update({"banned": new_status})
                user_banned_cache[target_uid] = {'banned': new_status, 'time': time.time()}
                status_text = "BANNED 🚫" if new_status else "UNBANNED ✅"
                send_message(chat_id, render_body_text(f"✅ User {target_uid} has been {status_text}!"), reply_markup=main_menu(chat_id))
                del user_states[chat_id]
                del temp_data[chat_id]
            return
        elif state == "wait_for_um_prof_uid" and text:
            target_uid_str = text.strip()
            if not target_uid_str.isdigit():
                send_message(chat_id, render_body_text("❌ Invalid ID!"), reply_markup=get_cancel_kb())
                return
            target_uid = int(target_uid_str)
            if db:
                doc = db.collection('users').document(str(target_uid)).get()
                if not doc.exists:
                    send_message(chat_id, render_body_text("❌ User not found in database!"), reply_markup=get_cancel_kb())
                    return
                data = doc.to_dict()
                is_verified = True if data.get('total_otps', 0) > 0 else data.get('verified', False)
                prof_text = f"""➖➖➖➖➖➖➖➖
👤 <b>USER PROFILE</b>
➖➖➖➖➖➖➖➖
🆔 ID: <code>{target_uid}</code>
💰 Balance: ${data.get('balance', 0.0)} USDT
🤝 Total Refers: {data.get('total_refers', 0)}
🔐 Total OTPs: {data.get('total_otps', 0)}
✅ Verified: {is_verified}
🚫 Banned: {data.get('banned', False)}
📡 Active Numbers: {len(user_live_numbers(target_uid))}
➖➖➖➖➖➖➖➖"""
                kb = {"inline_keyboard": [[{"text": "Active Numbers", "icon_custom_emoji_id": "5352721946054268944", "callback_data": f"um_act_{target_uid}"}],
                                          [{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "user_management"}]]}
                send_message(chat_id, render_body_text(prof_text), reply_markup=kb)
                del user_states[chat_id]
                del temp_data[chat_id]
            return
        elif state == "wait_for_menu_text" and text:
            try:
                menu_key = temp_data[chat_id]["menu_key"]
                formatted_html_text = extract_premium_html(msg)
                bot_settings["custom_messages"][menu_key]["text"] = formatted_html_text
                save_db()
                delete_message(chat_id, msg["message_id"])
                preview_text = render_body_text(formatted_html_text)
                success_text = f"{PEM['ok']} <b>Message Body Updated successfully!</b>\n\n🎨 <b>Editing: {menu_key.upper()}</b>\n\nPreview of current Text:\n{preview_text}"
                edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text(success_text), reply_markup=menu_edit_options_keyboard(menu_key))
            except Exception as e:
                send_message(chat_id, f"❌ Error saving text: {e}")
            finally:
                if chat_id in user_states: del user_states[chat_id]
                if chat_id in temp_data: del temp_data[chat_id]
            return
        elif state == "wait_for_menu_btn" and text:
            try:
                menu_key = temp_data[chat_id]["menu_key"]
                if "-" in text:
                    parts = text.split("-", 1)
                    btn_text = parts[0].strip()
                    btn_url = parts[1].strip()
                    emoji_id = None
                    emoji_char = ""
                    for ent in msg.get("entities", []):
                        if ent.get("type") == "custom_emoji":
                            emoji_id = ent.get("custom_emoji_id")
                            offset = ent.get("offset", 0)
                            length = ent.get("length", 0)
                            b_text = text.encode('utf-16-le')
                            emoji_char = b_text[offset*2:(offset+length)*2].decode('utf-16-le')
                            break
                    if emoji_char:
                        btn_text = btn_text.replace(emoji_char, "").strip()
                    btn_data = {"text": btn_text, "url": btn_url}
                    if emoji_id:
                        btn_data["icon_custom_emoji_id"] = emoji_id
                    bot_settings["custom_messages"][menu_key]["buttons"].append(btn_data)
                    save_db()
                    delete_message(chat_id, msg["message_id"])
                    edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text(f"{PEM['gear']} <b>Edit Inline Buttons: {menu_key.upper()}</b>"), reply_markup=menu_buttons_list_keyboard(menu_key))
                else:
                    send_message(chat_id, render_body_text(f"{PEM['no']} Invalid format. Use <code>Button Text - https://link.com</code>"))
            except Exception as e:
                pass
            finally:
                if chat_id in user_states: del user_states[chat_id]
                if chat_id in temp_data: del temp_data[chat_id]
            return
        elif state == "wait_for_test_service" and text:
            temp_data[chat_id]["service"] = text.strip()
            user_states[chat_id] = "wait_for_test_number"
            send_message(chat_id, render_body_text("📝 Send the Number (e.g. +8801712345678):"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_test_number" and text:
            temp_data[chat_id]["number"] = text.strip()
            user_states[chat_id] = "wait_for_test_otp"
            send_message(chat_id, render_body_text("📝 Send the OTP (e.g. 556677):"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_test_otp" and text:
            temp_data[chat_id]["otp"] = text.strip()
            user_states[chat_id] = "wait_for_test_lang"
            send_message(chat_id, render_body_text("📝 Send the Language (e.g. EN, AR):"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_test_lang" and text:
            lang = text.strip().upper()
            if not lang.startswith("#"):
                lang = "#" + lang
            srv = temp_data[chat_id]["service"]
            num = temp_data[chat_id]["number"]
            otp = temp_data[chat_id]["otp"]
            msg_text = temp_data[chat_id].get("msg_text", f"Test OTP {otp}")
            msg_out = build_otp_message(num, otp, msg_text, srv, is_group=True)
            for fw in bot_settings["fw_groups"]:
                kb = []
                temp_row = [{"text": f"{otp}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": otp}}]
                for btn in fw.get("buttons", []):
                    b_obj = {"text": btn["text"], "url": btn["url"]}
                    if "icon_custom_emoji_id" in btn: b_obj["icon_custom_emoji_id"] = btn["icon_custom_emoji_id"]
                    temp_row.append(b_obj)
                    if len(temp_row) == 2:
                        kb.append(temp_row)
                        temp_row = []
                if temp_row: kb.append(temp_row)
                send_message(fw["chat_id"], msg_out, reply_markup={"inline_keyboard": kb})
            send_message(chat_id, render_body_text(f"{PEM['ok']} Test message formatted and sent to all Forward Groups!"), reply_markup=main_menu(chat_id))
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_emoji_extract":
            entities = msg.get("entities", [])
            custom_emoji_id = None
            emoji_text = ""
            for ent in entities:
                if ent.get("type") == "custom_emoji":
                    custom_emoji_id = ent.get("custom_emoji_id")
                    offset = ent.get("offset", 0)
                    length = ent.get("length", 0)
                    b_text = msg.get("text", "").encode('utf-16-le')
                    emoji_text = b_text[offset*2:(offset+length)*2].decode('utf-16-le')
                    break
            if custom_emoji_id:
                temp_data[chat_id] = {"id": custom_emoji_id, "char": emoji_text}
                user_states[chat_id] = "wait_for_emoji_details"
                send_message(chat_id, render_body_text(f"{PEM['ok']} Emoji ID পাওয়া গেছে: <code>{custom_emoji_id}</code>\n\n📌 এখন এটি সেভ করার জন্য টাইপ এবং নাম লিখুন।\n\n<b>ফরমেট:</b>\n`FLAG | 880 | BD | Bangladesh`\nঅথবা\n`APP | WhatsApp`"), reply_markup=get_cancel_kb())
            else:
                send_message(chat_id, render_body_text(f"{PEM['no']} কোনো Premium Emoji পাওয়া যায়নি! দয়া করে Custom Emoji সেন্ড করুন।"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_emoji_details" and text:
            parts = [p.strip() for p in text.split("|")]
            mode = parts[0].upper()
            eid = temp_data[chat_id]["id"]
            char = temp_data[chat_id]["char"]
            if mode == "FLAG" and len(parts) == 4:
                code, iso, name = parts[1], parts[2], parts[3]
                bot_settings["premium_flags"][code] = {"char": char, "iso": iso.upper(), "name": name, "id": eid}
                save_db()
                send_message(chat_id, render_body_text(f"{PEM['ok']} Flag Emoji সেভ হয়েছে!\nCode: {code} | Name: {name}"), reply_markup=emoji_settings_keyboard())
            elif mode == "APP" and len(parts) == 2:
                name = parts[1]
                bot_settings["premium_apps"][name.upper()] = {"char": char, "id": eid, "name": name.title()}
                save_db()
                send_message(chat_id, render_body_text(f"{PEM['ok']} App Emoji সেভ হয়েছে!\nName: {name}"), reply_markup=emoji_settings_keyboard())
            else:
                send_message(chat_id, render_body_text(f"{PEM['no']} ফরম্যাট ভুল!\n\nসঠিক ফরম্যাট:\n`FLAG | 880 | BD | Bangladesh`\n`APP | WhatsApp`"))
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state in ["wait_for_flag_txt", "wait_for_app_txt"] and "document" in msg:
            doc = msg["document"]
            if not doc["file_name"].endswith(".txt"):
                send_message(chat_id, render_body_text(f"{PEM['no']} Please upload a .txt file only."))
                return
            file_id = doc["file_id"]
            file_info = requests.get(f"{BASE_URL}/getFile?file_id={file_id}").json()
            file_path = file_info["result"]["file_path"]
            content = requests.get(f"{FILE_URL}{file_path}").text
            mode = "flags" if state == "wait_for_flag_txt" else "apps"
            count = 0
            if mode == "flags":
                for line in content.splitlines():
                    json_match = re.search(r'(\{.*\})', line)
                    if json_match:
                        try:
                            data = json.loads(json_match.group(1))
                            char = data.get("emoji")
                            eid = data.get("id")
                            prefix_str = line[:json_match.start()].strip()
                            code_match = re.search(r'\((\d+)\)', prefix_str)
                            iso_match = re.search(r'\(([A-Za-z]+)\)', prefix_str)
                            if code_match and iso_match and char and eid:
                                code = code_match.group(1)
                                iso = iso_match.group(1).upper()
                                name = prefix_str.replace(f"({code})", "").replace(f"({iso_match.group(1)})", "").replace(char, "").strip()
                                bot_settings["premium_flags"][code] = {"char": char, "iso": iso, "name": name, "id": eid}
                                count += 1
                        except: pass
            else:
                for line in content.splitlines():
                    json_match = re.search(r'(\{.*\})', line)
                    if json_match:
                        try:
                            data = json.loads(json_match.group(1))
                            char = data.get("emoji")
                            eid = data.get("id")
                            name_part = line[:json_match.start()].strip()
                            name = name_part.replace(char, '').strip() if char else name_part
                            if char and eid and name:
                                bot_settings["premium_apps"][name.upper()] = {"char": char, "id": eid, "name": name}
                                count += 1
                        except: pass
            save_db()
            send_message(chat_id, render_body_text(f"{PEM['ok']} Successfully loaded {count} Emojis!"), reply_markup=emoji_settings_keyboard())
            del user_states[chat_id]
            return
        elif state == "wait_for_broadcast":
            msg_id = msg["message_id"]
            send_message(chat_id, render_body_text(f"{PEM['ok']} Broadcast started..."))
            threading.Thread(target=broadcast_copymessage, args=(chat_id, msg_id)).start()
            del user_states[chat_id]
            return
        elif state == "wait_for_txt" and "document" in msg:
            doc = msg["document"]
            if not doc["file_name"].endswith(".txt"):
                send_message(chat_id, render_body_text(f"{PEM['no']} Please upload a .txt file only."))
                return
            file_id = doc["file_id"]
            file_info = requests.get(f"{BASE_URL}/getFile?file_id={file_id}").json()
            file_path = file_info["result"]["file_path"]
            file_content = requests.get(f"{FILE_URL}{file_path}").text
            temp_data[chat_id] = {"numbers": file_content.splitlines(), "filename": doc["file_name"]}
            user_states[chat_id] = "wait_for_service"
            send_message(chat_id, render_body_text(f"{PEM['ok']} File received.\n\n📌 Enter the service name (e.g., WHATSAPP):"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_service" and text:
            temp_data[chat_id]["service"] = text.upper()
            user_states[chat_id] = "wait_for_country"
            send_message(chat_id, render_body_text(f"{PEM['ok']} Service set.\n\n🌍 Enter the country name (e.g., YEMEN):"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_country" and text:
            temp_data[chat_id]["country"] = text.upper()
            user_states[chat_id] = "wait_for_per_otp_reward"
            send_message(
                chat_id,
                render_body_text(
                    f"{PEM['ok']} Country set: <b>{text.upper()}</b>\n\n"
                    f"💰 এখন এই ফাইলের জন্য <b>per-OTP রিওয়ার্ড</b> দিন (যেমন: <code>0.01</code>)\n"
                    f"➡️ এই ফাইলের নাম্বারে OTP আসলে ইউজার এই পরিমাণ USDT পাবে।\n\n"
                    f"📊 বর্তমান গ্লোবাল OTP রিওয়ার্ড: <code>${bot_settings.get('otp_reward', 0.0)} USDT</code>"
                ),
                reply_markup=get_cancel_kb()
            )
            return
        elif state == "wait_for_per_otp_reward" and text:
            try:
                per_reward = float(text.strip())
                if per_reward < 0:
                    raise ValueError("negative")
            except ValueError:
                send_message(chat_id, render_body_text("❌ Invalid amount! Please enter a positive number (e.g. 0.01):"), reply_markup=get_cancel_kb())
                return

            country = temp_data[chat_id]["country"]
            service = temp_data[chat_id]["service"]
            raw_numbers = temp_data[chat_id]["numbers"]

            batch_id, clean_nums, skips = add_stock_batch(temp_data[chat_id]["filename"], service, country, per_reward, raw_numbers)
            skip_note = ""
            if any(skips.values()):
                skip_note = (
                    f"\n🚫 OTP আগেই এসেছে (বাদ): <b>{skips['otp']}</b>"
                    f"\n📦 স্টকে আগে থেকেই আছে (বাদ): <b>{skips['stock']}</b>"
                    f"\n♻️ ফাইলে ডুপ্লিকেট (বাদ): <b>{skips['dup']}</b>\n"
                )
            if not clean_nums:
                send_message(chat_id, render_body_text(f"⚠️ <b>কোনো নতুন নাম্বার অ্যাড হয়নি।</b>{skip_note}"), reply_markup=main_menu(chat_id))
                del user_states[chat_id]
                del temp_data[chat_id]
                return

            app_full_name, prem_app_html = get_service_info_html(service)
            prem_flag_html = get_flag_info_html(clean_nums[0]) if clean_nums else f"{PEM['world']} "
            broadcast_txt = f"➖➖➖➖➖➖➖➖\n《 NEW NUMBERS 》\n➖➖➖➖➖➖➖➖\n{prem_flag_html} {country} {prem_app_html} {service}\n➖➖➖➖➖➖➖➖\n📤 Total Added: <b>{len(clean_nums)}</b>\n💰 Per OTP: <b>${per_reward} USDT</b>\n➖➖➖➖➖➖➖➖\nUse /start to get your numbers!"
            broadcast_txt = render_body_text(broadcast_txt)
            
            def simple_broadcast(txt):
                b_session = requests.Session()
                url = f"{BASE_URL}/sendMessage"
                for u_id in list(all_known_users):
                    try:
                        b_session.post(url, json={"chat_id": u_id, "text": txt, "parse_mode": "HTML", "disable_web_page_preview": True}, timeout=5)
                    except: pass
                    time.sleep(0.05)
            
            send_message(chat_id, render_body_text(f"{PEM['ok']} Numbers added: <b>{len(clean_nums)}</b>\n💰 Per-OTP reward: <b>${per_reward} USDT</b>{skip_note}\n{'Starting broadcast...' if bot_settings.get('broadcast_on', True) else '🔕 Broadcast is OFF (Admin Panel).'}"))
            if bot_settings.get("broadcast_on", True):
                threading.Thread(target=simple_broadcast, args=(broadcast_txt,)).start()
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_edit_file_reward" and text:
            try:
                new_reward = float(text.strip())
                if new_reward < 0:
                    raise ValueError()
            except ValueError:
                send_message(chat_id, render_body_text("❌ Invalid amount! Try again:"), reply_markup=get_cancel_kb())
                return
            b_id = temp_data[chat_id]["batch_id"]
            if b_id in number_batches:
                number_batches[b_id]["per_otp_reward"] = new_reward
                save_db()
                send_message(chat_id, render_body_text(f"✅ Reward updated to <b>${new_reward} USDT</b> for <b>{number_batches[b_id]['filename']}</b>!"), reply_markup=main_menu(chat_id))
            delete_message(chat_id, msg.get("message_id"))
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_add_stex_key" and text:
            bot_settings["stex_keys"].append(text.strip())
            save_db()
            delete_message(chat_id, msg["message_id"])
            edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text(f"✅ StexSMS API Key Added! Total Keys: {len(bot_settings.get('stex_keys', []))}"), reply_markup=stex_control_keyboard())
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_add_voltx_key" and text:
            bot_settings["voltx_keys"].append(text.strip())
            save_db()
            delete_message(chat_id, msg["message_id"])
            edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text(f"✅ Voltx API Key Added! Total Keys: {len(bot_settings.get('voltx_keys', []))}"), reply_markup=voltx_control_keyboard())
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_basha_token" and text:
            token = text.strip()
            try:
                chk = requests.get(f"{BASHA_BASE}/api/legacy/numbers",
                                   headers={"Authorization": f"Bearer {token}"}, timeout=15)
                ok = chk.status_code == 200 and (chk.json() or {}).get("status") == "ok"
            except Exception:
                ok = False
            delete_message(chat_id, msg["message_id"])
            mid = temp_data.get(chat_id, {}).get("msg_id")
            if not ok:
                edit_message(chat_id, mid, render_body_text("❌ <b>Token invalid ba network error</b>\n\nAbar token pathan:"), reply_markup=get_cancel_kb())
                return
            bot_settings.setdefault("panels", []).append({
                "name": "Basha API", "type": "API Panel", "provider": "basha",
                "status": "ON", "token": token, "records": 0,
            })
            save_db()
            edit_message(chat_id, mid, render_body_text("✅ <b>Basha API Panel added</b>\n\nOTP ekhon theke ei panel theke ashbe."), reply_markup=eduras_menu_keyboard())
            user_states.pop(chat_id, None)
            temp_data.pop(chat_id, None)
            return
        elif state == "wait_for_add_zenex_key" and text:
            bot_settings["zenex_keys"].append(text.strip())
            save_db()
            delete_message(chat_id, msg["message_id"])
            edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text(f"✅ Zenex API Key Added! Total Keys: {len(bot_settings.get('zenex_keys', []))}"), reply_markup=zenex_control_keyboard())
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_add_zenex_sc" and text:
            code = text.strip().replace("+", "")
            if "zenex_search_countries" not in bot_settings:
                bot_settings["zenex_search_countries"] = []
            bot_settings["zenex_search_countries"].append(code)
            save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": "zenex_search_country", "id": "internal"})
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_zenex_srv_name" and text:
            srv = text.strip().upper()
            if "zenex_services" not in bot_settings:
                bot_settings["zenex_services"] = {}
            if srv not in bot_settings["zenex_services"]:
                bot_settings["zenex_services"][srv] = {}
            save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": "manage_zenex_srv", "id": "internal"})
            del user_states[chat_id]
            return
        elif state == "wait_zenex_cnt_name" and text:
            cnt = text.strip()
            srv = temp_data[chat_id]["srv"]
            if cnt not in bot_settings["zenex_services"][srv]:
                bot_settings["zenex_services"][srv][cnt] = []
            save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": f"zenex_srv_{srv}", "id": "internal"})
            del user_states[chat_id]
            return
        elif state == "wait_zenex_addr" and text:
            srv, cnt = temp_data[chat_id]["srv"], temp_data[chat_id]["cnt"]
            new_range = text.strip().replace("+", "")
            if new_range not in bot_settings["zenex_services"][srv][cnt]:
                bot_settings["zenex_services"][srv][cnt].append(new_range)
                if "zenex_search_countries" not in bot_settings:
                    bot_settings["zenex_search_countries"] = []
                if new_range not in bot_settings["zenex_search_countries"]:
                    bot_settings["zenex_search_countries"].append(new_range)
                save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": f"zenex_cnt_{srv}_{cnt}", "id": "internal"})
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_add_sc" and text:
            code = text.strip().replace("+", "")
            if "search_countries" not in bot_settings: bot_settings["search_countries"] = []
            bot_settings["search_countries"].append(code)
            save_db()
            delete_message(chat_id, msg["message_id"])
            kb = []
            for idx, c in enumerate(bot_settings.get("search_countries", [])):
                kb.append([{"text": f"❌ Delete {c}", "callback_data": f"del_sc_{idx}"}])
            kb.append([{"text": "➕ Add Country Code", "callback_data": "add_search_country"}])
            kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "stex_control"}])
            edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text("🌍 <b>Allowed Search Countries:</b>\nOnly these country codes will be allowed in Search Number."), reply_markup={"inline_keyboard": kb})
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_add_vsc" and text:
            code = text.strip().replace("+", "")
            if "voltx_search_countries" not in bot_settings: bot_settings["voltx_search_countries"] = []
            bot_settings["voltx_search_countries"].append(code)
            save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": "voltx_search_country", "id": "internal"})
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_nx_srv_name" and text:
            srv = text.strip().upper()
            if "stex_services" not in bot_settings: bot_settings["stex_services"] = {}
            if srv not in bot_settings["stex_services"]: bot_settings["stex_services"][srv] = {}
            save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": "manage_stex_srv", "id": "internal"})
            del user_states[chat_id]
            return
        elif state == "wait_nx_cnt_name" and text:
            cnt = text.strip()
            srv = temp_data[chat_id]["srv"]
            if cnt not in bot_settings["stex_services"][srv]: bot_settings["stex_services"][srv][cnt] = []
            save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": f"nx_srv_{srv}", "id": "internal"})
            del user_states[chat_id]
            return
        elif state == "wait_nx_addr" and text:
            srv, cnt = temp_data[chat_id]["srv"], temp_data[chat_id]["cnt"]
            new_range = text.strip().replace("+", "")
            if new_range not in bot_settings["stex_services"][srv][cnt]:
                bot_settings["stex_services"][srv][cnt].append(new_range)
                if "search_countries" not in bot_settings:
                    bot_settings["search_countries"] = []
                if new_range not in bot_settings["search_countries"]:
                    bot_settings["search_countries"].append(new_range)
                save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": f"nx_cnt_{srv}_{cnt}", "id": "internal"})
            del user_states[chat_id]
            return
        elif state == "wait_vx_srv_name" and text:
            srv = text.strip().upper()
            if "voltx_services" not in bot_settings: bot_settings["voltx_services"] = {}
            if srv not in bot_settings["voltx_services"]: bot_settings["voltx_services"][srv] = {}
            save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": "manage_voltx_srv", "id": "internal"})
            del user_states[chat_id]
            return
        elif state == "wait_vx_cnt_name" and text:
            cnt = text.strip()
            srv = temp_data[chat_id]["srv"]
            if cnt not in bot_settings["voltx_services"][srv]: bot_settings["voltx_services"][srv][cnt] = []
            save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": f"vx_srv_{srv}", "id": "internal"})
            del user_states[chat_id]
            return
        elif state == "wait_vx_addr" and text:
            srv, cnt = temp_data[chat_id]["srv"], temp_data[chat_id]["cnt"]
            new_range = text.strip().replace("+", "")
            if new_range not in bot_settings["voltx_services"][srv][cnt]:
                bot_settings["voltx_services"][srv][cnt].append(new_range)
                if "voltx_search_countries" not in bot_settings:
                    bot_settings["voltx_search_countries"] = []
                if new_range not in bot_settings["voltx_search_countries"]:
                    bot_settings["voltx_search_countries"].append(new_range)
                save_db()
            delete_message(chat_id, msg["message_id"])
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": temp_data[chat_id]["msg_id"]}, "data": f"vx_cnt_{srv}_{cnt}", "id": "internal"})
            del user_states[chat_id]
            return
        elif state == "wait_for_add_wm" and text:
            bot_settings["w_methods"].append(text.strip())
            save_db()
            delete_message(chat_id, msg["message_id"])
            edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text("💳 <b>WITHDRAWAL METHODS</b>\n\nManage your withdrawal methods below:"), reply_markup=w_methods_keyboard())
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_add_fj" and text:
            bot_settings["fj_channels"].append(parse_chat_id(text))
            save_db()
            delete_message(chat_id, msg["message_id"])
            edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text("🔗 <b>FORCE JOIN SYSTEM</b>\nManage channels below:\n<i>(Note: For private links, use numeric IDs like -100...)</i>"), reply_markup=fj_settings_keyboard())
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_add_adm" and text:
            if text.isdigit():
                bot_settings["admins"].append(int(text))
                save_db()
            delete_message(chat_id, msg["message_id"])
            edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text("👥 <b>ADMIN MANAGEMENT</b>\nManage your bot admins below:"), reply_markup=admin_settings_keyboard())
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_add_fw_id" and text:
            bot_settings["fw_groups"].append({"chat_id": text.strip(), "buttons": []})
            save_db()
            delete_message(chat_id, msg["message_id"])
            edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text("🛡 <b>OTP GROUP MANAGEMENT</b>\nManage settings below:"), reply_markup=otp_groups_list_keyboard())
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_add_fw_btn" and text:
            fw_idx = temp_data[chat_id]["fw_idx"]
            if "-" in text:
                parts = text.split("-", 1)
                btn_text = parts[0].strip()
                btn_url = parts[1].strip()
                emoji_id = None
                emoji_char = ""
                for ent in msg.get("entities", []):
                    if ent.get("type") == "custom_emoji":
                        emoji_id = ent.get("custom_emoji_id")
                        offset = ent.get("offset", 0)
                        length = ent.get("length", 0)
                        b_text = text.encode('utf-16-le')
                        emoji_char = b_text[offset*2:(offset+length)*2].decode('utf-16-le')
                        break
                if emoji_char:
                    btn_text = btn_text.replace(emoji_char, "").strip()
                btn_data = {"text": btn_text, "url": btn_url}
                if emoji_id:
                    btn_data["icon_custom_emoji_id"] = emoji_id
                bot_settings["fw_groups"][fw_idx]["buttons"].append(btn_data)
                save_db()
            delete_message(chat_id, msg["message_id"])
            edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text(f"🛡 <b>Manage Group:</b> {bot_settings['fw_groups'][fw_idx]['chat_id']}"), reply_markup=specific_fw_group_keyboard(fw_idx))
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_otp_link" and text:
            bot_settings["otp_link"] = text.strip()
            save_db()
            delete_message(chat_id, msg["message_id"])
            edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text("🛡 <b>OTP GROUP MANAGEMENT</b>\nManage settings below:"), reply_markup=otp_groups_list_keyboard())
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_panel_name" and text:
            p_name = text.strip()
            t_key = temp_data[chat_id].get("add_type", "api")
            msg_id = temp_data[chat_id]["msg_id"]
            delete_message(chat_id, msg["message_id"])
            if t_key == "logc":
                user_states[chat_id] = "wait_for_cpanel_url"
                temp_data[chat_id] = {"msg_id": msg_id, "p_data": {
                    "name": p_name, "type": "Auto Captcha Panel", "status": "ON", "records": 0, "login_status": "⏳ Pending First Login"
                }}
                edit_message(chat_id, msg_id, render_body_text("1️⃣ <b>Login URL</b>\n➡️ Panel এর Login Link দিন:"), reply_markup=get_cancel_kb())
                return
            else:
                bot_settings["panels"].append({
                    "name": p_name, "type": "API Panel", "status": "OFF", "api_url": "", "token": "", "records": 0
                })
                save_db()
                handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "manage_api_panels", "id": "internal"})
                if chat_id in user_states: del user_states[chat_id]
                if chat_id in temp_data: del temp_data[chat_id]
                return
        elif state == "wait_for_p_api" and text:
            idx = temp_data[chat_id]["p_idx"]
            bot_settings["panels"][idx]["api_url"] = text.strip()
            save_db()
            delete_message(chat_id, msg["message_id"])
            p = bot_settings["panels"][idx]
            ui_text = f"⚙️ <b>Configure {p['name']}</b>\n\n<b>Type:</b> {p['type']}\n<b>Status:</b> {'🟢 Monitoring' if p['status'] == 'ON' else '🔴 Stopped'}\n<b>API URL:</b> <code>{p.get('api_url', 'None')}</code>\n<b>Token:</b> <code>{p.get('token', 'None')}</code>"
            edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text(ui_text), reply_markup=panel_config_keyboard(idx))
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_p_tok" and text:
            idx = temp_data[chat_id]["p_idx"]
            bot_settings["panels"][idx]["token"] = text.strip()
            save_db()
            delete_message(chat_id, msg["message_id"])
            p = bot_settings["panels"][idx]
            ui_text = f"⚙️ <b>Configure {p['name']}</b>\n\n<b>Type:</b> {p['type']}\n<b>Status:</b> {'🟢 Monitoring' if p['status'] == 'ON' else '🔴 Stopped'}\n<b>API URL:</b> <code>{p.get('api_url', 'None')}</code>\n<b>Token:</b> <code>{p.get('token', 'None')}</code>"
            edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text(ui_text), reply_markup=panel_config_keyboard(idx))
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_p_fapi" and text:
            idx = temp_data[chat_id]["p_idx"]
            bot_settings["panels"][idx]["full_api_url"] = text.strip()
            save_db()
            delete_message(chat_id, msg["message_id"])
            p = bot_settings["panels"][idx]
            ui_text = f"⚙️ <b>Configure {p['name']}</b>\n\n<b>Type:</b> {p['type']}\n<b>Status:</b> {'🟢 Monitoring' if p['status'] == 'ON' else '🔴 Stopped'}\n<b>API URL:</b> <code>{p.get('api_url', 'None')}</code>\n<b>Full API URL:</b> <code>{p.get('full_api_url', 'None')}</code>"
            edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text(ui_text), reply_markup=panel_config_keyboard(idx))
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_p_rec" and text:
            if text.isdigit():
                idx = temp_data[chat_id]["p_idx"]
                bot_settings["panels"][idx]["records"] = int(text)
                save_db()
                delete_message(chat_id, msg["message_id"])
                p = bot_settings["panels"][idx]
                ui_text = f"⚙️ <b>Configure {p['name']}</b>\n\n<b>Type:</b> {p['type']}\n<b>Status:</b> {'🟢 Monitoring' if p['status'] == 'ON' else '🔴 Stopped'}\n<b>API URL:</b> <code>{p.get('api_url', 'None')}</code>\n<b>Token:</b> <code>{p.get('token', 'None')}</code>"
                edit_message(chat_id, temp_data[chat_id]["msg_id"], render_body_text(ui_text), reply_markup=panel_config_keyboard(idx))
            else:
                send_message(chat_id, render_body_text("❌ Please enter a valid number! Try again."), reply_markup=get_cancel_kb())
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "set_dxa":
            msg_id = temp_data[chat_id]["msg_id"]
            key = temp_data[chat_id]["key"]
            try:
                if key in ["min_withdraw", "otp_reward", "refer_reward", "daily_bonus_base", "daily_bonus_step"]: bot_settings[key] = float(text)
                elif key in ["cooldown", "num_req", "num_share", "number_active_seconds", "live_report_minutes", "lb_hours", "daily_bonus_cap"]: bot_settings[key] = int(text)
                else: bot_settings[key] = text
                save_db()
                delete_message(chat_id, msg["message_id"])
                edit_message(chat_id, msg_id, render_body_text(dxa_panel_text()), reply_markup=dxa_control_keyboard())
            except:
                delete_message(chat_id, msg["message_id"])
                edit_message(chat_id, msg_id, render_body_text(dxa_panel_text() + "\n❌ <b>INVALID VALUE</b>"), reply_markup=dxa_control_keyboard())
            del user_states[chat_id]
            del temp_data[chat_id]
            return
        elif state == "wait_for_search" and text:
            query = text.strip().replace("+", "")
            if not query.isdigit() or len(query) < 3 or len(query) > 9:
                send_message(chat_id, render_body_text("❌ Please enter a valid 3 to 9 digit number!"))
                return
            wait_msg = send_message(chat_id, render_body_text("⌛ <i>Processing... Finding Number...</i>"))
            wait_msg_id = wait_msg.get("result", {}).get("message_id")
            stock_picked = pick_stock_numbers(chat_id, bot_settings.get("num_req", 1), prefix=query)
            fetched_nums = []
            session_rewards = {}
            if not stock_picked:
                stex_allowed = bot_settings.get("search_countries", [])
                voltx_allowed = bot_settings.get("voltx_search_countries", [])
                zenex_allowed = bot_settings.get("zenex_search_countries", [])
                is_stex_allowed = any(query.startswith(c) for c in stex_allowed) if stex_allowed else False
                is_voltx_allowed = any(query.startswith(c) for c in voltx_allowed) if voltx_allowed else False
                is_zenex_allowed = any(query.startswith(c) for c in zenex_allowed) if zenex_allowed else False
                if not is_stex_allowed and not is_voltx_allowed and not is_zenex_allowed:
                    if wait_msg_id: delete_message(chat_id, wait_msg_id)
                    send_message(chat_id, render_body_text("❌ This country code is not allowed!"), reply_markup=main_menu(chat_id))
                    del user_states[chat_id]
                    return
                if wait_msg_id: edit_message(chat_id, wait_msg_id, render_body_text("⌛ <i>Processing... Finding Number via API...</i>"))
                is_voltx_used = False
                is_zenex_used = False
                req_count = bot_settings.get("num_req", 1)
                if is_voltx_allowed:
                    voltx_keys = bot_settings.get("voltx_keys", [])
                    for _ in range(req_count):
                        if len(fetched_nums) >= req_count: break
                        for api_key in voltx_keys:
                            try:
                                headers = {"mauthapi": api_key}
                                res = requests.post(f"{VOLTX_BASE_URL}/getnum", json={"rid": query}, headers=headers, timeout=10)
                                resp_data = res.json()
                                if resp_data.get("meta", {}).get("code") == 200 and resp_data.get("data"):
                                    num_str = str(resp_data["data"].get("no_plus_number", "")).replace("+", "")
                                    if not num_str: num_str = str(resp_data["data"].get("national_number", ""))
                                    fetched_nums.append(num_str)
                                    voltx_assigned_numbers[num_str] = chat_id 
                                    is_voltx_used = True
                                    total_assigned_stats += 1
                                    break
                            except: continue
                if len(fetched_nums) < req_count and is_zenex_allowed:
                    zenex_keys = bot_settings.get("zenex_keys", [])
                    for _ in range(req_count - len(fetched_nums)):
                        for api_key in zenex_keys:
                            try:
                                range_for_zenex = query
                                if not range_for_zenex.endswith("XXX") and not range_for_zenex.endswith("X"):
                                    range_for_zenex = range_for_zenex + "XXX"
                                headers = {"mapikey": api_key}
                                payload = {"range": range_for_zenex, "is_national": False, "remove_plus": False}
                                res = requests.post(f"{ZENEX_BASE_URL}/getnum", json=payload, headers=headers, timeout=15)
                                resp_data = res.json()
                                if resp_data.get("meta", {}).get("code") == 200 and resp_data.get("data"):
                                    num_str = str(resp_data["data"].get("full_number", "")).replace("+", "")
                                    if not num_str:
                                        num_str = str(resp_data["data"].get("number", "")).replace("+", "")
                                    if num_str:
                                        fetched_nums.append(num_str)
                                        is_zenex_used = True
                                        total_assigned_stats += 1
                                        break
                            except:
                                continue
                if len(fetched_nums) < req_count and is_stex_allowed:
                    stex_keys = bot_settings.get("stex_keys", [])
                    for _ in range(req_count - len(fetched_nums)):
                        for api_key in stex_keys:
                            try:
                                headers = {"mauthapi": api_key}
                                res = requests.post(f"{STEX_BASE_URL}/getnum", json={"rid": query}, headers=headers, timeout=10)
                                data = res.json()
                                if data.get("meta", {}).get("code") == 200 and data.get("data"):
                                    num_str = str(data["data"].get("no_plus_number", "")).replace("+", "")
                                    if not num_str: num_str = str(data["data"].get("national_number", ""))
                                    fetched_nums.append(num_str)
                                    stex_assigned_numbers[num_str] = chat_id 
                                    total_assigned_stats += 1
                                    break
                            except: continue
                if not fetched_nums:
                    if wait_msg_id: delete_message(chat_id, wait_msg_id)
                    send_message(chat_id, render_body_text("❌ Number out of stock!"), reply_markup=main_menu(chat_id))
                    del user_states[chat_id]
                    return
                save_db()
            else:
                for num_str, rw in stock_picked:
                    fetched_nums.append(num_str)
                    session_rewards[num_str] = rw
            kb = []
            flags_db = bot_settings.get("premium_flags", {})
            country_emoji_html = ""
            for num in fetched_nums:
                char_flag, iso = get_flag_and_code(num)
                display_num = f"+{num}" if not str(num).startswith("+") else str(num)
                flag_emoji_id = "5780471598922337683"
                for flag_code, flag_data in flags_db.items():
                    if iso == flag_data.get("iso"):
                        if "id" in flag_data: 
                            flag_emoji_id = flag_data["id"]
                            country_emoji_html = f'<tg-emoji emoji-id="{flag_emoji_id}">{flag_data["char"]}</tg-emoji>'
                        break
                if not country_emoji_html: country_emoji_html = char_flag
                kb.append([{"text": f"{display_num}", "icon_custom_emoji_id": flag_emoji_id, "copy_text": {"text": display_num}}])
            vtx_ext = "_vtx" if 'is_voltx_used' in locals() and is_voltx_used else ""
            zenex_ext = "_zenex" if 'is_zenex_used' in locals() and is_zenex_used else ""
            kb.append([{"text": "Change Number", "icon_custom_emoji_id": "5465368548702446780", "callback_data": f"c_n_s_{query}{vtx_ext}{zenex_ext}"}])
            c_btns = bot_settings["custom_messages"].get("search_number", {}).get("buttons", [])
            for c_b in c_btns: 
                b_copy = c_b.copy()
                kb.append([b_copy])
            kb.append([{"text": "OTP Group", "icon_custom_emoji_id": "5190447043545438788", "url": bot_settings["otp_link"]}])
            custom_star_html = f'<tg-emoji emoji-id="5305517382138112561">⭐️</tg-emoji>'
            text_numbers = render_body_text(build_number_card(country_emoji_html, None))
            if wait_msg_id:
                edit_message(chat_id, wait_msg_id, text_numbers, reply_markup={"inline_keyboard": kb})
                user_active_sessions[chat_id] = {"assigned_at": time.time(), "msg_id": wait_msg_id, "nums": fetched_nums, "rewards": session_rewards}
            else:
                msg_res = send_message(chat_id, text_numbers, reply_markup={"inline_keyboard": kb})
                if msg_res and "result" in msg_res:
                    user_active_sessions[chat_id] = {"assigned_at": time.time(), "msg_id": msg_res["result"]["message_id"], "nums": fetched_nums, "rewards": session_rewards}
            return
        elif state == "wait_for_withdraw_amount" and text:
            msg_id_to_edit = temp_data[chat_id].get("msg_id")
            try:
                amount = float(text.strip())
                bal = temp_data[chat_id]["balance"]
                min_w = bot_settings['min_withdraw']
                if amount < min_w:
                    if msg_id_to_edit: edit_message(chat_id, msg_id_to_edit, render_body_text(f"❌ Minimum withdrawal is ${min_w} USDT!\n💰 Balance: ${bal} USDT\n\n📝 Enter again:"), reply_markup=get_cancel_kb())
                    return
                if amount > bal:
                    if msg_id_to_edit: edit_message(chat_id, msg_id_to_edit, render_body_text(f"❌ You don't have enough balance!\n💰 Balance: ${bal} USDT\n\n📝 Enter again:"), reply_markup=get_cancel_kb())
                    return
                temp_data[chat_id]["amount"] = amount
                user_states[chat_id] = "wait_for_withdraw_number"
                if msg_id_to_edit:
                    edit_message(chat_id, msg_id_to_edit, render_body_text(f"✅ Amount: ${amount} USDT\n\n📱 Now send your <b>{temp_data[chat_id]['method']}</b> account number:"), reply_markup=get_cancel_kb())
            except ValueError:
                if msg_id_to_edit: edit_message(chat_id, msg_id_to_edit, render_body_text("❌ Invalid amount!\n\n📝 Please send a valid number:"), reply_markup=get_cancel_kb())
            return
        elif state == "wait_for_promo" and text:
            ok, res = redeem_promo(chat_id, text)
            user_states.pop(chat_id, None)
            temp_data.pop(chat_id, None)
            if ok:
                out = _card("🎟 PROMO REDEEMED") + ui_row("💰", "REWARD", f"<b>+${fmt_usd(res)} USDT</b>") + ui_note("Added to your balance.")
            else:
                why = {"invalid": "That code does not exist.", "used": "You already used this code.", "full": "This code has reached its usage limit."}.get(res, "Could not redeem the code.")
                out = _card("🎟 PROMO FAILED") + f"❌ <b>{why}</b>"
            send_message(chat_id, render_body_text(out), reply_markup={"inline_keyboard": [[{"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]]})
            return
        elif state == "wait_for_promo_new" and text:
            if not is_admin(chat_id):
                user_states.pop(chat_id, None)
                return
            mid = temp_data.get(chat_id, {}).get("msg_id")
            try:
                parts_p = text.split()
                code = re.sub(r'[^A-Z0-9]', '', parts_p[0].upper())[:20]
                amt = float(parts_p[1])
                mx = int(parts_p[2]) if len(parts_p) > 2 else 0
                assert code and amt > 0 and mx >= 0
            except Exception:
                send_message(chat_id, render_body_text("❌ Invalid format. Send: <code>CODE AMOUNT MAX_USES</code>"), reply_markup=get_cancel_kb())
                return
            bot_settings.setdefault("promos", {})[code] = {"amount": amt, "max_uses": mx, "used_by": [], "created": int(time.time())}
            save_db()
            delete_message(chat_id, msg["message_id"])
            user_states.pop(chat_id, None)
            temp_data.pop(chat_id, None)
            ptxt, pkb = build_promo_admin()
            if mid:
                edit_message(chat_id, mid, ptxt, reply_markup=pkb)
            else:
                send_message(chat_id, ptxt, reply_markup=pkb)
            return
        elif state == "wait_for_2fa_key" and text:
            msg_id_to_edit = temp_data.get(chat_id, {}).get("msg_id")
            delete_message(chat_id, msg.get("message_id"))
            if not msg_id_to_edit:
                send_message(chat_id, render_body_text("❌ Error: Message not found. Try again."))
                del user_states[chat_id]
                return
            try:
                secret = text.strip().replace(" ", "")
                totp = pyotp.TOTP(secret)
                code = totp.now()
                remaining_time = 30 - (int(time.time()) % 30)
                success_txt = txt_2fa_code(code, remaining_time)
                kb = [[{"text": f"Click to copy {code}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": code}}],
                      [{"text": "Refresh", "icon_custom_emoji_id": "5420155432272438703", "callback_data": f"ref_2fa_{secret}"},
                       {"text": "New Code", "icon_custom_emoji_id": "5352552689983067014", "callback_data": "gen_2fa"}],
                      [{"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]]
                edit_message(chat_id, msg_id_to_edit, render_body_text(success_txt), reply_markup={"inline_keyboard": kb})
                del user_states[chat_id]
                if chat_id in temp_data: del temp_data[chat_id]
            except Exception:
                error_txt = TXT_2FA_ASK_ERR
                cancel_kb = {"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "cancel_2fa"}]]}
                edit_message(chat_id, msg_id_to_edit, render_body_text(error_txt), reply_markup=cancel_kb)
            return
        elif state == "wait_for_withdraw_number":
            msg_id_to_edit = temp_data[chat_id].get("msg_id")
            method = temp_data[chat_id]["method"]
            amount = temp_data[chat_id]["amount"]
            number = text
            req_id = f"W_{str(uuid.uuid4())[:6].upper()}"
            first_name = msg.get("from", {}).get("first_name", "User")
            last_name = msg.get("from", {}).get("last_name", "")
            full_name = f"{first_name} {last_name}".strip()
            update_balance(chat_id, -amount)
            pending_withdrawals[req_id] = {"user_id": chat_id, "amount": amount, "method": method, "number": number, "full_name": full_name}
            if db:
                try:
                    db.collection('withdrawals').document(req_id).set({
                        "user_id": str(chat_id),
                        "amount": amount,
                        "method": method,
                        "status": "pending",
                        "timestamp": firestore.SERVER_TIMESTAMP
                    })
                except: pass
            
            print(f"🔍 WITHDRAW: w_group='{bot_settings.get('w_group')}' | req_id={req_id}")
            
            if bot_settings["w_group"]:
                safe_name = html.escape(full_name)
                safe_number = html.escape(str(number))
                safe_method = html.escape(str(method))
                
                admin_msg = txt_withdraw_admin("REQUEST", chat_id, full_name, amount, number, method, req_id)
                kb = {"inline_keyboard": [[
                    {"text": "APPROVE", "icon_custom_emoji_id": "5352694861990501856", "callback_data": f"wapp_{req_id}"},
                    {"text": "REJECT", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"wrej_{req_id}"}
                ]]}
                result = send_message(bot_settings["w_group"], admin_msg, reply_markup=kb)
                print(f"📤 Group send result: {result}")
            else:
                print(f"❌ SKIPPED! w_group empty!")
            
            kb = {"inline_keyboard": [[{"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]]}
            success_text = txt_withdraw_submitted(req_id, amount, method, number)
            if msg_id_to_edit:
                edit_message(chat_id, msg_id_to_edit, render_body_text(success_text), reply_markup=kb)
            else:
                send_message(chat_id, render_body_text(success_text), reply_markup=kb)
            del user_states[chat_id]
            del temp_data[chat_id]
            return
    if text.startswith("/start"):
        get_user(chat_id)
        if db:
            doc = db.collection('users').document(str(chat_id)).get()
            if doc.exists:
                u_data = doc.to_dict()
                if u_data.get("referred_by") and not u_data.get("ref_paid"):
                    inviter = u_data["referred_by"]
                    db.collection('users').document(str(chat_id)).update({"ref_paid": True})
                    reward = bot_settings.get("refer_reward", 0.002)
                    update_balance(inviter, reward)
                    db.collection('users').document(str(inviter)).update({"total_refers": firestore.Increment(1)})
                    ref_msg = (
                        f"{PEM['gift']} <b>New Referral !</b>\n"
                        f"------------------\n"
                        f"🔥 <b>You Received ${reward} USDT</b>\n"
                        f"------------------\n"
                        f"{PEM['user']} <b>From User ID:</b> <code>{chat_id}</code>"
                    )
                    send_message(inviter, render_body_text(ref_msg))
        c_msg = bot_settings["custom_messages"].get("start", {})
        txt = render_body_text(c_msg.get("text", f"{PEM['hi']} Welcome!"))
        kb = []
        for b in c_msg.get("buttons", []):
            b_copy = b.copy()
            kb.append([b_copy])
        if kb:
            send_message(chat_id, txt, reply_markup={"inline_keyboard": kb})
            send_message(chat_id, render_body_text(ui_head("MAIN MENU", PEM['gear']) + "<i>Choose an option below.</i>"), reply_markup=main_menu(chat_id))
        else:
            send_message(chat_id, txt, reply_markup=main_menu(chat_id))
    elif text == BTN_TRAFFIC:
        txt, markup = build_traffic_ui()
        send_message(chat_id, txt, reply_markup=markup)
    elif text == BTN_REFER:
        txt, kb = build_refer_page(chat_id)
        send_message(chat_id, txt, reply_markup=kb)
    elif text == BTN_ACCOUNT:
        txt, kb = build_account_page(chat_id)
        send_message(chat_id, txt, reply_markup=kb)
    elif text == BTN_LEADER:
        txt, kb = build_leaderboard(chat_id)
        send_message(chat_id, txt, reply_markup=kb)
    elif text == BTN_STATUS:
        txt, kb = build_my_status(chat_id)
        send_message(chat_id, txt, reply_markup=kb)
    elif text == BTN_ADMIN and is_admin(chat_id):
        send_message(chat_id, get_admin_text(), reply_markup=admin_panel_keyboard())
    elif text == BTN_GET:
        local_srvs = set([b["service"] for b in number_batches.values() if b["numbers"]])
        stex_srvs = set(bot_settings.get("stex_services", {}).keys())
        voltx_srvs = set(bot_settings.get("voltx_services", {}).keys())
        firstroot_srvs = set(bot_settings.get("firstroot_services", {}).keys())
        zenex_srvs = set(bot_settings.get("zenex_services", {}).keys())
        all_services = local_srvs.union(stex_srvs).union(voltx_srvs).union(firstroot_srvs).union(zenex_srvs)
        if not all_services:
            send_message(chat_id, render_body_text(f"{PEM['no']} No numbers or services available!"))
        else:
            c_msg = bot_settings["custom_messages"].get("get_number", {})
            txt = render_body_text(c_msg.get("text", f"{PEM['pin']} Select Service"))
            apps_db = bot_settings.get("premium_apps", {})
            kb = []
            temp_row = []
            for s in all_services:
                emoji_id = "5352694861990501856"
                for app_key, app_data in apps_db.items():
                    if s.upper() == app_key or s.upper() in app_key or app_key in s.upper():
                        if "id" in app_data:
                            emoji_id = app_data["id"]
                            break
                temp_row.append({"text": f"{s}", "icon_custom_emoji_id": emoji_id, "callback_data": f"g_s_{s}"})
                if len(temp_row) == 2:
                    kb.append(temp_row)
                    temp_row = []
            if temp_row:
                kb.append(temp_row)
            for b in c_msg.get("buttons", []): 
                b_copy = b.copy()
                kb.append([b_copy])
            kb.append([{"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}])
            send_message(chat_id, txt, reply_markup={"inline_keyboard": kb})
    elif text == BTN_SEARCH:
        user_states[chat_id] = "wait_for_search"
        c_msg = bot_settings["custom_messages"].get("search_number", {})
        txt = render_body_text(c_msg.get("text", f"{PEM['num']} Search Number"))
        kb = [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "cancel_state"}]]
        for b in c_msg.get("buttons", []): 
            b_copy = b.copy()
            kb.append([b_copy])
        send_message(chat_id, txt, reply_markup={"inline_keyboard": kb})
    elif text == BTN_2FA:
        txt = TXT_2FA_HOME
        kb = [[{"text": "Generate 2fa code", "icon_custom_emoji_id": "5353022963132174959", "callback_data": "gen_2fa"}],
              [{"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]]
        send_message(chat_id, render_body_text(txt), reply_markup={"inline_keyboard": kb})
    elif text == BTN_SUPPORT:
        c_msg = bot_settings["custom_messages"].get("support", {})
        txt = render_body_text(c_msg.get("text", f"{PEM['msg']} Support"))
        if not txt.strip(): txt = render_body_text(f"{PEM['msg']} Support")
        kb = []
        for b in c_msg.get("buttons", []):
            b_copy = b.copy()
            kb.append([b_copy])
        sup_link = bot_settings.get("support_link", "")
        if sup_link:
            kb.insert(0, [{"text": "Contact Support", "icon_custom_emoji_id": "5337302974806922068", "url": sup_link}])
        kb.append([{"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}])
        send_message(chat_id, txt, reply_markup={"inline_keyboard": kb} if kb else None)
    elif text == BTN_DAILY:
        d_txt, d_kb = build_daily_page(chat_id)
        send_message(chat_id, d_txt, reply_markup=d_kb)
    elif text == BTN_PROMO:
        user_states[chat_id] = "wait_for_promo"
        temp_data[chat_id] = {}
        send_message(chat_id, render_body_text(promo_prompt_text()), reply_markup=get_cancel_kb())
    elif text == BTN_HELP:
        h_txt, h_kb = build_help_page("home")
        send_message(chat_id, h_txt, reply_markup=h_kb)
    elif text == "/eduras" or text == "/eduras@YOUR_BOT_USERNAME":
        if is_admin(chat_id):
            send_message(chat_id, render_body_text("🔐 <b>EDURAS SYSTEM</b>"), reply_markup=eduras_menu_keyboard())
        else:
            send_message(chat_id, render_body_text("❌ Access denied."))
        return

def _stamp():
    return datetime.now().strftime("%I:%M %p")

# ==========================================
# ⚙️ ADMIN-CONTROLLED SETTINGS
# ==========================================
def number_active_seconds():
    try:
        return max(5, int(bot_settings.get("number_active_seconds", 60)))
    except Exception:
        return 60

def live_report_interval():
    try:
        return max(1, int(bot_settings.get("live_report_minutes", 10)))
    except Exception:
        return 10

def traffic_window_seconds():
    return max(600, live_report_interval() * 60)

# ==========================================
# ⏱ NUMBER WINDOW + OTP ROUTING
# ==========================================
def _clean_num(n):
    return str(n).replace("+", "").replace(" ", "").replace("-", "").strip()

def _same_number(a, b):
    ca, cb = _clean_num(a), _clean_num(b)
    if ca == cb:
        return True
    if len(ca) >= 8 and len(cb) >= 8:
        return ca.endswith(cb[-8:]) or cb.endswith(ca[-8:])
    return False

def _session_alive(s, now=None):
    now = now or time.time()
    return now - s.get("assigned_at", 0) <= _life_of(s)

def routing_sessions():
    """সক্রিয় সময়সীমার ভেতরের নাম্বারগুলোর ইউজার-ম্যাপ। ওটিপি রাউটিং এখান থেকেই হয়।"""
    now = time.time()
    entries = list(user_active_sessions.items())
    for uid, gl in list(grace_sessions.items()):
        for g in list(gl):
            entries.append((uid, g))
    out = {}
    for uid, s in entries:
        if not _session_alive(s, now):
            continue
        bucket = out.setdefault(uid, {"nums": [], "rewards": {}})
        bucket["nums"].extend(s.get("nums", []))
        bucket["rewards"].update(s.get("rewards") or {})
    return out

def number_is_active(uid, num):
    rs = routing_sessions().get(uid)
    if not rs:
        return False
    return any(_same_number(a, num) for a in rs["nums"])

def _unmap_session_numbers(s):
    removed = False
    for n in s.get("nums", []):
        k = _clean_num(n)
        for mp in (stex_assigned_numbers, voltx_assigned_numbers):
            if k in mp:
                del mp[k]
                removed = True
    return removed

def number_window_sweeper():
    """প্রতি সেকেন্ডে চেক: সময়সীমা পেরোনো নাম্বারের ফলব্যাক ম্যাপিং ও গ্রেস সেশন সরায়।"""
    while True:
        try:
            now = time.time()
            changed = False
            for uid, s in list(user_active_sessions.items()):
                if not _session_alive(s, now):
                    changed = _unmap_session_numbers(s) or changed
            for uid, gl in list(grace_sessions.items()):
                keep = []
                for g in gl:
                    if _session_alive(g, now):
                        keep.append(g)
                    else:
                        changed = _unmap_session_numbers(g) or changed
                if keep:
                    grace_sessions[uid] = keep
                else:
                    grace_sessions.pop(uid, None)
            if changed:
                save_db()
        except Exception:
            pass
        time.sleep(1)

def expire_previous_number(chat_id):
    """নতুন নাম্বার নিলে আগের নাম্বার সময়সীমা পর্যন্ত গ্রেস পিরিয়ডে থাকবে।"""
    _bg_pool.submit(_prefetch_user, chat_id)
    prev = user_active_sessions.pop(chat_id, None)
    if not prev:
        return
    grace_sessions.setdefault(chat_id, []).append(prev)
    if prev.get("msg_id"):
        delete_message(chat_id, prev["msg_id"])

# ==========================================
# 📡 MY STATUS
# ==========================================
def build_my_status(chat_id):
    now = time.time()
    secs = number_active_seconds()
    sessions = []
    if chat_id in user_active_sessions:
        sessions.append(user_active_sessions[chat_id])
    sessions.extend(grace_sessions.get(chat_id, []))
    rows = {}
    for s in sessions:
        if s.get("hidden"):          # bank sessions are active but never listed here
            continue
        left = int(secs - (now - s.get("assigned_at", 0)))
        if left <= 0:
            continue
        for n in s.get("nums", []):
            key = _clean_num(n)
            if key not in rows or rows[key] < left:
                rows[key] = left
    if rows:
        body = "<blockquote>" + "\n".join(
            f"{PEM['phone']} <code>+{k}</code>  ›  ⏳ <b>{left}s</b>  🟢" for k, left in rows.items()
        ) + "</blockquote>"
    else:
        body = f"<blockquote>🔴 <i>No active numbers right now.</i>\nTap <b>{BTN_GET}</b> to start receiving OTPs.</blockquote>"
    txt = (
        _card("📡 MY STATUS")
        + ui_row("🟢", "ACTIVE NUMBERS", f"<b>{len(rows)}</b>")
        + ui_row("⏳", "NUMBER LIFE", f"<b>{secs}s</b>")
        + body + "\n"
        + ui_note("OTPs arriving inside the window reach you, even after you change the number.")
    )
    kb = {"inline_keyboard": [[
        {"text": "Refresh", "icon_custom_emoji_id": "5465368548702446780", "callback_data": "my_status"},
        {"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}
    ]]}
    return render_body_text(txt), kb


# ==========================================
# 👤 ACCOUNT / 💸 WITHDRAW / 🎁 REFER / 🧾 HISTORY
# ==========================================
def build_account_page(chat_id):
    u = get_user(chat_id)
    total = int(u.get("total_otps", 0) or 0)
    rk = rank_info(total)
    today_otps = u.get("otp_today", 0) if u.get("otp_day") == _today() else 0
    if rk["next"]:
        prog = f"{ui_bar(rk['frac'])} <b>{int(rk['frac'] * 100)}%</b>\n<i>{rk['left']} more OTPs to reach {rk['next'].title()}</i>"
    else:
        prog = f"{ui_bar(1)} <b>MAX</b>\n<i>You are at the top rank.</i>"
    txt = (
        _card("👤 MY ACCOUNT")
        + f"<blockquote>{rk['ico']} <b>RANK</b>  ›  <b>{rk['name']}</b>\n{prog}</blockquote>\n"
        + ui_row("💰", "BALANCE", f"<b>${fmt_usd(u.get('balance', 0.0))} USDT</b>")
        + ui_row("🔐", "TOTAL OTPS", f"<b>{total}</b>")
        + ui_row("📅", "TODAY", f"<b>{today_otps}</b>")
        + ui_row("🫂", "REFERRALS", f"<b>{u.get('total_refers', 0)}</b>")
        + ui_row("🏦", "MIN WITHDRAW", f"<b>${fmt_usd(bot_settings.get('min_withdraw', 0))} USDT</b>")
        + ui_note("Choose an option below.")
    )
    kb = {"inline_keyboard": [
        [{"text": "Withdraw", "icon_custom_emoji_id": "6190336264940559752", "callback_data": "acc_withdraw"},
         {"text": "History", "icon_custom_emoji_id": "5192739271886282680", "callback_data": "acc_history"}],
        [{"text": "Refer & Earn", "icon_custom_emoji_id": "5420145051336485498", "callback_data": "acc_refer"}],
        [{"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]
    ]}
    return render_body_text(txt), kb


def build_withdraw_page(chat_id):
    u = get_user(chat_id)
    bal = u.get("balance", 0.0)
    min_w = bot_settings.get("min_withdraw", 0)
    back_row = [
        {"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "acc_back"},
        {"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}
    ]
    if not bot_settings.get("withdraw_on", True):
        txt = _card("💸 WITHDRAW") + "🔴 <b>WITHDRAWALS ARE PAUSED</b>\n" + ui_note("Please check back later.")
        return render_body_text(txt), {"inline_keyboard": [back_row]}
    if bal >= min_w:
        status = "🟢 <b>READY TO WITHDRAW</b>"
    else:
        status = f"🟠 <b>NEED ${fmt_usd(round(min_w - bal, 6))} MORE</b>"
    frac = (bal / min_w) if min_w else 1
    txt = (
        _card("💸 WITHDRAW")
        + ui_row("💰", "BALANCE", f"<b>${fmt_usd(bal)} USDT</b>")
        + ui_row("🏦", "MINIMUM", f"<b>${fmt_usd(min_w)} USDT</b>")
        + f"<blockquote>{ui_bar(frac)} <b>{int(min(1, frac) * 100)}%</b>\n{status}</blockquote>\n"
        + ui_note("Select a payment method below to continue.")
    )
    kb = []
    for m in bot_settings.get("w_methods", []):
        name = m.strip()
        kb.append([{"text": name, "icon_custom_emoji_id": "5190899075968441286", "callback_data": f"sel_wm_{name}"}])
    kb.append(back_row)
    return render_body_text(txt), {"inline_keyboard": kb}


def build_refer_page(chat_id):
    u = get_user(chat_id)
    ref_link = f"https://t.me/{BOT_USERNAME}?start={chat_id}"
    txt = (
        _card("🎁 REFER &amp; EARN")
        + f"{PEM['link']} <b>YOUR LINK</b>\n<code>{ref_link}</code>\n\n"
        + ui_row("👥", "TOTAL REFERS", f"<b>{u.get('total_refers', 0)}</b>")
        + ui_row("💵", "PER REFER", f"<b>${fmt_usd(bot_settings.get('refer_reward', 0.002))} USDT</b>")
        + ui_note("Share your link. You earn when a new user joins and completes the channel check.")
    )
    share_url = "https://t.me/share/url?url=" + ref_link
    kb = {"inline_keyboard": [
        [{"text": "Copy Link", "icon_custom_emoji_id": "5192739271886282680", "copy_text": {"text": ref_link}},
         {"text": "Share", "icon_custom_emoji_id": "5420517437885943844", "url": share_url}],
        [{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "acc_back"},
         {"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]
    ]}
    return render_body_text(txt), kb


def build_history_page(chat_id):
    rows = []
    if db:
        try:
            for d in db.collection('withdrawals').where('user_id', '==', str(chat_id)).limit(60).stream():
                x = d.to_dict() or {}
                x["_id"] = d.id
                rows.append(x)
        except Exception as e:
            print(f"❌ history error: {e}")

    def _ts(r):
        t = r.get("timestamp")
        try:
            return t.timestamp()
        except Exception:
            return time.time()

    rows.sort(key=_ts, reverse=True)
    icons = {"pending": "🟠", "approved": "🟢", "rejected": "🔴"}
    if rows:
        lines = []
        for r in rows[:8]:
            st = str(r.get("status", "pending")).lower()
            try:
                when = datetime.fromtimestamp(_ts(r), _tz(_td(hours=6))).strftime("%d %b · %I:%M %p")
            except Exception:
                when = "—"
            lines.append(
                f"{icons.get(st, '⚪')} <b>${fmt_usd(r.get('amount', 0))}</b> · {html.escape(str(r.get('method', '-')))} · <b>{st.upper()}</b>\n"
                f"     <i>{when} · {r['_id']}</i>"
            )
        body = "<blockquote>" + "\n".join(lines) + "</blockquote>\n"
        paid = sum(float(r.get("amount", 0) or 0) for r in rows if str(r.get("status")) == "approved")
        head = ui_row("🟢", "TOTAL PAID", f"<b>${fmt_usd(paid)} USDT</b>") + ui_row("🧾", "REQUESTS", f"<b>{len(rows)}</b>")
    else:
        body = "<blockquote>📭 <i>No withdrawal requests yet.</i></blockquote>\n"
        head = ""
    txt = _card("🧾 WITHDRAW HISTORY") + head + body + ui_note("Showing your latest 8 requests.")
    kb = {"inline_keyboard": [[
        {"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "acc_back"},
        {"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}
    ]]}
    return render_body_text(txt), kb


# ==========================================
# 🎁 DAILY BONUS (streak system)
# ==========================================
_daily_lock = threading.Lock()


def _yesterday():
    return (datetime.now(_tz(_td(hours=6))) - _td(days=1)).strftime("%Y-%m-%d")


def daily_reward_for(streak):
    base = float(bot_settings.get("daily_bonus_base", 0.001))
    step = float(bot_settings.get("daily_bonus_step", 0.0005))
    cap = max(1, int(bot_settings.get("daily_bonus_cap", 7)))
    return round(base + step * (min(max(1, streak), cap) - 1), 6)


def claim_daily(uid):
    """returns (ok, reward, streak)"""
    with _daily_lock:
        u = get_user(uid)
        today = _today()
        last = u.get("daily_last")
        cur = int(u.get("daily_streak", 0) or 0)
        if last == today:
            return False, 0.0, cur
        streak = cur + 1 if last == _yesterday() else 1
        reward = daily_reward_for(streak)
        u["daily_last"] = today
        u["daily_streak"] = streak
        update_balance(uid, reward)
        if db:
            def _fs():
                try:
                    db.collection('users').document(str(uid)).set(
                        {"daily_last": today, "daily_streak": streak}, merge=True)
                except Exception:
                    pass
            _bg_pool.submit(_fs)
        return True, reward, streak


def build_daily_page(chat_id, flash=None):
    u = get_user(chat_id)
    if not bot_settings.get("daily_bonus_on", True):
        txt = _card("🎁 DAILY BONUS") + "🔴 <b>DAILY BONUS IS PAUSED</b>\n" + ui_note("Please check back later.")
        return render_body_text(txt), {"inline_keyboard": [[
            {"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]]}
    today = _today()
    last = u.get("daily_last")
    cur = int(u.get("daily_streak", 0) or 0)
    claimed = (last == today)
    if not claimed and last != _yesterday():
        cur = 0
    nxt_streak = cur + 1
    cap = max(1, int(bot_settings.get("daily_bonus_cap", 7)))
    week = "".join("🟢" if i < min(cur, cap) else "⚪" for i in range(cap))
    status = "✅ <b>CLAIMED TODAY</b>" if claimed else "🎁 <b>READY TO CLAIM</b>"
    txt = (
        _card("🎁 DAILY BONUS")
        + (f"{flash}\n" if flash else "")
        + f"<blockquote>{status}\n{week}</blockquote>\n"
        + ui_row("🔥", "CURRENT STREAK", f"<b>{cur} days</b>")
        + ui_row("💵", "TODAY'S REWARD" if not claimed else "NEXT REWARD", f"<b>${fmt_usd(daily_reward_for(nxt_streak))} USDT</b>")
        + ui_row("🏆", "MAX REWARD", f"<b>${fmt_usd(daily_reward_for(cap))} USDT</b> at day {cap}")
        + ui_note("Come back every day. Miss a day and the streak restarts.")
    )
    kb = []
    if not claimed:
        kb.append([{"text": "Claim Bonus", "icon_custom_emoji_id": "5420396762189831222", "callback_data": "daily_claim"}])
    kb.append([{"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}])
    return render_body_text(txt), {"inline_keyboard": kb}


# ==========================================
# 🎟 PROMO CODES
# ==========================================
_promo_lock = threading.Lock()


def redeem_promo(uid, code):
    """returns (ok, reason_or_amount)"""
    code = re.sub(r'[^A-Z0-9]', '', str(code).upper())
    with _promo_lock:
        promos = bot_settings.setdefault("promos", {})
        p = promos.get(code)
        if not p:
            return False, "invalid"
        used = p.setdefault("used_by", [])
        if str(uid) in used:
            return False, "used"
        mx = int(p.get("max_uses", 0) or 0)
        if mx and len(used) >= mx:
            return False, "full"
        used.append(str(uid))
        amt = float(p.get("amount", 0))
        update_balance(uid, amt)
        save_db()
        return True, amt


def promo_prompt_text():
    return (
        _card("🎟 PROMO CODE")
        + "📝 <b>SEND YOUR CODE</b>\n"
        + ui_note("Type the promo code exactly as you received it.")
    )


def build_promo_admin():
    promos = bot_settings.get("promos", {})
    if promos:
        lines = []
        for code, p in promos.items():
            mx = int(p.get("max_uses", 0) or 0)
            lines.append(f"🎟 <code>{code}</code> › <b>${fmt_usd(p.get('amount', 0))}</b> · {len(p.get('used_by', []))}/{mx if mx else '∞'} used")
        body = "<blockquote>" + "\n".join(lines) + "</blockquote>\n"
    else:
        body = "<blockquote>📭 <i>No promo codes yet.</i></blockquote>\n"
    txt = _card("🎟 PROMO CODES") + body + ui_note("Create a code, or delete one below.")
    kb = []
    for code in promos.keys():
        kb.append([{"text": f"Delete: {code}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"promo_del_{code}"}])
    kb.append([{"text": "Create Promo", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "promo_new"}])
    kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "back_to_admin"}])
    return render_body_text(txt), {"inline_keyboard": kb}


# ==========================================
# ❔ HELP CENTER
# ==========================================
HELP_PAGES = {
    "start": ("🚀 GETTING STARTED",
              "1️⃣ Tap <b>GET NUMBER</b> and pick a service.\n2️⃣ Choose a country.\n3️⃣ Tap the number to copy it and use it in the app.\n4️⃣ Your OTP is delivered here within seconds."),
    "otp": ("🔐 RECEIVING OTPS",
            "• A number stays active for a limited time after you receive it. Check <b>MY STATUS</b> for the timer.\n• No code yet? Tap <b>Change Number</b> and try a fresh one.\n• Each OTP you receive adds a reward to your balance."),
    "pay": ("💸 PAYMENTS",
            "• Rewards are added to your balance automatically.\n• Open <b>ACCOUNT</b> → <b>Withdraw</b>, choose a method and send your account number.\n• Track every request from <b>History</b>."),
    "earn": ("🏆 EARN MORE",
             "• <b>DAILY BONUS</b> grows with your streak.\n• <b>REFER</b> friends for a bonus per join.\n• Redeem a <b>PROMO CODE</b> for instant balance.\n• Collect OTPs to climb from Rookie to Legend."),
}


def build_help_page(topic="home"):
    if topic in HELP_PAGES:
        title, body = HELP_PAGES[topic]
        txt = _card(title) + f"<blockquote>{body}</blockquote>\n" + ui_note("Need more help? Open Support from the menu.")
        kb = {"inline_keyboard": [[
            {"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "help_home"},
            {"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]]}
    else:
        txt = (_card("❔ HELP CENTER")
               + "<blockquote>Pick a topic and learn how everything works in under a minute.</blockquote>\n"
               + ui_note("Tap a topic below."))
        kb = {"inline_keyboard": [
            [{"text": "Getting Started", "icon_custom_emoji_id": "5352597830089347330", "callback_data": "help_start"},
             {"text": "Receiving OTPs", "icon_custom_emoji_id": "5353022963132174959", "callback_data": "help_otp"}],
            [{"text": "Payments", "icon_custom_emoji_id": "5445221832074483553", "callback_data": "help_pay"},
             {"text": "Earn More", "icon_custom_emoji_id": "5352552689983067014", "callback_data": "help_earn"}],
            [{"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]]}
    return render_body_text(txt), kb


# ==========================================
# 🧩 SHARED NOTICES
# ==========================================
def ref_notice_text(reward, from_uid):
    return (
        f"{PEM['gift']} <b>NEW REFERRAL</b>\n{UI_LINE}\n"
        + ui_row("🔥", "REWARD", f"<b>+${fmt_usd(reward)} USDT</b>")
        + ui_row(PEM['user'], "FROM USER", f"<code>{from_uid}</code>")
    )


def ban_text():
    return _card("🚫 ACCESS BLOCKED") + "You are banned from using this bot.\n" + ui_note("If you think this is a mistake, please contact support.")


def maintenance_text():
    return _card("🛠 MAINTENANCE") + "We are upgrading the system right now.\n" + ui_note("The bot will be back shortly. Thank you for your patience.")


TXT_2FA_HOME = (
    f"<b>◈ 🔐 2FA ONLINE</b>\n{UI_LINE}\n"
    "<blockquote>Generate your 2FA security code instantly using your secret key.</blockquote>\n"
    f"{UI_LINE}\n<i>Your key is never stored.</i>"
)
TXT_2FA_ASK = f"<b>◈ 🔑 ENTER 2FA KEY</b>\n{UI_LINE}\n📝 <b>SEND YOUR SECRET KEY</b>"
TXT_2FA_ASK_ERR = TXT_2FA_ASK + "\n❌ <b>INVALID KEY, TRY AGAIN</b>"


def txt_2fa_code(code, remaining):
    return (
        f"<b>◈ 🔐 2FA CODE</b>\n{UI_LINE}\n"
        + ui_row("🔐", "CODE", f"<code>{code}</code>")
        + ui_row("🕓", "EXPIRES IN", f"<b>{remaining}s</b>")
        + f"{UI_LINE}\n<i>Tap Refresh after it expires.</i>"
    )


def build_number_card(flag_html, service):
    # kept short on purpose: Telegram makes the buttons as wide as the message bubble
    return f"{flag_html} <b>NEW NUMBER</b>"


def txt_withdraw_submitted(req_id, amount, method, number):
    return (
        _card("✅ REQUEST SUBMITTED")
        + ui_row("🧾", "REQ ID", f"<code>{req_id}</code>")
        + ui_row("💰", "AMOUNT", f"<b>${fmt_usd(amount)} USDT</b>")
        + ui_row("🏦", "METHOD", f"<b>{html.escape(str(method))}</b>")
        + ui_row("📱", "NUMBER", f"<code>{html.escape(str(number))}</code>")
        + ui_note("Our team will review it shortly. Track it from Account → History.")
    )


def txt_withdraw_admin(status, chat_id, full_name, amount, number, method, req_id):
    return (
        _card(f"🎙 WITHDRAWAL {status}")
        + ui_row("👤", "USER", f"<a href='tg://user?id={chat_id}'>{html.escape(str(full_name))}</a>")
        + ui_row("💳", "AMOUNT", f"<b>${fmt_usd(amount)} USDT</b>")
        + ui_row("🍏", "NUMBER", f"<code>{html.escape(str(number))}</code>")
        + ui_row("🏦", "METHOD", f"<b>{html.escape(str(method))}</b>")
        + ui_row("🧾", "REQ ID", f"<code>{req_id}</code>")
    )


# ==========================================
# 🛡 RANK-UP NOTICE
# ==========================================
def rank_up_notice(uid, new_total):
    rk = rank_info(new_total)
    txt = (
        _card("🏅 RANK UP")
        + f"<blockquote>{rk['ico']} <b>YOU ARE NOW {rk['name']}</b></blockquote>\n"
        + ui_note("Keep collecting OTPs to reach the next rank.")
    )
    send_message(uid, render_body_text(txt))



def dxa_panel_text():
    on = lambda v: "🟢 <b>ON</b>" if v else "🔴 <b>OFF</b>"
    return (
        _card("🕹 LIVE CONTROL PANEL")
        + ui_row("💸", "WITHDRAW", on(bot_settings.get("withdraw_on", True)))
        + ui_row("📊", "LIVE REPORT", on(bot_settings.get("live_report_on", True)))
        + ui_row("🛠", "MAINTENANCE", on(bot_settings.get("maintenance_on", False)))
        + ui_note("Tap a setting below to change it.")
    )

# ==========================================
# 🏆 OTP LEADERBOARD
# ==========================================
from datetime import timezone as _tz, timedelta as _td

def display_name(d, uid):
    """Leaderboard e username ba ID kono bhabei dekhabe na. Sudhu first name, na thakle random label."""
    if not isinstance(d, dict):
        d = {}
    fn = str(d.get("first_name") or "").strip()
    if fn:
        return fn[:20]
    import hashlib
    tag = hashlib.sha256(str(uid).encode()).hexdigest()[:4].upper()
    return "Member " + tag

identity_cache = {}

def sync_user_identity(frm):
    """ইউজার বটে মেসেজ দিলে 'started' ফ্ল্যাগ সেট হয়। শুধু এরাই লিডারবোর্ড ও ওটিপি কাউন্টে থাকে।"""
    uid = frm.get("id")
    if not uid or not db:
        return
    ident = (frm.get("username") or "", frm.get("first_name") or "")
    if identity_cache.get(uid) == ident:
        return
    identity_cache[uid] = ident
    try:
        db.collection("users").document(str(uid)).set(
            {"username": ident[0], "first_name": ident[1], "started": True}, merge=True)
    except Exception:
        pass
    u = user_cache.get(uid)
    if u is not None:
        u.update(username=ident[0], first_name=ident[1], started=True)

def _today():
    return datetime.now(_tz(_td(hours=6))).strftime("%Y-%m-%d")

def _eligible(d):
    return bool(d.get("started")) and not d.get("banned")

def lb_refresh_hours():
    try:
        return max(1, int(bot_settings.get("lb_hours", 24)))
    except Exception:
        return 24

# LB_VER: display_name bodlanor por bump. Purono snapshot (@username sahito) ar use hobe na, notun kore banano hobe.
LB_VER = 2
LB_SNAP = {"ts": 0.0, "rows": [], "loaded": False}
LB_TODAY = {"ts": 0.0, "rows": []}

def get_life_rows():
    """লাইফটাইম বোর্ড: প্রতি N ঘণ্টায় (অ্যাডমিন সেটিং, ডিফল্ট 24) একবার রিফ্রেশ হয়।"""
    now = time.time()
    if not LB_SNAP["loaded"] and db:
        LB_SNAP["loaded"] = True
        try:
            doc = db.collection("settings").document("leaderboard").get()
            if doc.exists:
                data = doc.to_dict() or {}
                LB_SNAP["ts"] = float(data.get("ts", 0))
                LB_SNAP["rows"] = data.get("rows", []) if data.get("v") == LB_VER else []
        except Exception as e:
            print(f"❌ leaderboard load error: {e}")
    if LB_SNAP["rows"] and now - LB_SNAP["ts"] < lb_refresh_hours() * 3600:
        return LB_SNAP["rows"]
    rows = []
    if db:
        try:
            q = db.collection("users").order_by("total_otps", direction="DESCENDING").limit(400).stream()
            for d in q:
                x = d.to_dict() or {}
                otps = int(x.get("total_otps", 0) or 0)
                if otps <= 0 or not _eligible(x):
                    continue
                rows.append({"uid": d.id, "name": display_name(x, d.id), "otps": otps})
                if len(rows) >= LB_BOARD_TOP:
                    break
        except Exception as e:
            print(f"❌ leaderboard error: {e}")
    if rows:
        LB_SNAP["ts"] = now
        LB_SNAP["rows"] = rows
        if db:
            try:
                db.collection("settings").document("leaderboard").set({"ts": now, "rows": rows, "v": LB_VER})
            except Exception:
                pass
    return LB_SNAP["rows"]

def get_today_rows():
    now = time.time()
    if LB_TODAY["ts"] and now - LB_TODAY["ts"] < 30:
        return LB_TODAY["rows"]
    today = _today()
    rows = []
    if db:
        try:
            q = db.collection("users").order_by("otp_today", direction="DESCENDING").limit(400).stream()
            for d in q:
                x = d.to_dict() or {}
                n = int(x.get("otp_today", 0) or 0)
                if x.get("otp_day") != today or n <= 0 or not _eligible(x):
                    continue
                rows.append({"uid": d.id, "name": display_name(x, d.id), "otps": n})
                if len(rows) >= LB_BOARD_TOP:
                    break
        except Exception as e:
            print(f"❌ today leaderboard error: {e}")
    LB_TODAY["ts"] = now
    LB_TODAY["rows"] = rows
    return rows

def _fmt_eta(sec):
    if sec <= 0:
        return "a moment"
    return f"{sec // 3600}h {(sec % 3600) // 60}m"

# 🏷️ LEADERBOARD NAME (sob sময় fresh, snapshot er purono naam use hobe na)
LB_NAME_CACHE = {}   # uid -> (name, ts)

def _lb_fresh_name(uid):
    now = time.time()
    c = LB_NAME_CACHE.get(uid)
    if c and now - c[1] < 600:
        return c[0]
    name = None
    if db:
        try:
            x = db.collection("users").document(str(uid)).get().to_dict() or {}
            name = display_name(x, uid)
        except Exception:
            name = None
    if not name:
        name = display_name({}, uid)
    LB_NAME_CACHE[uid] = (name, now)
    return name

def build_leaderboard(chat_id, mode="life"):
    me = get_user(chat_id)
    today = _today()
    if mode == "today":
        rows = get_today_rows()
        my_otps = int(me.get("otp_today", 0) or 0) if me.get("otp_day") == today else 0
        title = "🔥 TODAY'S LEADERBOARD"
        sub = "OTPs received today · resets at midnight (BD time)"
        foot = f"🕐 Updated {_stamp()}"
        empty = "<i>No OTPs received today yet. Be the first!</i>"
    else:
        rows = get_life_rows()
        my_otps = int(me.get("total_otps", 0) or 0)
        hrs = lb_refresh_hours()
        nxt = int(LB_SNAP["ts"] + hrs * 3600 - time.time())
        title = "🏆 LIFETIME LEADERBOARD"
        sub = f"Ranked by total OTPs · refreshes every {hrs}h"
        foot = f"🕐 Next refresh in {_fmt_eta(nxt)}"
        empty = "<i>No OTP records yet. Be the first on the board!</i>"
    rows = [dict(r, name=_lb_fresh_name(r["uid"])) for r in rows]
    my_rank = next((i + 1 for i, r in enumerate(rows) if r["uid"] == str(chat_id)), None)
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    if not rows:
        board = f"<blockquote>{empty}</blockquote>"
    else:
        top5 = [f"{medals.get(i, '#' + str(i))} <b>{html.escape(r['name'])}</b>  ›  <b>{r['otps']}</b>"
                for i, r in enumerate(rows[:5], start=1)]
        rest = [f"<b>#{i}</b> {html.escape(r['name'])}  ›  {r['otps']}"
                for i, r in enumerate(rows[5:10], start=6)]
        board = "<blockquote>" + "\n".join(top5) + "</blockquote>"
        if rest:
            board += "\n<blockquote>" + "\n".join(rest) + "</blockquote>"
    rk = rank_info(me.get("total_otps", 0))
    if my_rank:
        pos = f"Rank <b>#{my_rank}</b> of top {LB_BOARD_TOP}  ›  <b>{my_otps}</b> OTPs"
    elif my_otps > 0:
        pos = f"<b>Outside top {LB_BOARD_TOP}</b>  ›  {my_otps} OTPs"
    else:
        pos = "No OTPs yet · start receiving to enter the board"
    txt = (
        _card(title)
        + f"<i>{sub}</i>\n"
        + board + "\n"
        + f"📍 <b>YOUR POSITION</b>\n{pos}\n"
        + ui_row(rk["ico"], "YOUR RANK", f"<b>{rk['name']}</b>")
        + f"{UI_LINE}\n{foot}"
    )
    life_lbl = ("✅ " if mode != "today" else "") + "Lifetime"
    today_lbl = ("✅ " if mode == "today" else "") + "Today"
    kb = {"inline_keyboard": [
        [{"text": life_lbl, "icon_custom_emoji_id": "5352877703043258544", "callback_data": "lb_life",
          "style": "success" if mode != "today" else "primary"},
         {"text": today_lbl, "icon_custom_emoji_id": "5352597830089347330", "callback_data": "lb_today",
          "style": "success" if mode == "today" else "primary"}],
        [{"text": "Refresh", "icon_custom_emoji_id": "5465368548702446780",
          "callback_data": "lb_today" if mode == "today" else "lb_life"},
         {"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]
    ]}
    return render_body_text(txt), kb


# ==========================================
# 🧾 OTP COUNTS (only for users who started the bot)
# ==========================================
def inbox_footer(uid):
    try:
        total = int(get_user(uid).get("total_otps", 0) or 0) + 1
    except Exception:
        total = 0
    return f"\n{UI_LINE}\n📊 <b>TOTAL OTPS</b>  ›  <code>{total}</code>"

def bump_otp_count(uid):
    u = get_user(uid)
    if not u.get("started"):
        return
    today = _today()
    _old_total = int(u.get("total_otps", 0) or 0)
    u["total_otps"] = _old_total + 1
    if rank_index(_old_total + 1) > rank_index(_old_total):
        _bg_pool.submit(rank_up_notice, uid, _old_total + 1)
    if u.get("otp_day") == today:
        u["otp_today"] = int(u.get("otp_today", 0) or 0) + 1
        upd = {"total_otps": firestore.Increment(1), "otp_today": firestore.Increment(1)}
    else:
        u["otp_day"] = today
        u["otp_today"] = 1
        upd = {"total_otps": firestore.Increment(1), "otp_day": today, "otp_today": 1}
    if db:
        def _fs_upd():
            try:
                db.collection("users").document(str(uid)).update(upd)
            except Exception:
                pass
        _bg_pool.submit(_fs_upd)


# ==========================================
# ⚡ TRAFFIC — RECORDING, REPORTS, LIVE PUSH
# ==========================================
def _range_label_for(num):
    """Range name the number was uploaded under. Rebuilt from stock if the map is empty (e.g. after restart)."""
    key = _sc(num)
    if key not in range_label_map and number_batches:
        for b in list(number_batches.values()):
            lbl = b.get("country")
            for n_obj in b.get("numbers", []):
                range_label_map.setdefault(_sc(n_obj["num"]), lbl)
    return range_label_map.get(key)


def record_traffic(num, msg_text, service_name=None):
    """প্রতিটা গ্রুপে যাওয়া ওটিপি এখানে রেকর্ড হয়; লাইভ ট্রাফিক শুধু এই ডাটা থেকে তৈরি হয়।"""
    try:
        detected = detect_service(msg_text) if msg_text else None
        srv = detected or service_name or "***"
        app_full_name, _ = get_service_info_html(srv, msg_text or "")
        _, iso = get_flag_and_code(num)
        recent_traffic.append({"service": app_full_name, "iso": iso, "time": time.time(), "range": _range_label_for(num)})
    except Exception as e:
        print(f"❌ record_traffic error: {e}")

def _country_name(iso):
    for code, fdata in bot_settings.get("premium_flags", {}).items():
        if fdata.get("iso") == iso:
            return fdata.get("name", iso)
    return _ISO_NAME.get(str(iso).upper(), iso)


def _traffic_body(rows):
    total = len(rows)
    if total == 0:
        return "<blockquote>😴 <i>No OTP activity in this window.</i></blockquote>\n"
    countries = Counter(t.get("iso", "XX") for t in rows)
    services = {}
    for t in rows:
        srv = str(t.get("service", "Unknown"))
        services.setdefault(srv, Counter())[t.get("iso", "XX")] += 1
    medals = ["🥇", "🥈", "🥉"]
    body = ui_row("📦", "TOTAL OTPS", f"<b>{total}</b>")
    body += "\n🏆 <b>TOP COUNTRIES</b>\n<blockquote>"
    lines = []
    for i, (iso, cnt) in enumerate(countries.most_common(3)):
        pct = round(cnt * 100 / total)
        lines.append(f"{medals[i]} {get_flag_info_html(iso)} <b>{html.escape(_country_name(iso).upper())}</b>  ›  {cnt} ({pct}%)")
    body += "\n".join(lines) + "</blockquote>\n"
    ranges = Counter(str(t.get("range")) for t in rows if t.get("range"))
    if ranges:
        body += "🎯 <b>RANGES</b>\n<blockquote>"
        body += "\n".join(f"▸ <b>{html.escape(r.upper())}</b>  ›  {c} ({round(c * 100 / total)}%)"
                          for r, c in ranges.most_common(6)) + "</blockquote>\n"
    body += "🧩 <b>SERVICES</b>\n<blockquote>"
    srv_lines = []
    for srv, cnts in sorted(services.items(), key=lambda x: -sum(x[1].values()))[:10]:
        block = f"<b>{html.escape(srv.upper())}</b>  ›  {sum(cnts.values())}"
        c_list = cnts.most_common(5)
        for j, (iso, cnt) in enumerate(c_list):
            branch = "├" if j < len(c_list) - 1 else "└"
            block += f"\n   {branch} {get_flag_info_html(iso)} {html.escape(_country_name(iso).upper())}  ›  {cnt}"
        srv_lines.append(block)
    body += "\n".join(srv_lines) + "</blockquote>\n"
    return body

def build_traffic_ui():
    now = time.time()
    rows = [t for t in recent_traffic if now - t.get("time", 0) <= 600]
    txt = (
        _card("⚡ LIVE TRAFFIC")
        + "<i>Last 10 minutes · All panels</i>\n"
        + _traffic_body(rows)
        + f"{UI_LINE}\n🕐 Updated {_stamp()}"
    )
    kb = {"inline_keyboard": [
        [{"text": "Refresh", "icon_custom_emoji_id": "5465368548702446780", "callback_data": "refresh_traffic"},
         {"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]
    ]}
    return render_body_text(txt), kb

def build_live_report():
    mins = live_report_interval()
    window = mins * 60
    now = time.time()
    rows = [t for t in recent_traffic if now - t.get("time", 0) <= window]
    txt = (
        _card("⚡ LIVE TRAFFIC REPORT")
        + f"<i>Last {mins} minute{'s' if mins != 1 else ''} · All panels</i>\n"
        + _traffic_body(rows)
        + f"{UI_LINE}\n🕐 Updated {_stamp()}\n"
        + f"🔄 <i>Next update in {mins} minute{'s' if mins != 1 else ''}</i>"
    )
    return render_body_text(txt)

def send_live_report_now():
    txt = build_live_report()
    ok = 0
    for fw in list(bot_settings.get("fw_groups", [])):
        res = send_message(fw["chat_id"], txt)
        if res and res.get("ok"):
            ok += 1
    return ok

def live_traffic_report_thread():
    """ইন্টারভ্যাল অনুযায়ী (অ্যাডমিন প্যানেল থেকে সেট করা) সব গ্রুপে সিরিয়ালি রিপোর্ট পাঠায়।"""
    while True:
        time.sleep(live_report_interval() * 60)
        if not bot_settings.get("live_report_on", True):
            continue
        try:
            send_live_report_now()
        except Exception as e:
            print(f"❌ live traffic report error: {e}")

# ==========================================
# 🔘 ACCOUNT CALLBACK ROUTER
# ==========================================
def handle_account_callback(chat_id, msg_id, data):
    if data == "acc_withdraw":
        txt, kb = build_withdraw_page(chat_id)
    elif data == "acc_refer":
        txt, kb = build_refer_page(chat_id)
    elif data == "acc_history":
        txt, kb = build_history_page(chat_id)
    elif data == "my_status":
        txt, kb = build_my_status(chat_id)
    elif data == "lb_today":
        txt, kb = build_leaderboard(chat_id, "today")
    elif data in ("lb_life", "lb_view"):
        txt, kb = build_leaderboard(chat_id, "life")
    else:
        txt, kb = build_account_page(chat_id)
    edit_message(chat_id, msg_id, txt, reply_markup=kb)

def _handle_callback_impl(call):
    global total_assigned_stats
    chat_id = call["message"]["chat"]["id"]
    chat_type = call["message"]["chat"].get("type", "private")
    data = call.get("data", "")
    if not data.startswith("test_p_conn_") and not data.startswith("c_n_") and not data.startswith("g_c_"):
        try: threading.Thread(target=answer_callback, args=(call["id"],)).start()
        except: pass
    if chat_type != "private" and not (data.startswith("wapp_") or data.startswith("wrej_")):
        return
    msg_id = call["message"]["message_id"]
    if chat_type == "private":
        if is_user_banned(chat_id):
            answer_callback(call["id"], "🚫 You are banned from using this bot!", show_alert=True)
            return
        if bot_settings.get("maintenance_on") and not is_admin(chat_id):
            answer_callback(call["id"], "🛠 Maintenance in progress. Please try again soon.", show_alert=True)
            return
        if not check_force_join(chat_id) and data != "check_fj":
            send_force_join_msg(chat_id)
            return
    if data == "check_fj":
        if check_force_join(chat_id):
            delete_message(chat_id, msg_id)
            send_message(chat_id, render_body_text(_card("✅ ACCESS UNLOCKED") + "<blockquote>Thanks for joining! You can now use the bot.</blockquote>"), reply_markup=main_menu(chat_id))
            if db:
                doc = db.collection('users').document(str(chat_id)).get()
                if doc.exists:
                    u_data = doc.to_dict()
                    if u_data.get("referred_by") and not u_data.get("ref_paid"):
                        inviter = u_data["referred_by"]
                        db.collection('users').document(str(chat_id)).update({"ref_paid": True})
                        reward = bot_settings.get("refer_reward", 0.002)
                        update_balance(inviter, reward)
                        db.collection('users').document(str(inviter)).update({"total_refers": firestore.Increment(1)})
                        ref_msg = (
                            f"{PEM['gift']} <b>New Referral !</b>\n"
                            f"------------------\n"
                            f"🔥 <b>You Received ${reward} USDT</b>\n"
                            f"------------------\n"
                            f"{PEM['user']} <b>From User ID:</b> <code>{chat_id}</code>"
                        )
                        send_message(inviter, render_body_text(ref_msg))
        else:
            answer_callback(call["id"], "❌ You haven't joined all channels yet!", show_alert=True)
        return
    if data.startswith("bk_"):
        bank_handle_callback(call, chat_id, msg_id, data)
        return
    if data in ("acc_withdraw", "acc_refer", "acc_back", "acc_history", "my_status", "lb_view", "lb_life", "lb_today"):
        handle_account_callback(chat_id, msg_id, data)
    elif data == "daily_open":
        d_txt, d_kb = build_daily_page(chat_id)
        edit_message(chat_id, msg_id, d_txt, reply_markup=d_kb)
    elif data == "daily_claim":
        ok_d, reward_d, streak_d = claim_daily(chat_id)
        flash_d = None
        if ok_d:
            answer_callback(call["id"], f"🎁 +${fmt_usd(reward_d)} USDT · Day {streak_d} streak!", show_alert=True)
            flash_d = f"🎉 <b>+${fmt_usd(reward_d)} USDT ADDED</b>"
        else:
            answer_callback(call["id"], "✅ You already claimed today's bonus!", show_alert=True)
        d_txt, d_kb = build_daily_page(chat_id, flash_d)
        edit_message(chat_id, msg_id, d_txt, reply_markup=d_kb)
    elif data.startswith("help_"):
        h_txt, h_kb = build_help_page(data[5:])
        edit_message(chat_id, msg_id, h_txt, reply_markup=h_kb)
    elif data == "promo_admin" and is_admin(chat_id):
        user_states.pop(chat_id, None)
        temp_data.pop(chat_id, None)
        p_txt, p_kb = build_promo_admin()
        edit_message(chat_id, msg_id, p_txt, reply_markup=p_kb)
    elif data == "promo_new" and is_admin(chat_id):
        user_states[chat_id] = "wait_for_promo_new"
        temp_data[chat_id] = {"msg_id": msg_id}
        p_txt = _card("🎟 NEW PROMO CODE") + "📝 <b>SEND</b>  ›  <code>CODE AMOUNT MAX_USES</code>\n<i>Example:</i> <code>WELCOME 0.05 100</code>\n" + ui_note("MAX_USES 0 means unlimited.")
        edit_message(chat_id, msg_id, render_body_text(p_txt), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "promo_admin"}]]})
    elif data.startswith("promo_del_") and is_admin(chat_id):
        bot_settings.get("promos", {}).pop(data[len("promo_del_"):], None)
        save_db()
        p_txt, p_kb = build_promo_admin()
        edit_message(chat_id, msg_id, p_txt, reply_markup=p_kb)
    elif data == "toggle_bcast" and is_admin(chat_id):
        bot_settings["broadcast_on"] = not bot_settings.get("broadcast_on", True)
        save_db()
        edit_message(chat_id, msg_id, get_admin_text(), reply_markup=admin_panel_keyboard())
    elif data == "toggle_maint" and is_admin(chat_id):
        bot_settings["maintenance_on"] = not bot_settings.get("maintenance_on", False)
        save_db()
        edit_message(chat_id, msg_id, render_body_text(f"{PEM['gear']} <b>System Settings</b>\nManage advanced bot configurations below:"), reply_markup=system_settings_keyboard())
    elif data == "daily_toggle" and is_admin(chat_id):
        bot_settings["daily_bonus_on"] = not bot_settings.get("daily_bonus_on", True)
        save_db()
        edit_message(chat_id, msg_id, render_body_text(dxa_panel_text()), reply_markup=dxa_control_keyboard())
    elif data == "dxa_rep_toggle":
        bot_settings["live_report_on"] = not bot_settings.get("live_report_on", True)
        save_db()
        edit_message(chat_id, msg_id, render_body_text(dxa_panel_text()), reply_markup=dxa_control_keyboard())
    elif data == "dxa_rep_now":
        n = send_live_report_now()
        send_message(chat_id, render_body_text(f"✅ Live report sent to {n} group(s)."), parse_mode="HTML")
    elif data == "close_msg":
        delete_message(chat_id, msg_id)
    elif data == "cancel_state":
        if chat_id in user_states: del user_states[chat_id]
        if chat_id in temp_data: del temp_data[chat_id]
        delete_message(chat_id, msg_id)
    elif data == "cancel_2fa":
        if chat_id in user_states: del user_states[chat_id]
        if chat_id in temp_data: del temp_data[chat_id]
        txt = TXT_2FA_HOME
        kb = [[{"text": "Generate 2fa code", "icon_custom_emoji_id": "5353022963132174959", "callback_data": "gen_2fa"}],
              [{"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]]
        edit_message(chat_id, msg_id, render_body_text(txt), reply_markup={"inline_keyboard": kb})
        answer_callback(call["id"])
    elif data == "gen_2fa":
        user_states[chat_id] = "wait_for_2fa_key"
        temp_data[chat_id] = {"msg_id": msg_id}
        txt = TXT_2FA_ASK
        kb = {"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "cancel_2fa"}]]}
        edit_message(chat_id, msg_id, render_body_text(txt), reply_markup=kb)
        answer_callback(call["id"])
    elif data.startswith("ref_2fa_"):
        secret = data.replace("ref_2fa_", "")
        try:
            totp = pyotp.TOTP(secret)
            code = totp.now()
            remaining_time = 30 - (int(time.time()) % 30)
            success_txt = txt_2fa_code(code, remaining_time)
            kb = [[{"text": f"Click to copy {code}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": code}}],
                  [{"text": "Refresh", "icon_custom_emoji_id": "5420155432272438703", "callback_data": f"ref_2fa_{secret}"},
                   {"text": "New Code", "icon_custom_emoji_id": "5352552689983067014", "callback_data": "gen_2fa"}],
                  [{"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]]
            edit_message(chat_id, msg_id, render_body_text(success_txt), reply_markup={"inline_keyboard": kb})
        except:
            answer_callback(call["id"], "❌ Error refreshing code!", show_alert=True)
    elif data == "cancel_dxa_edit":
        if chat_id in user_states: del user_states[chat_id]
        if chat_id in temp_data: del temp_data[chat_id]
        edit_message(chat_id, msg_id, render_body_text(dxa_panel_text()), reply_markup=dxa_control_keyboard())
    elif data == "dummy_alert":
        answer_callback(call["id"], "This feature will be added later!", show_alert=True)
    elif data == "refresh_traffic":
        txt, markup = build_traffic_ui()
        edit_message(chat_id, msg_id, txt, reply_markup=markup)
        answer_callback(call["id"], "✅ Traffic Refreshed!", show_alert=False)
    elif data == "firstroot_control":
        edit_message(chat_id, msg_id, render_body_text(f"🚀 <b>Fast OTP Control Panel</b>\n\nTotal API Keys: {len(bot_settings.get('firstroot_keys', []))}\nManage your Fast OTP API Keys below:"), reply_markup=firstroot_control_keyboard())
    elif data == "toggle_firstroot_auto":
        bot_settings["firstroot_auto"] = not bot_settings.get("firstroot_auto", False)
        save_db()
        edit_message(chat_id, msg_id, render_body_text(f"🚀 <b>Fast OTP Control Panel</b>\n\nTotal API Keys: {len(bot_settings.get('firstroot_keys', []))}\nManage your Fast OTP API Keys below:"), reply_markup=firstroot_control_keyboard())
        answer_callback(call["id"], f"✅ Fast OTP Auto Range is now {'ON' if bot_settings['firstroot_auto'] else 'OFF'}!", show_alert=False)
    elif data == "add_firstroot_key":
        user_states[chat_id] = "wait_for_add_firstroot_key"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the new Fast OTP API Key:"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "firstroot_control"}]]})
    elif data == "view_firstroot_keys":
        kb = []
        for idx, key in enumerate(bot_settings.get("firstroot_keys", [])):
            safe_name = key[:10] + "..." if len(key)>10 else key
            kb.append([{"text": f"Delete {safe_name}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"del_frkey_{idx}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "firstroot_control"}])
        edit_message(chat_id, msg_id, render_body_text("🗑 <b>Select Fast OTP Key to Delete:</b>"), reply_markup={"inline_keyboard": kb})
    elif data.startswith("del_frkey_"):
        idx = int(data.split("_")[2])
        if 0 <= idx < len(bot_settings.get("firstroot_keys", [])):
            del bot_settings["firstroot_keys"][idx]
            save_db()
            answer_callback(call["id"], "✅ Fast OTP Key Deleted!", show_alert=True)
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "view_firstroot_keys", "id": call["id"]})
    elif data == "firstroot_search_country":
        kb = []
        for idx, c in enumerate(bot_settings.get("firstroot_search_countries", [])):
            kb.append([{"text": f"Delete {c}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"del_frsc_{idx}"}])
        kb.append([{"text": "Add Country Code", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "add_firstroot_search_country"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "firstroot_control"}])
        edit_message(chat_id, msg_id, render_body_text("🌍 <b>Fast OTP Allowed Ranges:</b>\nOnly these ranges/codes will be allowed in Search Number."), reply_markup={"inline_keyboard": kb})
    elif data == "add_firstroot_search_country":
        user_states[chat_id] = "wait_for_add_frsc"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the Fast OTP Range Code (e.g. 26134):"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "firstroot_search_country"}]]})
    elif data.startswith("del_frsc_"):
        idx = int(data.split("_")[2])
        if 0 <= idx < len(bot_settings.get("firstroot_search_countries", [])):
            del bot_settings["firstroot_search_countries"][idx]
            save_db()
            answer_callback(call["id"], "✅ Fast OTP Range Deleted!", show_alert=True)
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "firstroot_search_country", "id": call["id"]})
    elif data == "manage_firstroot_srv":
        kb = []
        srvs = bot_settings.get("firstroot_services", {})
        apps_db = bot_settings.get("premium_apps", {})
        for srv in srvs:
            emoji_id = "5257969839313526622"
            for app_key, app_data in apps_db.items():
                if srv.upper() == app_key or srv.upper() in app_key or app_key in srv.upper():
                    if "id" in app_data:
                        emoji_id = app_data["id"]
                        break
            kb.append([{"text": f"{srv}", "icon_custom_emoji_id": emoji_id, "callback_data": f"fr_srv_{srv}"}])
        kb.append([{"text": "Add New Service", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "fr_add_srv"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "firstroot_control"}])
        edit_message(chat_id, msg_id, render_body_text("📦 <b>Fast OTP Services Manager</b>\nManage your API-based dynamic services below:"), reply_markup={"inline_keyboard": kb})
    elif data == "fr_add_srv":
        user_states[chat_id] = "wait_fr_srv_name"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Enter Service Name (e.g. TELEGRAM):"), reply_markup=get_cancel_kb())
    elif data.startswith("fr_srv_"):
        srv = data.replace("fr_srv_", "")
        kb = []
        countries = bot_settings["firstroot_services"].get(srv, {})
        flags_db = bot_settings.get("premium_flags", {})
        for c in countries:
            emoji_id = "5780471598922337683"
            for flag_code, flag_data in flags_db.items():
                iso = flag_data.get("iso", "").upper()
                name = flag_data.get("name", "").upper()
                if c.upper() == iso or c.upper() == name or c.upper() in name or name in c.upper():
                    if "id" in flag_data:
                        emoji_id = flag_data["id"]
                        break
            kb.append([{"text": f"{c} ({len(countries[c])} Ranges)", "icon_custom_emoji_id": emoji_id, "callback_data": f"fr_cnt_{srv}_{c}"}])
        kb.append([{"text": "Add Country", "icon_custom_emoji_id": "5420323438508155202", "callback_data": f"fr_add_cnt_{srv}"}])
        kb.append([{"text": "Delete Service", "icon_custom_emoji_id": "5422557736330106570", "callback_data": f"fr_del_srv_{srv}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "manage_firstroot_srv"}])
        edit_message(chat_id, msg_id, render_body_text(f"📂 <b>Service: {srv}</b>\nManage countries for this service:"), reply_markup={"inline_keyboard": kb})
    elif data.startswith("fr_add_cnt_"):
        srv = data.replace("fr_add_cnt_", "")
        user_states[chat_id] = "wait_fr_cnt_name"
        temp_data[chat_id] = {"msg_id": msg_id, "srv": srv}
        edit_message(chat_id, msg_id, render_body_text(f"🌍 Enter Country Name for <b>{srv}</b> (e.g. BD, INDIA):"), reply_markup=get_cancel_kb())
    elif data.startswith("fr_cnt_"):
        parts = data.split("_")
        srv, cnt = parts[2], parts[3]
        ranges = bot_settings["firstroot_services"][srv].get(cnt, [])
        kb = []
        row = []
        for r in ranges:
            row.append({"text": f"Delete {r}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"fr_dr_{srv}_{cnt}_{r}"})
            if len(row) == 2:
                kb.append(row)
                row = []
        if row: kb.append(row)
        kb.append([{"text": "Add Range", "icon_custom_emoji_id": "5420323438508155202", "callback_data": f"fr_addr_{srv}_{cnt}"}])
        kb.append([{"text": "Delete Entire Country", "icon_custom_emoji_id": "5422557736330106570", "callback_data": f"fr_del_cnt_{srv}_{cnt}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"fr_srv_{srv}"}])
        txt = f"📍 <b>Service: {srv} | Country: {cnt}</b>\n\n<b>Total Ranges:</b> {len(ranges)}\n<i>Click on a range below to delete it, or add a new one.</i>"
        edit_message(chat_id, msg_id, render_body_text(txt), reply_markup={"inline_keyboard": kb})
    elif data.startswith("fr_addr_"):
        parts = data.split("_")
        srv, cnt = parts[2], parts[3]
        user_states[chat_id] = "wait_fr_addr"
        temp_data[chat_id] = {"msg_id": msg_id, "srv": srv, "cnt": cnt}
        edit_message(chat_id, msg_id, render_body_text(f"📝 Send the new Range for <b>{cnt}</b> (e.g. 26134):"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"fr_cnt_{srv}_{cnt}"}]]})
    elif data.startswith("fr_dr_"):
        parts = data.split("_")
        srv, cnt, rng = parts[2], parts[3], parts[4]
        if rng in bot_settings["firstroot_services"].get(srv, {}).get(cnt, []):
            bot_settings["firstroot_services"][srv][cnt].remove(rng)
            save_db()
            answer_callback(call["id"], f"✅ Range {rng} deleted!", show_alert=True)
        handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": f"fr_cnt_{srv}_{cnt}", "id": call["id"]})
    elif data.startswith("fr_del_srv_"):
        srv = data.replace("fr_del_srv_", "")
        if srv in bot_settings["firstroot_services"]:
            del bot_settings["firstroot_services"][srv]
        save_db()
        handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "manage_firstroot_srv", "id": call["id"]})
    elif data.startswith("fr_del_cnt_"):
        parts = data.split("_")
        srv, cnt = parts[3], parts[4]
        if cnt in bot_settings["firstroot_services"].get(srv, {}):
            del bot_settings["firstroot_services"][srv][cnt]
        save_db()
        handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": f"fr_srv_{srv}", "id": call["id"]})
    elif data == "zenex_control":
        edit_message(chat_id, msg_id, render_body_text(f"⚡ <b>Zenex Control Panel</b>\n\nTotal API Keys: {len(bot_settings.get('zenex_keys', []))}\nManage your Zenex API Keys below:"), reply_markup=zenex_control_keyboard())
    elif data == "toggle_zenex_auto":
        bot_settings["zenex_auto"] = not bot_settings.get("zenex_auto", False)
        save_db()
        edit_message(chat_id, msg_id, render_body_text(f"⚡ <b>Zenex Control Panel</b>\n\nTotal API Keys: {len(bot_settings.get('zenex_keys', []))}\nManage your Zenex API Keys below:"), reply_markup=zenex_control_keyboard())
        answer_callback(call["id"], f"✅ Zenex Auto Range is now {'ON' if bot_settings['zenex_auto'] else 'OFF'}!", show_alert=False)
    elif data == "add_zenex_key":
        user_states[chat_id] = "wait_for_add_zenex_key"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the new Zenex API Key (mapikey):"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "zenex_control"}]]})
    elif data == "eduras_add_basha":
        if any(p.get("provider") == "basha" for p in bot_settings.get("panels", [])):
            answer_callback(call["id"], "Basha panel already added", show_alert=True)
            return
        user_states[chat_id] = "wait_basha_token"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("🔑 <b>Basha API Panel</b>\n\nbasha.cc/my/api theke API token ta pathan:"), reply_markup=get_cancel_kb())
    elif data == "view_zenex_keys":
        kb = []
        for idx, key in enumerate(bot_settings.get("zenex_keys", [])):
            safe_name = key[:10] + "..." if len(key) > 10 else key
            kb.append([{"text": f"Delete {safe_name}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"del_zenex_{idx}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "zenex_control"}])
        edit_message(chat_id, msg_id, render_body_text("🗑 <b>Select Zenex Key to Delete:</b>"), reply_markup={"inline_keyboard": kb})
    elif data.startswith("del_zenex_"):
        idx = int(data.split("_")[2])
        if 0 <= idx < len(bot_settings.get("zenex_keys", [])):
            del bot_settings["zenex_keys"][idx]
            save_db()
            answer_callback(call["id"], "✅ Zenex Key Deleted!", show_alert=True)
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "view_zenex_keys", "id": call["id"]})
    elif data == "zenex_search_country":
        kb = []
        for idx, c in enumerate(bot_settings.get("zenex_search_countries", [])):
            kb.append([{"text": f"Delete {c}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"del_zenex_sc_{idx}"}])
        kb.append([{"text": "Add Country Code", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "add_zenex_search_country"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "zenex_control"}])
        edit_message(chat_id, msg_id, render_body_text("🌍 <b>Zenex Allowed Ranges:</b>\nOnly these ranges/codes will be allowed in Zenex Search Number."), reply_markup={"inline_keyboard": kb})
    elif data == "add_zenex_search_country":
        user_states[chat_id] = "wait_for_add_zenex_sc"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the Zenex Range Code (e.g. 447384):"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "zenex_search_country"}]]})
    elif data.startswith("del_zenex_sc_"):
        idx = int(data.split("_")[3])
        if 0 <= idx < len(bot_settings.get("zenex_search_countries", [])):
            del bot_settings["zenex_search_countries"][idx]
            save_db()
            answer_callback(call["id"], "✅ Zenex Range Deleted!", show_alert=True)
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "zenex_search_country", "id": call["id"]})
    elif data == "manage_zenex_srv":
        kb = []
        srvs = bot_settings.get("zenex_services", {})
        apps_db = bot_settings.get("premium_apps", {})
        for srv in srvs:
            emoji_id = "5257969839313526622"
            for app_key, app_data in apps_db.items():
                if srv.upper() == app_key or srv.upper() in app_key or app_key in srv.upper():
                    if "id" in app_data:
                        emoji_id = app_data["id"]
                        break
            kb.append([{"text": f"{srv}", "icon_custom_emoji_id": emoji_id, "callback_data": f"zenex_srv_{srv}"}])
        kb.append([{"text": "Add New Service", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "zenex_add_srv"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "zenex_control"}])
        edit_message(chat_id, msg_id, render_body_text("⚡ <b>Zenex Services Manager</b>\nManage your API-based dynamic services below:"), reply_markup={"inline_keyboard": kb})
    elif data == "zenex_add_srv":
        user_states[chat_id] = "wait_zenex_srv_name"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Enter Service Name (e.g. TELEGRAM):"), reply_markup=get_cancel_kb())
    elif data.startswith("zenex_srv_"):
        srv = data.replace("zenex_srv_", "")
        kb = []
        countries = bot_settings["zenex_services"].get(srv, {})
        flags_db = bot_settings.get("premium_flags", {})
        for c in countries:
            emoji_id = "5780471598922337683"
            for flag_code, flag_data in flags_db.items():
                iso = flag_data.get("iso", "").upper()
                name = flag_data.get("name", "").upper()
                if c.upper() == iso or c.upper() == name or c.upper() in name or name in c.upper():
                    if "id" in flag_data:
                        emoji_id = flag_data["id"]
                        break
            kb.append([{"text": f"{c} ({len(countries[c])} Ranges)", "icon_custom_emoji_id": emoji_id, "callback_data": f"zenex_cnt_{srv}_{c}"}])
        kb.append([{"text": "Add Country", "icon_custom_emoji_id": "5420323438508155202", "callback_data": f"zenex_add_cnt_{srv}"}])
        kb.append([{"text": "Delete Service", "icon_custom_emoji_id": "5422557736330106570", "callback_data": f"zenex_del_srv_{srv}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "manage_zenex_srv"}])
        edit_message(chat_id, msg_id, render_body_text(f"📂 <b>Service: {srv}</b>\nManage countries for this service:"), reply_markup={"inline_keyboard": kb})
    elif data.startswith("zenex_add_cnt_"):
        srv = data.replace("zenex_add_cnt_", "")
        user_states[chat_id] = "wait_zenex_cnt_name"
        temp_data[chat_id] = {"msg_id": msg_id, "srv": srv}
        edit_message(chat_id, msg_id, render_body_text(f"🌍 Enter Country Name for <b>{srv}</b> (e.g. BD, INDIA):"), reply_markup=get_cancel_kb())
    elif data.startswith("zenex_cnt_"):
        parts = data.split("_")
        srv, cnt = parts[2], parts[3]
        ranges = bot_settings["zenex_services"][srv].get(cnt, [])
        kb = []
        row = []
        for r in ranges:
            row.append({"text": f"Delete {r}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"zenex_dr_{srv}_{cnt}_{r}"})
            if len(row) == 2:
                kb.append(row)
                row = []
        if row:
            kb.append(row)
        kb.append([{"text": "Add Range", "icon_custom_emoji_id": "5420323438508155202", "callback_data": f"zenex_addr_{srv}_{cnt}"}])
        kb.append([{"text": "Delete Entire Country", "icon_custom_emoji_id": "5422557736330106570", "callback_data": f"zenex_del_cnt_{srv}_{cnt}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"zenex_srv_{srv}"}])
        txt = f"📍 <b>Service: {srv} | Country: {cnt}</b>\n\n<b>Total Ranges:</b> {len(ranges)}\n<i>Click on a range below to delete it, or add a new one.</i>"
        edit_message(chat_id, msg_id, render_body_text(txt), reply_markup={"inline_keyboard": kb})
    elif data.startswith("zenex_addr_"):
        parts = data.split("_")
        srv, cnt = parts[2], parts[3]
        user_states[chat_id] = "wait_zenex_addr"
        temp_data[chat_id] = {"msg_id": msg_id, "srv": srv, "cnt": cnt}
        edit_message(chat_id, msg_id, render_body_text(f"📝 Send the new Range for <b>{cnt}</b> (e.g. 4473845):"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"zenex_cnt_{srv}_{cnt}"}]]})
    elif data.startswith("zenex_dr_"):
        parts = data.split("_")
        srv, cnt, rng = parts[2], parts[3], parts[4]
        if rng in bot_settings["zenex_services"].get(srv, {}).get(cnt, []):
            bot_settings["zenex_services"][srv][cnt].remove(rng)
            save_db()
            answer_callback(call["id"], f"✅ Range {rng} deleted!", show_alert=True)
        handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": f"zenex_cnt_{srv}_{cnt}", "id": call["id"]})
    elif data.startswith("zenex_del_srv_"):
        srv = data.replace("zenex_del_srv_", "")
        if srv in bot_settings["zenex_services"]:
            del bot_settings["zenex_services"][srv]
        save_db()
        handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "manage_zenex_srv", "id": call["id"]})
    elif data.startswith("zenex_del_cnt_"):
        parts = data.split("_")
        srv, cnt = parts[3], parts[4]
        if cnt in bot_settings["zenex_services"].get(srv, {}):
            del bot_settings["zenex_services"][srv][cnt]
        save_db()
        handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": f"zenex_srv_{srv}", "id": call["id"]})
    elif data.startswith("exp_rng_"):
        srv_query = data.replace("exp_rng_", "")
        country_stats = {}
        current_time = time.time()
        for t in recent_traffic:
            if current_time - t.get("time", 0) <= 3600:
                if t.get("service", "").startswith(srv_query):
                    iso = t.get("iso", "XX")
                    flag = t.get("flag", "🌍")
                    if iso not in country_stats:
                        country_stats[iso] = {"count": 0, "flag": flag}
                    country_stats[iso]["count"] += 1
        if not country_stats:
            answer_callback(call["id"], "❌ No recent traffic found for this service!", show_alert=True)
            return
        kb = []
        for iso, c_data in sorted(country_stats.items(), key=lambda x: x[1]["count"], reverse=True):
            count = c_data["count"]
            c_name = iso
            emoji_id = "5780471598922337683"
            for code, fdata in bot_settings.get("premium_flags", {}).items():
                if fdata.get("iso") == iso:
                    c_name = fdata.get("name", iso)
                    if "id" in fdata: emoji_id = fdata["id"]
                    break
            btn_text = f"{c_name} ({iso}) - {count} OTP"
            kb.append([{"text": btn_text, "icon_custom_emoji_id": emoji_id, "callback_data": f"exp_c_{srv_query}_{iso}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "refresh_traffic"}])
        app_full_name, prem_app_html = get_service_info_html(srv_query)
        edit_message(chat_id, msg_id, render_body_text(f"📊 <b>Explore Service: {prem_app_html} {app_full_name}</b>\n\nSelect a country to view available ranges:"), reply_markup={"inline_keyboard": kb})
        answer_callback(call["id"])
    elif data.startswith("exp_c_"):
        parts = data.split("_")
        srv_query = parts[2]
        iso_query = parts[3]
        nums = []
        current_time = time.time()
        for t in recent_traffic:
            if current_time - t.get("time", 0) <= 3600:
                if t.get("service", "").startswith(srv_query) and t.get("iso") == iso_query:
                    num = t.get("real_range", t.get("number", "").replace("X", "").replace("x", "")).replace("+", "").strip()
                    if num: nums.append(num)
        if not nums:
            answer_callback(call["id"], "❌ No recent numbers found for this country!", show_alert=True)
            return
        known_ranges = set()
        for s_name, c_dict in bot_settings.get("stex_services", {}).items():
            for c_name, r_list in c_dict.items():
                for r in r_list:
                    known_ranges.add(r.replace("X", "").replace("x", ""))
        for s_name, c_dict in bot_settings.get("zenex_services", {}).items():
            for c_name, r_list in c_dict.items():
                for r in r_list:
                    known_ranges.add(r.replace("X", "").replace("x", ""))
        for s_name, c_dict in bot_settings.get("voltx_services", {}).items():
            for c_name, r_list in c_dict.items():
                for r in r_list:
                    known_ranges.add(r.replace("X", "").replace("x", ""))
        for s_name, c_dict in bot_settings.get("firstroot_services", {}).items():
            for c_name, r_list in c_dict.items():
                for r in r_list:
                    known_ranges.add(r.replace("X", "").replace("x", ""))
        sorted_known = sorted(list(known_ranges), key=len, reverse=True)
        r_counts = Counter()
        for num in nums:
            matched = False
            for r in sorted_known:
                if num.startswith(r):
                    r_counts[r] += 1
                    matched = True
                    break
            if not matched:
                if len(num) >= 7:
                    r_counts[num[:7]] += 1
                else:
                    r_counts[num] += 1
        r_list = r_counts.most_common(12)
        kb = []
        temp_row = []
        for r, count in r_list:
            clean_r = str(r).replace("X", "").replace("x", "")
            flag = ""
            for s_name, c_dict in bot_settings.get("zenex_services", {}).items():
                for c_name, r_list_in in c_dict.items():
                    if clean_r in r_list_in:
                        flag = "_zenex"
                        break
                if flag:
                    break
            if not flag:
                for s_name, c_dict in bot_settings.get("voltx_services", {}).items():
                    for c_name, r_list_in in c_dict.items():
                        if clean_r in r_list_in:
                            flag = "_vtx"
                            break
                    if flag:
                        break
            if not flag:
                for s_name, c_dict in bot_settings.get("firstroot_services", {}).items():
                    for c_name, r_list_in in c_dict.items():
                        if clean_r in r_list_in:
                            flag = "_fr"
                            break
                    if flag:
                        break
            temp_row.append({
                "text": f"{clean_r} ({count})", 
                "icon_custom_emoji_id": "5352862640592949843", 
                "callback_data": f"c_n_s_{clean_r}_{srv_query}{flag}"
            })
            if len(temp_row) == 2:
                kb.append(temp_row)
                temp_row = []
        if temp_row:
            kb.append(temp_row)
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"exp_rng_{srv_query}"}])
        app_full_name, prem_app_html = get_service_info_html(srv_query)
        prem_flag_html = get_flag_info_html(iso_query)
        edit_message(chat_id, msg_id, render_body_text(f"📊 <b>Ranges for {prem_app_html} {app_full_name} - {prem_flag_html} {iso_query}</b>\n\nClick on any range to get number."), reply_markup={"inline_keyboard": kb})
        answer_callback(call["id"])
    elif data == "user_management":
        edit_message(chat_id, msg_id, get_user_management_text(), reply_markup=user_management_keyboard())
    elif data.startswith(("um_act_", "um_deact_ask_", "um_deact_ok_")):
        if not is_admin(chat_id):
            answer_callback(call["id"], "Not allowed", True)
        elif data.startswith("um_deact_ok_"):
            uid_d = int(data[len("um_deact_ok_"):])
            n_done = admin_deactivate_user_numbers(uid_d)
            answer_callback(call["id"], f"Deactivated {n_done} numbers")
            tx, kb = _um_numbers_view(uid_d)
            edit_message(chat_id, msg_id, tx, reply_markup=kb)
        elif data.startswith("um_deact_ask_"):
            uid_d = int(data[len("um_deact_ask_"):])
            answer_callback(call["id"])
            tx, kb = _um_confirm_view(uid_d)
            edit_message(chat_id, msg_id, tx, reply_markup=kb)
        else:
            uid_d = int(data[len("um_act_"):])
            answer_callback(call["id"])
            tx, kb = _um_numbers_view(uid_d)
            edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data == "um_manage_balance":
        user_states[chat_id] = "wait_for_um_bal_uid"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the User ID to Manage Balance:"), reply_markup=get_cancel_kb())
    elif data == "um_ban_unban":
        user_states[chat_id] = "wait_for_um_ban_uid"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the User ID to Ban or Unban:"), reply_markup=get_cancel_kb())
    elif data == "um_user_profile":
        user_states[chat_id] = "wait_for_um_prof_uid"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the User ID to View Profile:"), reply_markup=get_cancel_kb())
    elif data == "menu_design_list":
        edit_message(chat_id, msg_id, render_body_text(f"🎨 <b>Menu Design Editor</b>\n\nSelect a menu block to edit its Body Text and Inline Buttons. You can use Premium Emojis too!"), reply_markup=menu_design_list_keyboard())
    elif data == "md_reset_defaults":
        bot_settings["custom_messages"] = DEFAULT_CUSTOM_MESSAGES.copy()
        save_db()
        answer_callback(call["id"], "✅ Resetted to Premium Defaults!", show_alert=True)
    elif data.startswith("md_edit_"):
        answer_callback(call["id"])
        if chat_id in user_states: del user_states[chat_id]
        if chat_id in temp_data: del temp_data[chat_id]
        key = data.replace("md_edit_", "")
        cm_text = render_body_text(bot_settings["custom_messages"].get(key, {}).get("text", "..."))
        try:
            edit_message(chat_id, msg_id, render_body_text(f"🎨 <b>Editing: {key.upper()}</b>\n\nPreview of current Text:\n{cm_text}"), reply_markup=menu_edit_options_keyboard(key))
        except: pass
    elif data.startswith("md_text_"):
        key = data.replace("md_text_", "")
        user_states[chat_id] = "wait_for_menu_text"
        temp_data[chat_id] = {"msg_id": msg_id, "menu_key": key}
        edit_message(chat_id, msg_id, render_body_text(f"📝 <b>Edit Body: {key.upper()}</b>\n\nSend the new text. You can use Premium Emojis directly here.\n(Use standard HTML like <b>bold</b>, <i>italic</i> for formatting)"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"md_edit_{key}"}]]})
    elif data.startswith("md_btns_"):
        answer_callback(call["id"]) 
        if chat_id in user_states: del user_states[chat_id] 
        if chat_id in temp_data: del temp_data[chat_id]
        key = data.replace("md_btns_", "")
        try:
            edit_message(chat_id, msg_id, render_body_text(f"⚙️ <b>Edit Inline Buttons: {key.upper()}</b>"), reply_markup=menu_buttons_list_keyboard(key))
        except: pass
    elif data.startswith("md_addbtn_"):
        key = data.replace("md_addbtn_", "")
        user_states[chat_id] = "wait_for_menu_btn"
        temp_data[chat_id] = {"msg_id": msg_id, "menu_key": key}
        edit_message(chat_id, msg_id, render_body_text(f"➕ <b>Add Button: {key.upper()}</b>\n\nSend custom button in this format:\n<code>Button Text - https://link.com</code>\n\n<i>(Only normal Emojis supported here!)</i>"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"md_btns_{key}"}]]})
    elif data.startswith("md_delbtn_"):
        parts = data.split("_")
        key = parts[2]
        b_idx = int(parts[3])
        if b_idx < len(bot_settings["custom_messages"][key]["buttons"]):
            del bot_settings["custom_messages"][key]["buttons"][b_idx]
            save_db()
            answer_callback(call["id"], "✅ Button Deleted!", show_alert=True)
            edit_message(chat_id, msg_id, render_body_text(f"⚙️ <b>Edit Inline Buttons: {key.upper()}</b>"), reply_markup=menu_buttons_list_keyboard(key))
    elif data.startswith("sel_wm_"):
        method = data.replace("sel_wm_", "")
        bal = get_user(chat_id).get('balance', 0.0)
        min_w = bot_settings['min_withdraw']
        if bal < min_w:
            answer_callback(call["id"], f"❌ আপনার ব্যালেন্স অপর্যাপ্ত! মিনিমাম ${min_w} USDT প্রয়োজন।", show_alert=True)
            return
        temp_data[chat_id] = {"method": method, "balance": bal, "msg_id": msg_id}
        user_states[chat_id] = "wait_for_withdraw_amount"
        edit_message(chat_id, msg_id, render_body_text(f"{PEM['ok']} Method: {method}\n💰 Available Balance: ${bal} USDT\n\n📝 Enter the amount you want to withdraw (Min: ${min_w} USDT):"), reply_markup=get_cancel_kb())
        answer_callback(call["id"])
    elif data == "test_message_flow":
        user_states[chat_id] = "wait_for_test_service"
        temp_data[chat_id] = {}
        edit_message(chat_id, msg_id, render_body_text("🧪 <b>Test Mode</b>\n\n📝 Send the Service Name (e.g., IG):"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}]]})
    elif data == "manage_emojis":
        edit_message(chat_id, msg_id, render_body_text(f"{PEM['star']} <b>Premium Emoji Management</b>\n\nUpload your TXT files or manually add them below:"), reply_markup=emoji_settings_keyboard())
    elif data == "up_flags_txt":
        user_states[chat_id] = "wait_for_flag_txt"
        edit_message(chat_id, msg_id, render_body_text("📂 Please upload the <b>Flag Emojis</b> <code>.txt</code> file."), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "manage_emojis"}]]})
    elif data == "up_apps_txt":
        user_states[chat_id] = "wait_for_app_txt"
        edit_message(chat_id, msg_id, render_body_text("📂 Please upload the <b>Service Apps</b> <code>.txt</code> file."), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "manage_emojis"}]]})
    elif data == "add_single_emoji":
        user_states[chat_id] = "wait_for_emoji_extract"
        edit_message(chat_id, msg_id, render_body_text("📝 যেকোনো একটি Premium Emoji সেন্ড করুন (যেমন: 🇧🇩 বা 🚫):"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "manage_emojis"}]]})
    elif data == "dl_flags_txt":
        content = generate_emoji_txt("flags")
        if content:
            send_document(chat_id, "Flag_Emojis.txt", content)
            answer_callback(call["id"], "✅ Downloaded!")
        else:
            answer_callback(call["id"], "❌ No Flag Emojis found!", show_alert=True)
    elif data == "dl_apps_txt":
        content = generate_emoji_txt("apps")
        if content:
            send_document(chat_id, "Service_Apps.txt", content)
            answer_callback(call["id"], "✅ Downloaded!")
        else:
            answer_callback(call["id"], "❌ No App Emojis found!", show_alert=True)
    elif data == "del_all_flags":
        bot_settings["premium_flags"] = {}
        save_db()
        answer_callback(call["id"], "✅ All Premium Flags Deleted Successfully!", show_alert=True)
    elif data == "broadcast_msg":
        user_states[chat_id] = "wait_for_broadcast"
        edit_message(chat_id, msg_id, render_body_text("📢 <b>Broadcast Mode</b>\n\nSend the message you want to broadcast (Text, Photo, Video, File etc)."), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "back_to_admin"}]]})
    elif data == "upload_num":
        user_states[chat_id] = "wait_for_txt"
        edit_message(chat_id, msg_id, render_body_text("📂 Please upload the numbers in a <b>.txt</b> file."), reply_markup={"inline_keyboard": [[{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "back_to_admin"}]]})
    elif data == "edit_file_rewards":
        kb = []
        for b_id, b_data in number_batches.items():
            fname = b_data['filename']
            short = fname[:16] + "…" if len(fname) > 16 else fname
            rew = b_data.get("per_otp_reward", float(bot_settings.get("otp_reward", 0.0)))
            kb.append([
                {"text": f"✏️ {short} ({len(b_data['numbers'])}) - ${rew} USDT",
                 "icon_custom_emoji_id": "5395444784611480792",
                 "callback_data": f"edit_rw_{b_id}"}
            ])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "back_to_admin"}])
        if len(kb) > 1:
            txt = "💰 <b>Edit OTP Reward per File</b>\n\nSelect a file below to change its per-OTP reward:"
        else:
            txt = f"{PEM['no']} No files found. Upload some numbers first."
        edit_message(chat_id, msg_id, render_body_text(txt), reply_markup={"inline_keyboard": kb})
    elif data == "delete_files":
        kb = []
        for b_id, b_data in number_batches.items():
            fname = b_data['filename']
            short = fname[:18] + "…" if len(fname) > 18 else fname
            rew = b_data.get("per_otp_reward", float(bot_settings.get("otp_reward", 0.0)))
            kb.append([
                {"text": f"🗑 {short} ({len(b_data['numbers'])}) - ${rew} USDT",
                 "icon_custom_emoji_id": "5422557736330106570",
                 "callback_data": f"del_b_{b_id}"},
                {"text": "✏️", "icon_custom_emoji_id": "5395444784611480792",
                 "callback_data": f"edit_rw_{b_id}"}
            ])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "back_to_admin"}])
        txt = "🗑 Select a file to delete, or ✏️ to edit its reward:" if len(kb) > 1 else f"{PEM['no']} No files found."
        edit_message(chat_id, msg_id, render_body_text(txt), reply_markup={"inline_keyboard": kb})
    elif data.startswith("edit_rw_"):
        b_id = data.replace("edit_rw_", "")
        if b_id not in number_batches:
            answer_callback(call["id"], "❌ File not found!", show_alert=True)
            return
        b_data = number_batches[b_id]
        user_states[chat_id] = "wait_for_edit_file_reward"
        temp_data[chat_id] = {"msg_id": msg_id, "batch_id": b_id}
        current = b_data.get("per_otp_reward", float(bot_settings.get("otp_reward", 0.0)))
        edit_message(
            chat_id, msg_id,
            render_body_text(
                f"✏️ <b>Edit Reward: {b_data['filename']}</b>\n\n"
                f"📊 বর্তমান রিওয়ার্ড: <code>${current} USDT</code>\n"
                f"📦 নাম্বার সংখ্যা: {len(b_data['numbers'])}\n\n"
                f"📝 নতুন per-OTP রিওয়ার্ড পাঠান (যেমন: <code>0.01</code>):"
            ),
            reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "edit_file_rewards"}]]}
        )
    elif data.startswith("del_b_"):
        b_id = data.split("del_b_")[1]
        if b_id in number_batches:
            del number_batches[b_id]
            save_db()
            answer_callback(call["id"], "✅ File deleted!", show_alert=True)
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "delete_files", "id": call["id"]})
    elif data == "show_used":
        answer_callback(call["id"])
        try:
            kb = {"inline_keyboard": [
                [{"text": "Download TXT", "icon_custom_emoji_id": "5257969839313526622", "callback_data": "dl_used"}],
                [{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "back_to_admin"}]]}
            text = render_body_text(f"{PEM['ok']} <b>Total Used Numbers:</b> {len(used_numbers_list)}")
            edit_message(chat_id, msg_id, text, reply_markup=kb)
        except Exception:
            send_message(chat_id, text, reply_markup=kb)
    elif data == "show_unused":
        answer_callback(call["id"])
        unused_count = sum(len(b["numbers"]) for b in number_batches.values())
        kb = {"inline_keyboard": [
            [{"text": "Download TXT", "icon_custom_emoji_id": "5257969839313526622", "callback_data": "dl_unused"}],
            [{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "back_to_admin"}]]}
        text = render_body_text(f"{PEM['rocket']} <b>Total Unused Numbers:</b> {unused_count}")
        try:
            edit_message(chat_id, msg_id, text, reply_markup=kb)
        except Exception:
            send_message(chat_id, text, reply_markup=kb)
    elif data == "dl_used":
        if not used_numbers_list:
            answer_callback(call["id"], "❌ No used numbers found!", show_alert=True)
            return
        content = "\n".join(used_numbers_list).encode('utf-8')
        send_document(chat_id, "used_numbers.txt", content)
        answer_callback(call["id"])
    elif data == "dl_files":
        kb = []
        for b_id, b_data in number_batches.items():
            cnt = len(b_data["numbers"])
            if cnt == 0:
                continue
            fname = b_data["filename"]
            short = fname[:18] + "…" if len(fname) > 18 else fname
            kb.append([{"text": f"⬇️ {short} ({cnt})", "icon_custom_emoji_id": "5257969839313526622",
                        "callback_data": f"dl_b_{b_id}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "back_to_admin"}])
        txt = "⬇️ Select a file to download its unused numbers:" if len(kb) > 1 else f"{PEM['no']} No unused numbers found."
        answer_callback(call["id"])
        edit_message(chat_id, msg_id, render_body_text(txt), reply_markup={"inline_keyboard": kb})
    elif data.startswith("dl_b_"):
        b_id = data[len("dl_b_"):]
        b_data = number_batches.get(b_id)
        if not b_data or not b_data["numbers"]:
            answer_callback(call["id"], "❌ No unused numbers in this file!", show_alert=True)
            return
        content = "\n".join(n["num"] for n in b_data["numbers"]).encode("utf-8")
        safe = re.sub(r'[\\/:*?"<>|\s]+', "_", b_data["filename"]).strip("_") or "file"
        send_document(chat_id, f"unused_{safe}.txt", content)
        answer_callback(call["id"])
    elif data == "dl_unused":
        unused_list = [n["num"] for b in number_batches.values() for n in b["numbers"]]
        if not unused_list:
            answer_callback(call["id"], "❌ No unused numbers found!", show_alert=True)
            return
        content = "\n".join(unused_list).encode('utf-8')
        send_document(chat_id, "unused_numbers.txt", content)
        answer_callback(call["id"])
    elif data == "lb_main":
        txt = f"━━━━━━━━━━━━━━━\n《 {PEM['admin']} <b>LEADER BOARD MENU</b> 》\n━━━━━━━━━━━━━━━\n<i>Select a category to view the top performers or history.</i>\n━━━━━━━━━━━━━━━"
        kb = [
            [{"text": "Top Referrers", "icon_custom_emoji_id": "5420145051336485498", "callback_data": "lb_top_refs"}],
            [{"text": "Top OTP Receivers", "icon_custom_emoji_id": "5353001161878182134", "callback_data": "lb_top_otps"}],
            [{"text": "Withdrawal History", "icon_custom_emoji_id": "5445221832074483553", "callback_data": "lb_w_history"}],
            [{"text": "Back to Admin", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "back_to_admin"}]]
        edit_message(chat_id, msg_id, render_body_text(txt), reply_markup={"inline_keyboard": kb})
    elif data.startswith("lb_"):
        sub = data.replace("lb_", "")
        edit_message(chat_id, msg_id, render_body_text("⌛ <i>Fetching Data...</i>"))
        num_map = {"1": "1️⃣", "2": "2️⃣", "3": "3️⃣", "4": "4️⃣", "5": "5️⃣", "6": "6️⃣", "7": "7️⃣", "8": "8️⃣", "9": "9️⃣", "0": "0️⃣"}
        def get_p_num(n): return "".join([num_map.get(c, c) for c in str(n)])
        try:
            if sub == "top_refs":
                title, field, limit, icon = "TOP 5 REFERRERS", "total_refers", 5, PEM.get('user', '👥')
                users = db.collection('users').order_by(field, direction="DESCENDING").limit(limit).stream()
                res_txt = ""
                count = 1
                for u in users:
                    d = u.to_dict()
                    if d.get(field, 0) > 0:
                        p = "└" if count == limit else "├"
                        res_txt += f"{p} {get_p_num(count)} <a href='tg://user?id={u.id}'>{u.id}</a> ➔ <b>{d.get(field,0)}</b>\n"
                        count += 1
                if not res_txt: res_txt = "└ <i>No data found.</i>\n"
            elif sub == "top_otps":
                title, field, limit, icon = "TOP 5 OTP RECEIVERS", "total_otps", 5, PEM.get('msg', '📩')
                users = db.collection('users').order_by(field, direction="DESCENDING").limit(limit).stream()
                res_txt = ""
                count = 1
                for u in users:
                    d = u.to_dict()
                    if d.get(field, 0) > 0:
                        p = "└" if count == limit else "├"
                        res_txt += f"{p} {get_p_num(count)} <a href='tg://user?id={u.id}'>{u.id}</a> ➔ <b>{d.get(field,0)}</b>\n"
                        count += 1
                if not res_txt: res_txt = "└ <i>No data found.</i>\n"
            elif sub == "w_history":
                title, limit, icon = "LAST 10 WITHDRAWALS", 10, PEM.get('money', '💸')
                ws = db.collection('withdrawals').order_by('timestamp', direction="DESCENDING").limit(limit).stream()
                res_txt = ""
                count = 1
                for w in ws:
                    d = w.to_dict()
                    s = str(d.get('status','Pending')).lower()
                    stat_icon = PEM.get('ok','✅') if s in ["approved","success"] else PEM.get('no','❌') if s=="rejected" else "⏳"
                    uid = d.get('user_id','User')
                    p = "└" if count == limit else "├"
                    res_txt += f"{p} {get_p_num(count)} <a href='tg://user?id={uid}'>{uid}</a> ➔ <b>${d.get('amount',0)} USDT</b> {stat_icon}\n"
                    count += 1
                if not res_txt: res_txt = "└ <i>No history found.</i>\n"
            final_msg = f"━━━━━━━━━━━━━━━\n{icon} <b>{title}</b>\n━━━━━━━━━━━━━━━\n{res_txt}━━━━━━━━━━━━━━━"
            kb = [[{"text": "Refresh", "icon_custom_emoji_id": "5420155432272438703", "callback_data": data}, {"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "lb_main"}]]
            edit_message(chat_id, msg_id, render_body_text(final_msg), reply_markup={"inline_keyboard": kb})
        except Exception as e:
            edit_message(chat_id, msg_id, render_body_text(f"❌ Error: {e}"), reply_markup={"inline_keyboard": [[{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "lb_main"}]]})
    elif data == "back_to_admin":
        if chat_id in user_states: del user_states[chat_id]
        edit_message(chat_id, msg_id, get_admin_text(), reply_markup=admin_panel_keyboard())
    elif data == "system_settings":
        edit_message(chat_id, msg_id, render_body_text(f"{PEM['gear']} <b>System Settings</b>\nManage advanced bot configurations below:"), reply_markup=system_settings_keyboard())
    elif data == "stex_control":
        edit_message(chat_id, msg_id, render_body_text(f"🌐 <b>StexSMS Control Panel</b>\n\nTotal API Keys: {len(bot_settings.get('stex_keys', []))}\nManage your StexSMS API Keys below:"), reply_markup=stex_control_keyboard())
    elif data == "toggle_stex_auto":
        bot_settings["stex_auto"] = not bot_settings.get("stex_auto", False)
        save_db()
        edit_message(chat_id, msg_id, render_body_text(f"🌐 <b>StexSMS Control Panel</b>\n\nTotal API Keys: {len(bot_settings.get('stex_keys', []))}\nManage your StexSMS API Keys below:"), reply_markup=stex_control_keyboard())
        answer_callback(call["id"], f"✅ StexSMS Auto Range is now {'ON' if bot_settings['stex_auto'] else 'OFF'}!", show_alert=False)
    elif data == "add_stex_key":
        user_states[chat_id] = "wait_for_add_stex_key"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the new StexSMS API Key (e.g. nxa_...):"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "stex_control"}]]})
    elif data == "view_stex_keys":
        kb = []
        for idx, key in enumerate(bot_settings.get("stex_keys", [])):
            safe_name = key[:10] + "..." if len(key)>10 else key
            kb.append([{"text": f"Delete {safe_name}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"del_nxa_{idx}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "stex_control"}])
        edit_message(chat_id, msg_id, render_body_text("🗑 <b>Select StexSMS Key to Delete:</b>"), reply_markup={"inline_keyboard": kb})
    elif data.startswith("del_nxa_"):
        idx = int(data.split("_")[2])
        if 0 <= idx < len(bot_settings.get("stex_keys", [])):
            del bot_settings["stex_keys"][idx]
            save_db()
            answer_callback(call["id"], "✅ StexSMS Key Deleted!", show_alert=True)
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "view_stex_keys", "id": call["id"]})
    elif data == "stex_search_country":
        kb = []
        for idx, c in enumerate(bot_settings.get("search_countries", [])):
            kb.append([{"text": f"Delete {c}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"del_sc_{idx}"}])
        kb.append([{"text": "Add Country Code", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "add_search_country"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "stex_control"}])
        edit_message(chat_id, msg_id, render_body_text("🌍 <b>Allowed Search Countries:</b>\nOnly these country codes will be allowed in Search Number."), reply_markup={"inline_keyboard": kb})
    elif data == "add_search_country":
        user_states[chat_id] = "wait_for_add_sc"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the Country Code (e.g. 880 or 92):"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "stex_search_country"}]]})
    elif data.startswith("del_sc_"):
        idx = int(data.split("_")[2])
        if 0 <= idx < len(bot_settings.get("search_countries", [])):
            del bot_settings["search_countries"][idx]
            save_db()
            answer_callback(call["id"], "✅ Country Deleted!", show_alert=True)
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "stex_search_country", "id": call["id"]})
    elif data == "manage_stex_srv":
        kb = []
        srvs = bot_settings.get("stex_services", {})
        apps_db = bot_settings.get("premium_apps", {})
        for srv in srvs:
            emoji_id = "5257969839313526622"
            for app_key, app_data in apps_db.items():
                if srv.upper() == app_key or srv.upper() in app_key or app_key in srv.upper():
                    if "id" in app_data:
                        emoji_id = app_data["id"]
                        break
            kb.append([{"text": f"{srv}", "icon_custom_emoji_id": emoji_id, "callback_data": f"nx_srv_{srv}"}])
        kb.append([{"text": "Add New Service", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "nx_add_srv"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "stex_control"}])
        edit_message(chat_id, msg_id, render_body_text("📦 <b>StexSMS Services Manager</b>\nManage your API-based dynamic services below:"), reply_markup={"inline_keyboard": kb})
    elif data == "nx_add_srv":
        user_states[chat_id] = "wait_nx_srv_name"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Enter Service Name (e.g. TELEGRAM):"), reply_markup=get_cancel_kb())
    elif data.startswith("nx_srv_"):
        srv = data.replace("nx_srv_", "")
        kb = []
        countries = bot_settings["stex_services"].get(srv, {})
        flags_db = bot_settings.get("premium_flags", {})
        for c in countries:
            emoji_id = "5780471598922337683"
            for flag_code, flag_data in flags_db.items():
                iso = flag_data.get("iso", "").upper()
                name = flag_data.get("name", "").upper()
                if c.upper() == iso or c.upper() == name or c.upper() in name or name in c.upper():
                    if "id" in flag_data:
                        emoji_id = flag_data["id"]
                        break
            kb.append([{"text": f"{c} ({len(countries[c])} Ranges)", "icon_custom_emoji_id": emoji_id, "callback_data": f"nx_cnt_{srv}_{c}"}])
        kb.append([{"text": "Add Country", "icon_custom_emoji_id": "5420323438508155202", "callback_data": f"nx_add_cnt_{srv}"}])
        kb.append([{"text": "Delete Service", "icon_custom_emoji_id": "5422557736330106570", "callback_data": f"nx_del_srv_{srv}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "manage_stex_srv"}])
        edit_message(chat_id, msg_id, render_body_text(f"📂 <b>Service: {srv}</b>\nManage countries for this service:"), reply_markup={"inline_keyboard": kb})
    elif data.startswith("nx_add_cnt_"):
        srv = data.replace("nx_add_cnt_", "")
        user_states[chat_id] = "wait_nx_cnt_name"
        temp_data[chat_id] = {"msg_id": msg_id, "srv": srv}
        edit_message(chat_id, msg_id, render_body_text(f"🌍 Enter Country Name for <b>{srv}</b> (e.g. BD, INDIA):"), reply_markup=get_cancel_kb())
    elif data.startswith("nx_cnt_"):
        parts = data.split("_")
        srv, cnt = parts[2], parts[3]
        ranges = bot_settings["stex_services"][srv].get(cnt, [])
        kb = []
        row = []
        for r in ranges:
            row.append({"text": f"Delete {r}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"nx_dr_{srv}_{cnt}_{r}"})
            if len(row) == 2:
                kb.append(row)
                row = []
        if row: kb.append(row)
        kb.append([{"text": "Add Range", "icon_custom_emoji_id": "5420323438508155202", "callback_data": f"nx_addr_{srv}_{cnt}"}])
        kb.append([{"text": "Delete Entire Country", "icon_custom_emoji_id": "5422557736330106570", "callback_data": f"nx_del_cnt_{srv}_{cnt}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"nx_srv_{srv}"}])
        txt = f"📍 <b>Service: {srv} | Country: {cnt}</b>\n\n<b>Total Ranges:</b> {len(ranges)}\n<i>Click on a range below to delete it, or add a new one.</i>"
        edit_message(chat_id, msg_id, render_body_text(txt), reply_markup={"inline_keyboard": kb})
    elif data.startswith("nx_addr_"):
        parts = data.split("_")
        srv, cnt = parts[2], parts[3]
        user_states[chat_id] = "wait_nx_addr"
        temp_data[chat_id] = {"msg_id": msg_id, "srv": srv, "cnt": cnt}
        edit_message(chat_id, msg_id, render_body_text(f"📝 Send the new Range for <b>{cnt}</b> (e.g. 88017):"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"nx_cnt_{srv}_{cnt}"}]]})
    elif data.startswith("nx_dr_"):
        parts = data.split("_")
        srv, cnt, rng = parts[2], parts[3], parts[4]
        if rng in bot_settings["stex_services"].get(srv, {}).get(cnt, []):
            bot_settings["stex_services"][srv][cnt].remove(rng)
            save_db()
            answer_callback(call["id"], f"✅ Range {rng} deleted!", show_alert=True)
        handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": f"nx_cnt_{srv}_{cnt}", "id": call["id"]})
    elif data.startswith("nx_del_srv_"):
        srv = data.replace("nx_del_srv_", "")
        if srv in bot_settings["stex_services"]: del bot_settings["stex_services"][srv]
        save_db()
        handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "manage_stex_srv", "id": call["id"]})
    elif data.startswith("nx_del_cnt_"):
        parts = data.split("_")
        srv, cnt = parts[3], parts[4]
        if cnt in bot_settings["stex_services"].get(srv, {}): del bot_settings["stex_services"][srv][cnt]
        save_db()
        handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": f"nx_srv_{srv}", "id": call["id"]})
    elif data == "voltx_control":
        edit_message(chat_id, msg_id, render_body_text(f"⚡ <b>Voltx Control Panel</b>\n\nTotal API Keys: {len(bot_settings.get('voltx_keys', []))}\nManage your Voltx API Keys below:"), reply_markup=voltx_control_keyboard())
    elif data == "toggle_voltx_auto":
        bot_settings["voltx_auto"] = not bot_settings.get("voltx_auto", False)
        save_db()
        edit_message(chat_id, msg_id, render_body_text(f"⚡ <b>Voltx Control Panel</b>\n\nTotal API Keys: {len(bot_settings.get('voltx_keys', []))}\nManage your Voltx API Keys below:"), reply_markup=voltx_control_keyboard())
        answer_callback(call["id"], f"✅ Voltx Auto Range is now {'ON' if bot_settings['voltx_auto'] else 'OFF'}!", show_alert=False)
    elif data == "add_voltx_key":
        user_states[chat_id] = "wait_for_add_voltx_key"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the new Voltx API Key:"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "voltx_control"}]]})
    elif data == "view_voltx_keys":
        kb = []
        for idx, key in enumerate(bot_settings.get("voltx_keys", [])):
            safe_name = key[:10] + "..." if len(key)>10 else key
            kb.append([{"text": f"Delete {safe_name}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"del_vtx_{idx}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "voltx_control"}])
        edit_message(chat_id, msg_id, render_body_text("🗑 <b>Select Voltx Key to Delete:</b>"), reply_markup={"inline_keyboard": kb})
    elif data.startswith("del_vtx_"):
        idx = int(data.split("_")[2])
        if 0 <= idx < len(bot_settings.get("voltx_keys", [])):
            del bot_settings["voltx_keys"][idx]
            save_db()
            answer_callback(call["id"], "✅ Voltx Key Deleted!", show_alert=True)
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "view_voltx_keys", "id": call["id"]})
    elif data == "voltx_search_country":
        kb = []
        for idx, c in enumerate(bot_settings.get("voltx_search_countries", [])):
            kb.append([{"text": f"Delete {c}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"del_vsc_{idx}"}])
        kb.append([{"text": "Add Country Code", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "add_voltx_search_country"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "voltx_control"}])
        edit_message(chat_id, msg_id, render_body_text("🌍 <b>Voltx Allowed Ranges:</b>\nOnly these ranges/codes will be allowed in Voltx Search Number."), reply_markup={"inline_keyboard": kb})
    elif data == "add_voltx_search_country":
        user_states[chat_id] = "wait_for_add_vsc"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the Voltx Range Code (e.g. 26134):"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "voltx_search_country"}]]})
    elif data.startswith("del_vsc_"):
        idx = int(data.split("_")[2])
        if 0 <= idx < len(bot_settings.get("voltx_search_countries", [])):
            del bot_settings["voltx_search_countries"][idx]
            save_db()
            answer_callback(call["id"], "✅ Voltx Range Deleted!", show_alert=True)
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "voltx_search_country", "id": call["id"]})
    elif data == "manage_voltx_srv":
        kb = []
        srvs = bot_settings.get("voltx_services", {})
        apps_db = bot_settings.get("premium_apps", {})
        for srv in srvs:
            emoji_id = "5257969839313526622"
            for app_key, app_data in apps_db.items():
                if srv.upper() == app_key or srv.upper() in app_key or app_key in srv.upper():
                    if "id" in app_data: emoji_id = app_data["id"]; break
            kb.append([{"text": f"{srv}", "icon_custom_emoji_id": emoji_id, "callback_data": f"vx_srv_{srv}"}])
        kb.append([{"text": "Add New Service", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "vx_add_srv"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "voltx_control"}])
        edit_message(chat_id, msg_id, render_body_text("⚡ <b>Voltx Services Manager</b>\nManage your API-based dynamic services below:"), reply_markup={"inline_keyboard": kb})
    elif data == "vx_add_srv":
        user_states[chat_id] = "wait_vx_srv_name"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Enter Service Name (e.g. TELEGRAM):"), reply_markup=get_cancel_kb())
    elif data.startswith("vx_srv_"):
        srv = data.replace("vx_srv_", "")
        kb = []
        countries = bot_settings["voltx_services"].get(srv, {})
        flags_db = bot_settings.get("premium_flags", {})
        for c in countries:
            emoji_id = "5780471598922337683"
            for flag_code, flag_data in flags_db.items():
                iso = flag_data.get("iso", "").upper()
                name = flag_data.get("name", "").upper()
                if c.upper() == iso or c.upper() == name or c.upper() in name or name in c.upper():
                    if "id" in flag_data: emoji_id = flag_data["id"]; break
            kb.append([{"text": f"{c} ({len(countries[c])} Ranges)", "icon_custom_emoji_id": emoji_id, "callback_data": f"vx_cnt_{srv}_{c}"}])
        kb.append([{"text": "Add Country", "icon_custom_emoji_id": "5420323438508155202", "callback_data": f"vx_add_cnt_{srv}"}])
        kb.append([{"text": "Delete Service", "icon_custom_emoji_id": "5422557736330106570", "callback_data": f"vx_del_srv_{srv}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "manage_voltx_srv"}])
        edit_message(chat_id, msg_id, render_body_text(f"📂 <b>Service: {srv}</b>\nManage countries for this service:"), reply_markup={"inline_keyboard": kb})
    elif data.startswith("vx_add_cnt_"):
        srv = data.replace("vx_add_cnt_", "")
        user_states[chat_id] = "wait_vx_cnt_name"
        temp_data[chat_id] = {"msg_id": msg_id, "srv": srv}
        edit_message(chat_id, msg_id, render_body_text(f"🌍 Enter Country Name for <b>{srv}</b> (e.g. BD, INDIA):"), reply_markup=get_cancel_kb())
    elif data.startswith("vx_cnt_"):
        parts = data.split("_")
        srv, cnt = parts[2], parts[3]
        ranges = bot_settings["voltx_services"][srv].get(cnt, [])
        kb = []
        row = []
        for r in ranges:
            row.append({"text": f"Delete {r}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"vx_dr_{srv}_{cnt}_{r}"})
            if len(row) == 2:
                kb.append(row)
                row = []
        if row: kb.append(row)
        kb.append([{"text": "Add Range", "icon_custom_emoji_id": "5420323438508155202", "callback_data": f"vx_addr_{srv}_{cnt}"}])
        kb.append([{"text": "Delete Entire Country", "icon_custom_emoji_id": "5422557736330106570", "callback_data": f"vx_del_cnt_{srv}_{cnt}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"vx_srv_{srv}"}])
        txt = f"📍 <b>Service: {srv} | Country: {cnt}</b>\n\n<b>Total Ranges:</b> {len(ranges)}\n<i>Click on a range below to delete it, or add a new one.</i>"
        edit_message(chat_id, msg_id, render_body_text(txt), reply_markup={"inline_keyboard": kb})
    elif data.startswith("vx_addr_"):
        parts = data.split("_")
        srv, cnt = parts[2], parts[3]
        user_states[chat_id] = "wait_vx_addr"
        temp_data[chat_id] = {"msg_id": msg_id, "srv": srv, "cnt": cnt}
        edit_message(chat_id, msg_id, render_body_text(f"📝 Send the new Range for <b>{cnt}</b> (e.g. 26134):"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"vx_cnt_{srv}_{cnt}"}]]})
    elif data.startswith("vx_dr_"):
        parts = data.split("_")
        srv, cnt, rng = parts[2], parts[3], parts[4]
        if rng in bot_settings["voltx_services"].get(srv, {}).get(cnt, []):
            bot_settings["voltx_services"][srv][cnt].remove(rng)
            save_db()
            answer_callback(call["id"], f"✅ Range {rng} deleted!", show_alert=True)
        handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": f"vx_cnt_{srv}_{cnt}", "id": call["id"]})
    elif data.startswith("vx_del_srv_"):
        srv = data.replace("vx_del_srv_", "")
        if srv in bot_settings["voltx_services"]: del bot_settings["voltx_services"][srv]
        save_db()
        handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": "manage_voltx_srv", "id": call["id"]})
    elif data.startswith("vx_del_cnt_"):
        parts = data.split("_")
        srv, cnt = parts[3], parts[4]
        if cnt in bot_settings["voltx_services"].get(srv, {}): del bot_settings["voltx_services"][srv][cnt]
        save_db()
        handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": f"vx_srv_{srv}", "id": call["id"]})
    elif data == "manage_fj":
        edit_message(chat_id, msg_id, render_body_text(f"{PEM['link']} <b>FORCE JOIN SYSTEM</b>\nManage channels below:"), reply_markup=fj_settings_keyboard())
    elif data == "toggle_fj":
        bot_settings["fj_on"] = not bot_settings["fj_on"]
        save_db()
        edit_message(chat_id, msg_id, render_body_text(f"{PEM['link']} <b>FORCE JOIN SYSTEM</b>\nManage channels below:"), reply_markup=fj_settings_keyboard())
    elif data == "add_fj":
        user_states[chat_id] = "wait_for_add_fj"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send Channel Username or Invite Link:\n<i>(Note: For private channels, use the numeric ID like -100...)</i>"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "manage_fj"}]]})
    elif data.startswith("del_fj_"):
        idx = int(data.split("_")[2])
        if 0 <= idx < len(bot_settings["fj_channels"]):
            del bot_settings["fj_channels"][idx]
            save_db()
            answer_callback(call["id"], "✅ Channel deleted!", show_alert=True)
            edit_message(chat_id, msg_id, render_body_text(f"{PEM['link']} <b>FORCE JOIN SYSTEM</b>\nManage channels below:"), reply_markup=fj_settings_keyboard())
    elif data == "manage_admins":
        edit_message(chat_id, msg_id, render_body_text(f"{PEM['user']} <b>ADMIN MANAGEMENT</b>\nManage your bot admins below:"), reply_markup=admin_settings_keyboard())
    elif data == "add_adm":
        user_states[chat_id] = "wait_for_add_adm"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the User ID of the new Admin:"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "manage_admins"}]]})
    elif data.startswith("del_adm_"):
        idx = int(data.split("_")[2])
        if 0 <= idx < len(bot_settings["admins"]):
            del bot_settings["admins"][idx]
            save_db()
            answer_callback(call["id"], "✅ Admin deleted!", show_alert=True)
            edit_message(chat_id, msg_id, render_body_text(f"{PEM['user']} <b>ADMIN MANAGEMENT</b>\nManage your bot admins below:"), reply_markup=admin_settings_keyboard())
    elif data == "manage_otp_groups":
        edit_message(chat_id, msg_id, render_body_text("🛡 <b>OTP GROUP MANAGEMENT</b>\nManage settings below:"), reply_markup=otp_groups_list_keyboard())
    elif data == "add_fw":
        user_states[chat_id] = "wait_for_add_fw_id"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the Group ID/Username to forward messages to:"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "manage_otp_groups"}]]})
    elif data.startswith("manage_fw_"):
        idx = int(data.split("_")[2])
        if 0 <= idx < len(bot_settings["fw_groups"]):
            grp_id = bot_settings["fw_groups"][idx]["chat_id"]
            edit_message(chat_id, msg_id, render_body_text(f"🛡 <b>Manage Group:</b> {grp_id}"), reply_markup=specific_fw_group_keyboard(idx))
    elif data.startswith("add_fwbtn_"):
        idx = int(data.split("_")[2])
        user_states[chat_id] = "wait_for_add_fw_btn"
        temp_data[chat_id] = {"msg_id": msg_id, "fw_idx": idx}
        edit_message(chat_id, msg_id, render_body_text("📝 Send Custom Inline Button format:\n<code>Button Text - https://link.com</code>"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"manage_fw_{idx}"}]]})
    elif data.startswith("del_fwbtn_"):
        parts = data.split("_")
        idx, b_idx = int(parts[2]), int(parts[3])
        if 0 <= idx < len(bot_settings["fw_groups"]):
            if 0 <= b_idx < len(bot_settings["fw_groups"][idx]["buttons"]):
                del bot_settings["fw_groups"][idx]["buttons"][b_idx]
                save_db()
                answer_callback(call["id"], "✅ Button deleted!", show_alert=True)
                edit_message(chat_id, msg_id, render_body_text(f"🛡 <b>Manage Group:</b> {bot_settings['fw_groups'][idx]['chat_id']}"), reply_markup=specific_fw_group_keyboard(idx))
    elif data.startswith("del_fw_"):
        idx = int(data.split("_")[2])
        if 0 <= idx < len(bot_settings["fw_groups"]):
            del bot_settings["fw_groups"][idx]
            save_db()
            answer_callback(call["id"], "✅ Group deleted!", show_alert=True)
            edit_message(chat_id, msg_id, render_body_text("🛡 <b>OTP GROUP MANAGEMENT</b>\nManage settings below:"), reply_markup=otp_groups_list_keyboard())
    elif data == "edit_otp_link":
        user_states[chat_id] = "wait_for_otp_link"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the new OTP Group Link:"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "manage_otp_groups"}]]})
    elif data == "manage_panels":
        api_count = len([p for p in bot_settings["panels"] if p.get("type") == "API Panel"])
        cpt_count = len([p for p in bot_settings["panels"] if p.get("type", "API Panel") == "Auto Captcha Panel"])
        text = f"{PEM['gear']} <b>Panel Management</b>\n\nSelect which type of panel system you want to manage:"
        kb = {"inline_keyboard": [
            [{"text": f"Manage API Panels ({api_count})", "icon_custom_emoji_id": "5336972142066047577", "callback_data": "manage_api_panels"}],
            [{"text": f"Manage Auto Captcha Panels ({cpt_count})", "icon_custom_emoji_id": "5353022963132174959", "callback_data": "manage_cpt_panels"}],
            [{"text": "Back to System", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}]]}
        edit_message(chat_id, msg_id, render_body_text(text), reply_markup=kb)
    elif data in ["manage_api_panels", "manage_cpt_panels"]:
        p_type = "API Panel" if data == "manage_api_panels" else "Auto Captcha Panel"
        p_list = [p for p in bot_settings["panels"] if p.get("type", "API Panel") == p_type]
        icon = f"{PEM['world']} API" if p_type == 'API Panel' else f"{PEM['lock']} Auto Captcha"
        text = f"{icon} <b>{p_type}s Management</b>\n\n👀 <b>Active Monitors:</b> {len(p_list)}\n\n🟢 <b>Available Providers:</b>\n"
        for p in p_list:
            status = "Monitoring" if p['status'] == 'ON' else "Stopped"
            login_state = p.get('login_status', '')
            if p['type'] == 'Auto Captcha Panel':
                conf = f" {login_state}" if login_state else f"{PEM['ok']} Configured"
            else:
                conf = f"{PEM['ok']} Configured" if p.get('api_url') else f"{PEM['no']} Not Configured"
            text += f"• {p['name']}: {PEM['ok'] if p['status']=='ON' else PEM['no']} {status} | {conf}\n"
        edit_message(chat_id, msg_id, render_body_text(text), reply_markup=typed_panels_list_keyboard(p_type))
    elif data in ["add_api_panel", "add_cpt_panel"]:
        user_states[chat_id] = "wait_for_panel_name"
        p_type = "api" if data == "add_api_panel" else "logc"
        temp_data[chat_id] = {"msg_id": msg_id, "add_type": p_type}
        edit_message(chat_id, msg_id, render_body_text("📝 Please send the name of the New Provider:"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"manage_{'api' if p_type=='api' else 'cpt'}_panels"}]]})
    elif data in ["list_del_api", "list_del_cpt"]:
        p_type = "API Panel" if data == "list_del_api" else "Auto Captcha Panel"
        kb = []
        for idx, p in enumerate(bot_settings["panels"]):
            if p.get("type", "API Panel") == p_type:
                kb.append([{"text": f"Delete {p['name']}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"do_del_pnl_{idx}"}])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"manage_{'api' if p_type=='API Panel' else 'cpt'}_panels"}])
        edit_message(chat_id, msg_id, render_body_text(f"{PEM['trash']} <b>Select a Provider to Delete:</b>"), reply_markup={"inline_keyboard": kb})
    elif data.startswith("do_del_pnl_"):
        idx = int(data.split("_")[3])
        if 0 <= idx < len(bot_settings["panels"]):
            p_type = bot_settings["panels"][idx].get("type", "API Panel")
            del bot_settings["panels"][idx]
            save_db()
            answer_callback(call["id"], "✅ Provider Deleted!", show_alert=True)
            handle_callback({"message": {"chat": {"id": chat_id}, "message_id": msg_id}, "data": f"manage_{'api' if p_type=='API Panel' else 'cpt'}_panels", "id": "internal"})
    elif data.startswith("tog_pnl_"):
        idx = int(data.split("_")[2])
        if 0 <= idx < len(bot_settings["panels"]):
            p = bot_settings["panels"][idx]
            p["status"] = "ON" if p["status"] == "OFF" else "OFF"
            save_db()
            if p["type"] == "Auto Captcha Panel":
                text = f"⚙️ <b>Configure {p['name']}</b>\n\n<b>Type:</b> {p['type']}\n<b>Status:</b> {'🟢 Monitoring' if p['status'] == 'ON' else '🔴 Stopped'}\n<b>Login Status:</b> {p.get('login_status', 'Unknown')}\n<b>Login URL:</b> <code>{p.get('login_url', 'None')}</code>\n<b>User:</b> <code>{p.get('username', 'None')}</code>"
            else:
                text = f"⚙️ <b>Configure {p['name']}</b>\n\n<b>Type:</b> {p['type']}\n<b>Status:</b> {'🟢 Monitoring' if p['status'] == 'ON' else '🔴 Stopped'}\n<b>API URL:</b> <code>{p.get('api_url', 'None')}</code>\n<b>Token:</b> <code>{p.get('token', 'None')}</code>"
            edit_message(chat_id, msg_id, render_body_text(text), reply_markup=panel_config_keyboard(idx))
    elif data.startswith("conf_pnl_"):
        idx = int(data.split("_")[2])
        if 0 <= idx < len(bot_settings["panels"]):
            p = bot_settings["panels"][idx]
            if p["type"] == "Auto Captcha Panel":
                text = f"⚙️ <b>Configure {p['name']}</b>\n\n<b>Type:</b> {p['type']}\n<b>Status:</b> {'🟢 Monitoring' if p['status'] == 'ON' else '🔴 Stopped'}\n<b>Login Status:</b> {p.get('login_status', 'Unknown')}\n<b>Login URL:</b> <code>{p.get('login_url', 'None')}</code>\n<b>User:</b> <code>{p.get('username', 'None')}</code>\n<b>Num Col:</b> {p.get('num_col_name')} (Idx: {p.get('num_col_idx')})\n<b>Msg Col:</b> {p.get('msg_col_name')} (Idx: {p.get('msg_col_idx')})"
            else:
                text = f"⚙️ <b>Configure {p['name']}</b>\n\n<b>Type:</b> {p['type']}\n<b>Status:</b> {'🟢 Monitoring' if p['status'] == 'ON' else '🔴 Stopped'}\n<b>API URL:</b> <code>{p.get('api_url', 'None')}</code>\n<b>Token:</b> <code>{p.get('token', 'None')}</code>\n<b>Full API URL:</b> <code>{p.get('full_api_url', 'None')}</code>"
            edit_message(chat_id, msg_id, render_body_text(text), reply_markup=panel_config_keyboard(idx))
    elif data.startswith("set_p_api_"):
        idx = int(data.split("_")[3])
        user_states[chat_id] = "wait_for_p_api"
        temp_data[chat_id] = {"msg_id": msg_id, "p_idx": idx}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the API URL for this provider:"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"conf_pnl_{idx}"}]]})
    elif data.startswith("set_p_tok_"):
        idx = int(data.split("_")[3])
        user_states[chat_id] = "wait_for_p_tok"
        temp_data[chat_id] = {"msg_id": msg_id, "p_idx": idx}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the Token for this provider:"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"conf_pnl_{idx}"}]]})
    elif data.startswith("set_p_fapi_"):
        idx = int(data.split("_")[3])
        user_states[chat_id] = "wait_for_p_fapi"
        temp_data[chat_id] = {"msg_id": msg_id, "p_idx": idx}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the FULL API URL (Example: http://api.com/get?key=YOUR_TOKEN&start=0):"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"conf_pnl_{idx}"}]]})
    elif data.startswith("set_p_rec_"):
        idx = int(data.split("_")[3])
        user_states[chat_id] = "wait_for_p_rec"
        temp_data[chat_id] = {"msg_id": msg_id, "p_idx": idx}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the number of records to fetch (e.g. 10).\nType <code>0</code> for Unlimited:"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": f"conf_pnl_{idx}"}]]})
    elif data.startswith("test_p_conn_"):
        idx = int(data.split("_")[3])
        p = bot_settings["panels"][idx]
        wait_msg = send_message(chat_id, render_body_text("⏳ Testing connection. Please wait..."))
        wait_msg_id = wait_msg.get("result", {}).get("message_id") if wait_msg else None
        answer_callback(call["id"])
        try:
            parsed = []
            raw_text = ""
            if p["type"] == "Auto Captcha Panel":
                sess = panel_sessions.get(idx)
                if not sess:
                    success = attempt_auto_login(p, idx)
                    if not success:
                        if wait_msg_id: delete_message(chat_id, wait_msg_id)
                        send_message(chat_id, render_body_text(f"❌ <b>Auto Login Failed!</b>\nReason: {html.escape(str(p.get('login_status', 'Unknown')))}"))
                        return
                    sess = panel_sessions.get(idx)
                login_url = p.get("login_url", "").strip()
                if not login_url.startswith("http"): login_url = "http://" + login_url
                msg_link = p.get("msg_link", "").strip()
                if not msg_link.startswith("http") and msg_link != "": msg_link = "http://" + msg_link
                check_url = msg_link if msg_link else f"{login_url.split('/login')[0]}/client/SMSCDRStats"
                parsed, raw_text = fetch_cpt_panel_cdrs(p, sess, check_url)
            else:
                full_url = p.get("full_api_url", "").strip()
                url = p.get("api_url", "").strip()
                token = p.get("token", "").strip()
                if not full_url and not url:
                    if wait_msg_id: delete_message(chat_id, wait_msg_id)
                    send_message(chat_id, render_body_text("❌ Please Set API URL or Full API URL first!"))
                    return
                urls_to_try = []
                if full_url:
                    urls_to_try.append(full_url)
                else:
                    if "{token}" in url or "{key}" in url:
                        urls_to_try.append(url.replace("{token}", token).replace("{key}", token))
                    elif "token=" in url or "key=" in url:
                        urls_to_try.append(url)
                    else:
                        sep = '&' if '?' in url else '?'
                        urls_to_try.append(f"{url}{sep}token={token}")
                        urls_to_try.append(f"{url}{sep}key={token}&start=0")
                        urls_to_try.append(f"{url}{sep}key={token}")
                parsed = []
                raw_text = ""
                headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
                for try_url in urls_to_try:
                    try:
                        res = requests.get(try_url, headers=headers, timeout=10)
                        raw_text = res.text
                        parsed = parse_panel_response(raw_text, p)
                        if parsed:
                            if not full_url and try_url != url and token:
                                p["api_url"] = try_url.replace(token, "{token}")
                                save_db()
                            break
                    except: pass
            if wait_msg_id: delete_message(chat_id, wait_msg_id)
            if parsed:
                txt = f"✅ <b>Connection Successful!</b>\n\n🎯 <b>Parsed Data Sample (Max 3):</b>\n\n"
                for i, sample in enumerate(parsed[:3]):
                    num = sample['number']
                    msg = sample['message']
                    otp = sample['otp']
                    detected_app = detect_service(msg)
                    app_name = detected_app if detected_app else p.get("name", "Unknown")
                    app_full_name, prem_app_html = get_service_info_html(app_name, msg)
                    txt += f"<b>{i+1}.</b> {prem_app_html} <b>{app_full_name}</b>\n"
                    txt += f"📱 Number: <code>{num}</code>\n"
                    txt += f"📝 Full Msg: <code>{html.escape(msg)}</code>\n"
                    txt += f"🔐 OTP: <code>{otp}</code>\n"
                    txt += "➖" * 12 + "\n"
                send_message(chat_id, render_body_text(txt))
            else:
                if p["type"] == "Auto Captcha Panel":
                    try:
                        soup = BeautifulSoup(raw_text, 'html.parser')
                        tables = soup.find_all('table')
                        if tables:
                            full_table_data = "🔍 FULL TABLE DATA (A-Z)\n" + "="*50 + "\n\n"
                            for t_idx, table in enumerate(tables):
                                full_table_data += f"--- Table {t_idx+1} ---\n"
                                rows = table.find_all('tr')
                                for r_idx, row in enumerate(rows):
                                    cols = row.find_all(['th', 'td'])
                                    col_texts = [f"[{c_idx+1}] {c.get_text(separator=' ', strip=True)}" for c_idx, c in enumerate(cols)]
                                    full_table_data += f"Row {r_idx+1}: {' | '.join(col_texts)}\n"
                                full_table_data += "\n" + "="*50 + "\n"
                            send_document(chat_id, f"Full_Panel_Data_{idx}.txt", full_table_data.encode('utf-8'))
                            fail_txt = f"⚠️ <b>Connected, but couldn't parse OTP data!</b>\n\n<i>আমি ওই লিংকের সম্পূর্ণ (A-Z) ডাটা একটি Text File এ পাঠিয়েছি। ফাইলটি ওপেন করে সঠিক Column Number (যেমন: [1], [3]) চেক করে প্যানেলে আপডেট করে নাও।</i>"
                            send_message(chat_id, render_body_text(fail_txt))
                        else:
                            send_message(chat_id, render_body_text(f"⚠️ <b>Connected, but no HTML Table found!</b>\nMake sure the message link is correct."))
                    except Exception as e:
                        send_message(chat_id, render_body_text(f"❌ <b>Error parsing HTML:</b> {html.escape(str(e))}"))
                else:
                    safe_html = html.escape(str(raw_text)[:300])
                    send_message(chat_id, render_body_text(f"⚠️ <b>Connected, but couldn't find/parse OTP data.</b>\n\n<i>Make sure your API config is correct.</i>\n\nRaw HTML/Data (excerpt):\n<code>{safe_html}...</code>"))
        except Exception as e:
            if wait_msg_id: delete_message(chat_id, wait_msg_id)
            send_message(chat_id, render_body_text(f"❌ <b>Connection Failed!</b>\nError: {html.escape(str(e))}"))
    elif data == "dxa_control":
        if chat_id in user_states: del user_states[chat_id]
        edit_message(chat_id, msg_id, render_body_text(dxa_panel_text()), reply_markup=dxa_control_keyboard())
    elif data == "dxa_toggle_w":
        bot_settings["withdraw_on"] = not bot_settings["withdraw_on"]
        save_db()
        edit_message(chat_id, msg_id, render_body_text(dxa_panel_text()), reply_markup=dxa_control_keyboard())
    elif data == "manage_w_methods":
        edit_message(chat_id, msg_id, render_body_text("💳 <b>WITHDRAWAL METHODS</b>\n\nManage your withdrawal methods below:"), reply_markup=w_methods_keyboard())
    elif data == "add_wm":
        user_states[chat_id] = "wait_for_add_wm"
        temp_data[chat_id] = {"msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text("📝 Send the name of the new Withdrawal Method:"), reply_markup={"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "manage_w_methods"}]]})
    elif data.startswith("del_wm_"):
        idx = int(data.split("_")[2])
        if 0 <= idx < len(bot_settings["w_methods"]):
            del bot_settings["w_methods"][idx]
            save_db()
            answer_callback(call["id"], "✅ Method deleted!", show_alert=True)
            edit_message(chat_id, msg_id, render_body_text("💳 <b>WITHDRAWAL METHODS</b>\n\nManage your withdrawal methods below:"), reply_markup=w_methods_keyboard())
    elif data.startswith("dxa_"):
        key = data.replace("dxa_", "")
        key_map = {"min_w": "min_withdraw", "otp_r": "otp_reward", "ref_r": "refer_reward", "cool": "cooldown", "num_req": "num_req", "num_share": "num_share", "sup_link": "support_link", "w_group": "w_group", "life": "number_active_seconds", "rep_int": "live_report_minutes", "lb_h": "lb_hours", "daily_base": "daily_bonus_base", "daily_step": "daily_bonus_step", "daily_cap": "daily_bonus_cap"}
        if key in key_map:
            temp_data[chat_id] = {"msg_id": msg_id, "key": key_map[key]}
            user_states[chat_id] = "set_dxa"
            cancel_kb = {"inline_keyboard": [[{"text": "Cancel", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "cancel_dxa_edit"}]]}
            edit_message(chat_id, msg_id, render_body_text(f"📝 Please send the new value for <code>{key_map[key]}</code>:"), reply_markup=cancel_kb)
            answer_callback(call["id"])
    elif data == "back_to_services":
        local_srvs = set([b["service"] for b in number_batches.values() if b["numbers"]])
        stex_srvs = set(bot_settings.get("stex_services", {}).keys())
        voltx_srvs = set(bot_settings.get("voltx_services", {}).keys())
        firstroot_srvs = set(bot_settings.get("firstroot_services", {}).keys())
        zenex_srvs = set(bot_settings.get("zenex_services", {}).keys())
        all_services = local_srvs.union(stex_srvs).union(voltx_srvs).union(firstroot_srvs).union(zenex_srvs)
        if not all_services:
            answer_callback(call["id"], "❌ No numbers or services available!", show_alert=True)
            return
        c_msg = bot_settings["custom_messages"].get("get_number", {})
        txt = render_body_text(c_msg.get("text", f"{PEM['pin']} Select Service"))
        apps_db = bot_settings.get("premium_apps", {})
        kb = []
        temp_row = []
        for s in all_services:
            emoji_id = "5352694861990501856" 
            for app_key, app_data in apps_db.items():
                if s.upper() == app_key or s.upper() in app_key or app_key in s.upper():
                    if "id" in app_data:
                        emoji_id = app_data["id"]
                        break
            temp_row.append({"text": f"{s}", "icon_custom_emoji_id": emoji_id, "callback_data": f"g_s_{s}"})
            if len(temp_row) == 2:
                kb.append(temp_row)
                temp_row = []
        if temp_row:
            kb.append(temp_row)
        for b in c_msg.get("buttons", []): 
            b_copy = b.copy()
            kb.append([b_copy])
        kb.append([{"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}])
        edit_message(chat_id, msg_id, txt, reply_markup={"inline_keyboard": kb})
    elif data.startswith("g_s_"):
        service = data.split("g_s_")[1]
        local_cnts = set([b["country"] for b in number_batches.values() if b["service"] == service and b["numbers"]])
        stex_cnts = set(bot_settings.get("stex_services", {}).get(service, {}).keys())
        voltx_cnts = set(bot_settings.get("voltx_services", {}).get(service, {}).keys())
        firstroot_cnts = set(bot_settings.get("firstroot_services", {}).get(service, {}).keys())
        zenex_cnts = set(bot_settings.get("zenex_services", {}).get(service, {}).keys())
        all_countries = local_cnts.union(stex_cnts).union(voltx_cnts).union(firstroot_cnts).union(zenex_cnts)
        c_msg = bot_settings["custom_messages"].get("select_country", {})
        raw_txt = c_msg.get("text", "📌 Select a country for {service}:").replace("{service}", service)
        txt = render_body_text(raw_txt)
        flags_db = bot_settings.get("premium_flags", {})
        kb = []
        temp_row = []
        for c in all_countries:
            emoji_id = "5780471598922337683"
            for flag_code, flag_data in flags_db.items():
                iso = flag_data.get("iso", "").upper()
                name = flag_data.get("name", "").upper()
                if c.upper() == iso or c.upper() == name or c.upper() in name or name in c.upper():
                    if "id" in flag_data:
                        emoji_id = flag_data["id"]
                        break
            temp_row.append({"text": f"{c}", "icon_custom_emoji_id": emoji_id, "callback_data": f"g_c_{service}_{c}"})
            if len(temp_row) == 2:
                kb.append(temp_row)
                temp_row = []
        if temp_row:
            kb.append(temp_row)
        for b in c_msg.get("buttons", []): 
            b_copy = b.copy()
            kb.append([b_copy])
        kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "back_to_services"}])
        edit_message(chat_id, msg_id, txt, reply_markup={"inline_keyboard": kb})
        return
    elif data.startswith("g_c_"):
        parts = data.split("_")
        service = parts[2]
        country = parts[3]
        stock_picked = pick_stock_numbers(chat_id, bot_settings.get("num_req", 1), service=service, country=country)
        if not stock_picked:
            stex_srv_data = bot_settings.get("stex_services", {}).get(service, {}).get(country)
            voltx_srv_data = bot_settings.get("voltx_services", {}).get(service, {}).get(country)
            firstroot_srv_data = bot_settings.get("firstroot_services", {}).get(service, {}).get(country)
            zenex_srv_data = bot_settings.get("zenex_services", {}).get(service, {}).get(country)
            target_range = None
            is_voltx = False
            is_firstroot = False
            is_zenex = False
            if zenex_srv_data and len(zenex_srv_data) > 0:
                target_range = random.choice(zenex_srv_data)
                is_zenex = True
            elif voltx_srv_data and len(voltx_srv_data) > 0:
                target_range = random.choice(voltx_srv_data)
                is_voltx = True
            elif firstroot_srv_data and len(firstroot_srv_data) > 0:
                target_range = random.choice(firstroot_srv_data)
                is_firstroot = True
            elif stex_srv_data and len(stex_srv_data) > 0:
                target_range = random.choice(stex_srv_data)
            if target_range:
                user_cooldowns[chat_id] = 0
                flag = "_zenex" if is_zenex else "_vtx" if is_voltx else "_fr" if is_firstroot else ""
                edit_message(chat_id, msg_id, render_body_text("⌛ <i>Processing... Finding Number...</i>"))
                fetched_nums = []
                req_count = bot_settings.get("num_req", 1)
                if is_zenex:
                    zenex_keys = bot_settings.get("zenex_keys", [])
                    for _ in range(req_count):
                        if len(fetched_nums) >= req_count:
                            break
                        for api_key in zenex_keys:
                            try:
                                range_for_zenex = target_range
                                if not range_for_zenex.endswith("XXX") and not range_for_zenex.endswith("X"):
                                    range_for_zenex = range_for_zenex + "XXX"
                                headers = {"mapikey": api_key}
                                payload = {"range": range_for_zenex, "is_national": False, "remove_plus": False}
                                res = requests.post(f"{ZENEX_BASE_URL}/getnum", json=payload, headers=headers, timeout=15)
                                resp_data = res.json()
                                if resp_data.get("meta", {}).get("code") == 200 and resp_data.get("data"):
                                    num_str = str(resp_data["data"].get("full_number", "")).replace("+", "")
                                    if not num_str:
                                        num_str = str(resp_data["data"].get("number", "")).replace("+", "")
                                    if num_str:
                                        fetched_nums.append(num_str)
                                        total_assigned_stats += 1
                                        break
                            except Exception as e:
                                continue
                if len(fetched_nums) < req_count and is_voltx:
                    voltx_keys = bot_settings.get("voltx_keys", [])
                    for _ in range(req_count - len(fetched_nums)):
                        for api_key in voltx_keys:
                            try:
                                headers = {"mauthapi": api_key}
                                res = requests.post(f"{VOLTX_BASE_URL}/getnum", json={"rid": target_range}, headers=headers, timeout=10)
                                resp_data = res.json()
                                if resp_data.get("meta", {}).get("code") == 200 and resp_data.get("data"):
                                    num_str = str(resp_data["data"].get("no_plus_number", "")).replace("+", "")
                                    if not num_str:
                                        num_str = str(resp_data["data"].get("national_number", ""))
                                    fetched_nums.append(num_str)
                                    voltx_assigned_numbers[num_str] = chat_id
                                    total_assigned_stats += 1
                                    break
                            except:
                                continue
                if len(fetched_nums) < req_count and is_firstroot:
                    firstroot_keys = bot_settings.get("firstroot_keys", [])
                    used_fr_numbers = set()
                    for _ in range(req_count - len(fetched_nums)):
                        for api_key in firstroot_keys:
                            try:
                                num_str, used_fr_numbers = fetch_firstroot_number(api_key, target_range, used_fr_numbers)
                                if num_str:
                                    fetched_nums.append(num_str)
                                    total_assigned_stats += 1
                                    break
                            except:
                                continue
                if len(fetched_nums) < req_count:
                    stex_keys = bot_settings.get("stex_keys", [])
                    for _ in range(req_count - len(fetched_nums)):
                        for api_key in stex_keys:
                            try:
                                headers = {"mauthapi": api_key}
                                res = requests.post(f"{STEX_BASE_URL}/getnum", json={"rid": target_range}, headers=headers, timeout=10)
                                data = res.json()
                                if data.get("meta", {}).get("code") == 200 and data.get("data"):
                                    num_str = str(data["data"].get("no_plus_number", "")).replace("+", "")
                                    if not num_str:
                                        num_str = str(data["data"].get("national_number", ""))
                                    fetched_nums.append(num_str)
                                    stex_assigned_numbers[num_str] = chat_id
                                    total_assigned_stats += 1
                                    break
                            except:
                                continue
                if not fetched_nums:
                    answer_callback(call["id"], "❌ Number out of stock! Try another country.", show_alert=True)
                    delete_message(chat_id, msg_id)
                    return
                save_db()
                kb = []
                app_full_name, _ = get_service_info_html(service)
                emoji_id_srv = "5337302974806922068"
                for app_key, app_data in bot_settings.get("premium_apps", {}).items():
                    if service.upper() == app_key or service.upper() in app_key or app_key in service.upper():
                        if "id" in app_data:
                            emoji_id_srv = app_data["id"]
                            break
                kb.append([{"text": f"{app_full_name}", "icon_custom_emoji_id": emoji_id_srv, "callback_data": "ignore"}])
                flags_db = bot_settings.get("premium_flags", {})
                country_emoji_html = ""
                for num in fetched_nums:
                    char_flag, iso = get_flag_and_code(num)
                    display_num = f"+{num}" if not str(num).startswith("+") else str(num)
                    flag_emoji_id = "5780471598922337683"
                    for flag_code, flag_data in flags_db.items():
                        if iso == flag_data.get("iso"):
                            if "id" in flag_data:
                                flag_emoji_id = flag_data["id"]
                                country_emoji_html = f'<tg-emoji emoji-id="{flag_emoji_id}">{flag_data["char"]}</tg-emoji>'
                            break
                    if not country_emoji_html:
                        country_emoji_html = char_flag
                    kb.append([{"text": f"{display_num}", "icon_custom_emoji_id": flag_emoji_id, "copy_text": {"text": display_num}}])
                flag = "_zenex" if is_zenex else "_vtx" if is_voltx else "_fr" if is_firstroot else ""
                kb.append([{"text": "Change Number", "icon_custom_emoji_id": "5465368548702446780", "callback_data": f"c_n_s_{target_range}_{service}{flag}"}])
                c_btns = bot_settings["custom_messages"].get("get_number", {}).get("buttons", [])
                for c_b in c_btns:
                    b_copy = c_b.copy()
                    kb.append([b_copy])
                kb.append([{"text": "Change Country", "icon_custom_emoji_id": "5305517382138112561", "callback_data": f"g_s_{service}"}])
                kb.append([{"text": "OTP Group", "icon_custom_emoji_id": "5190447043545438788", "url": bot_settings["otp_link"]}])
                text_numbers = render_body_text(build_number_card(country_emoji_html, service))
                expire_previous_number(chat_id)
                msg_res = send_message(chat_id, text_numbers, reply_markup={"inline_keyboard": kb})
                if msg_res and "result" in msg_res:
                    user_active_sessions[chat_id] = {"assigned_at": time.time(), 
                        "msg_id": msg_res["result"]["message_id"],
                        "nums": fetched_nums
                    }
                return
            else:
                answer_callback(call["id"], "❌ No numbers available for this service!", show_alert=True)
                return

        fetched_nums = []
        session_rewards = {}
        for num_str, rw in stock_picked:
            fetched_nums.append(num_str)
            session_rewards[num_str] = rw
        if not fetched_nums:
            answer_callback(call["id"], "❌ You have already taken all numbers or stock is empty!", show_alert=True)
            if data.startswith("c_n_"):
                delete_message(chat_id, msg_id)
            return
        app_full_name, _ = get_service_info_html(service)
        emoji_id = "5337302974806922068"
        apps_db = bot_settings.get("premium_apps", {})
        for app_key, app_data in apps_db.items():
            if service.upper() == app_key or service.upper() in app_key or app_key in service.upper():
                if "id" in app_data:
                    emoji_id = app_data["id"]
                    break
        kb = [[{"text": f"{app_full_name}", "icon_custom_emoji_id": emoji_id, "callback_data": "ignore"}]]
        flags_db = bot_settings.get("premium_flags", {})
        country_emoji_html = ""
        for num in fetched_nums:
            char_flag, iso = get_flag_and_code(num)
            display_num = f"+{num}" if not num.startswith("+") else num
            flag_emoji_id = "5780471598922337683"
            for flag_code, flag_data in flags_db.items():
                if iso == flag_data.get("iso"):
                    if "id" in flag_data:
                        flag_emoji_id = flag_data["id"]
                        country_emoji_html = f'<tg-emoji emoji-id="{flag_emoji_id}">{flag_data["char"]}</tg-emoji>'
                    break
            if not country_emoji_html:
                country_emoji_html = char_flag
            kb.append([{"text": f"{display_num}", "icon_custom_emoji_id": flag_emoji_id, "copy_text": {"text": display_num}}])
        kb.append([{"text": "Change Number", "icon_custom_emoji_id": "5465368548702446780", "callback_data": f"c_n_{service}_{country}"}])
        c_btns = bot_settings["custom_messages"].get("get_number", {}).get("buttons", [])
        for c_b in c_btns:
            b_copy = c_b.copy()
            kb.append([b_copy])
        kb.append([{"text": "Change Country", "icon_custom_emoji_id": "5305517382138112561", "callback_data": f"g_s_{service}"}])
        kb.append([{"text": "OTP Group", "icon_custom_emoji_id": "5190447043545438788", "url": bot_settings["otp_link"]}])
        text_numbers = render_body_text(build_number_card(country_emoji_html, service))
        expire_previous_number(chat_id)
        msg_res = send_message(chat_id, text_numbers, reply_markup={"inline_keyboard": kb})
        if msg_res and "result" in msg_res:
            user_active_sessions[chat_id] = {"assigned_at": time.time(), 
                "msg_id": msg_res["result"]["message_id"],
                "nums": fetched_nums,
                "rewards": session_rewards
            }
        return
    elif data.startswith("c_n_s_"):
        is_voltx_req = data.endswith("_vtx")
        is_firstroot_req = data.endswith("_fr")
        is_zenex_req = data.endswith("_zenex")
        clean_data = data[:-4] if is_voltx_req else data[:-3] if is_firstroot_req else data[:-6] if is_zenex_req else data
        parts_s = clean_data.split("_", 4)
        query = parts_s[3] if len(parts_s) > 3 else ""
        service_from_cb = parts_s[4] if len(parts_s) > 4 else None
        allowed_countries = bot_settings.get("search_countries", [])
        voltx_allowed = bot_settings.get("voltx_search_countries", [])
        firstroot_allowed = bot_settings.get("firstroot_search_countries", [])
        zenex_allowed = bot_settings.get("zenex_search_countries", [])
        is_stex_allowed = any(query.startswith(c) for c in allowed_countries) if allowed_countries else False
        is_voltx_allowed = any(query.startswith(c) for c in voltx_allowed) if voltx_allowed else False
        is_firstroot_allowed = any(query.startswith(c) for c in firstroot_allowed) if firstroot_allowed else False
        is_zenex_allowed = any(query.startswith(c) for c in zenex_allowed) if zenex_allowed else False
        if is_zenex_req:
            zenex_keys = bot_settings.get("zenex_keys", [])
            if zenex_keys:
                edit_message(chat_id, msg_id, render_body_text("⌛ <i>Fetching number from Zenex...</i>"))
                for api_key in zenex_keys:
                    try:
                        range_for_zenex = query
                        if not range_for_zenex.endswith("XXX") and not range_for_zenex.endswith("X"):
                            range_for_zenex = range_for_zenex + "XXX"
                        headers = {"mapikey": api_key}
                        payload = {"range": range_for_zenex, "is_national": False, "remove_plus": False}
                        res = requests.post(f"{ZENEX_BASE_URL}/getnum", json=payload, headers=headers, timeout=15)
                        resp_data = res.json()
                        if resp_data.get("meta", {}).get("code") == 200 and resp_data.get("data"):
                            num_str = str(resp_data["data"].get("full_number", "")).replace("+", "")
                            if not num_str:
                                num_str = str(resp_data["data"].get("number", "")).replace("+", "")
                            if num_str:
                                fetched_nums = [num_str]
                                kb = []
                                if service_from_cb:
                                    app_full_name, _ = get_service_info_html(service_from_cb)
                                    emoji_id_srv = "5337302974806922068"
                                    for app_key, app_data in bot_settings.get("premium_apps", {}).items():
                                        if service_from_cb.upper() == app_key or service_from_cb.upper() in app_key or app_key in service_from_cb.upper():
                                            if "id" in app_data: 
                                                emoji_id_srv = app_data["id"]
                                                break
                                    kb.append([{"text": f"{app_full_name}", "icon_custom_emoji_id": emoji_id_srv, "callback_data": "ignore"}])
                                flags_db = bot_settings.get("premium_flags", {})
                                country_emoji_html = ""
                                for num in fetched_nums:
                                    char_flag, iso = get_flag_and_code(num)
                                    display_num = f"+{num}" if not str(num).startswith("+") else str(num)
                                    flag_emoji_id = "5780471598922337683"
                                    for flag_code, flag_data in flags_db.items():
                                        if iso == flag_data.get("iso"):
                                            if "id" in flag_data: 
                                                flag_emoji_id = flag_data["id"]
                                                country_emoji_html = f'<tg-emoji emoji-id="{flag_emoji_id}">{flag_data["char"]}</tg-emoji>'
                                            break
                                    if not country_emoji_html: 
                                        country_emoji_html = char_flag
                                    kb.append([{"text": f"{display_num}", "icon_custom_emoji_id": flag_emoji_id, "copy_text": {"text": display_num}}])
                                kb.append([{"text": "Change Number", "icon_custom_emoji_id": "5465368548702446780", "callback_data": f"c_n_s_{query}{f'_{service_from_cb}' if service_from_cb else ''}_zenex"}])
                                c_btns = bot_settings["custom_messages"].get("search_number", {}).get("buttons", [])
                                for c_b in c_btns: 
                                    b_copy = c_b.copy()
                                    kb.append([b_copy])
                                if service_from_cb:
                                    kb.append([{"text": "Change Country", "icon_custom_emoji_id": "5305517382138112561", "callback_data": f"g_s_{service_from_cb}"}])
                                kb.append([{"text": "OTP Group", "icon_custom_emoji_id": "5190447043545438788", "url": bot_settings["otp_link"]}])
                                text_numbers = render_body_text(build_number_card(country_emoji_html, service_from_cb))
                                expire_previous_number(chat_id)
                                msg_res = send_message(chat_id, text_numbers, reply_markup={"inline_keyboard": kb})
                                if msg_res and "result" in msg_res:
                                    user_active_sessions[chat_id] = {"assigned_at": time.time(), 
                                        "msg_id": msg_res["result"]["message_id"],
                                        "nums": fetched_nums
                                    }
                                return
                    except Exception as e:
                        continue
            answer_callback(call["id"], "❌ No number available from Zenex for this range!", show_alert=True)
            delete_message(chat_id, msg_id)
            return
        if is_firstroot_req:
            firstroot_keys = bot_settings.get("firstroot_keys", [])
            if firstroot_keys:
                edit_message(chat_id, msg_id, render_body_text("⌛ <i>Fetching number from FirstRoot...</i>"))
                used_fr_numbers = set()
                for api_key in firstroot_keys:
                    try:
                        num_str, used_fr_numbers = fetch_firstroot_number(api_key, query, used_fr_numbers)
                        if num_str:
                            fetched_nums = [num_str]
                            kb = []
                            if service_from_cb:
                                app_full_name, _ = get_service_info_html(service_from_cb)
                                emoji_id_srv = "5337302974806922068"
                                for app_key, app_data in bot_settings.get("premium_apps", {}).items():
                                    if service_from_cb.upper() == app_key or service_from_cb.upper() in app_key or app_key in service_from_cb.upper():
                                        if "id" in app_data: 
                                            emoji_id_srv = app_data["id"]
                                            break
                                kb.append([{"text": f"{app_full_name}", "icon_custom_emoji_id": emoji_id_srv, "callback_data": "ignore"}])
                            flags_db = bot_settings.get("premium_flags", {})
                            country_emoji_html = ""
                            for num in fetched_nums:
                                char_flag, iso = get_flag_and_code(num)
                                display_num = f"+{num}" if not str(num).startswith("+") else str(num)
                                flag_emoji_id = "5780471598922337683"
                                for flag_code, flag_data in flags_db.items():
                                    if iso == flag_data.get("iso"):
                                        if "id" in flag_data: 
                                            flag_emoji_id = flag_data["id"]
                                            country_emoji_html = f'<tg-emoji emoji-id="{flag_emoji_id}">{flag_data["char"]}</tg-emoji>'
                                        break
                                if not country_emoji_html: 
                                    country_emoji_html = char_flag
                                kb.append([{"text": f"{display_num}", "icon_custom_emoji_id": flag_emoji_id, "copy_text": {"text": display_num}}])
                            kb.append([{"text": "Change Number", "icon_custom_emoji_id": "5465368548702446780", "callback_data": f"c_n_s_{query}{f'_{service_from_cb}' if service_from_cb else ''}_fr"}])
                            c_btns = bot_settings["custom_messages"].get("search_number", {}).get("buttons", [])
                            for c_b in c_btns: 
                                b_copy = c_b.copy()
                                kb.append([b_copy])
                            if service_from_cb:
                                kb.append([{"text": "Change Country", "icon_custom_emoji_id": "5305517382138112561", "callback_data": f"g_s_{service_from_cb}"}])
                            kb.append([{"text": "OTP Group", "icon_custom_emoji_id": "5190447043545438788", "url": bot_settings["otp_link"]}])
                            text_numbers = render_body_text(build_number_card(country_emoji_html, service_from_cb))
                            expire_previous_number(chat_id)
                            msg_res = send_message(chat_id, text_numbers, reply_markup={"inline_keyboard": kb})
                            if msg_res and "result" in msg_res:
                                user_active_sessions[chat_id] = {"assigned_at": time.time(), 
                                    "msg_id": msg_res["result"]["message_id"],
                                    "nums": fetched_nums
                                }
                            return
                    except:
                        continue
            answer_callback(call["id"], "❌ No number available from FirstRoot for this range!", show_alert=True)
            delete_message(chat_id, msg_id)
            return
        if not is_voltx_req and not is_firstroot_req and not is_zenex_req and not is_stex_allowed and not is_voltx_allowed and not is_firstroot_allowed and not is_zenex_allowed:
            answer_callback(call["id"], "❌ This country code is not allowed for search!", show_alert=True)
            return
        edit_message(chat_id, msg_id, render_body_text("⌛ <i>Processing... Finding Number...</i>"))
        wait_msg_id = msg_id
        stock_picked = pick_stock_numbers(chat_id, bot_settings.get("num_req", 1), prefix=query)
        fetched_nums = []
        session_rewards = {}
        if not stock_picked:
            api_found = False
            req_count = bot_settings.get("num_req", 1)
            if is_voltx_allowed or is_voltx_req:
                voltx_keys = bot_settings.get("voltx_keys", [])
                for _ in range(req_count):
                    if len(fetched_nums) >= req_count: break
                    for api_key in voltx_keys:
                        try:
                            headers = {"mauthapi": api_key}
                            payload = {"rid": query}
                            res = requests.post(f"{VOLTX_BASE_URL}/getnum", json=payload, headers=headers, timeout=10)
                            resp_data = res.json()
                            if resp_data.get("meta", {}).get("code") == 200 and resp_data.get("data"):
                                num_str = str(resp_data["data"].get("no_plus_number", "")).replace("+", "")
                                if not num_str: num_str = str(resp_data["data"].get("national_number", ""))
                                fetched_nums.append(num_str)
                                voltx_assigned_numbers[num_str] = chat_id 
                                api_found = True
                                total_assigned_stats += 1
                                is_voltx_req = True
                                break
                        except: continue
            if len(fetched_nums) < req_count and (is_firstroot_allowed and not is_voltx_req and not is_firstroot_req):
                firstroot_keys = bot_settings.get("firstroot_keys", [])
                used_fr_numbers = set()
                for _ in range(req_count - len(fetched_nums)):
                    for api_key in firstroot_keys:
                        try:
                            num_str, used_fr_numbers = fetch_firstroot_number(api_key, query, used_fr_numbers)
                            if num_str:
                                fetched_nums.append(num_str)
                                total_assigned_stats += 1
                                break
                        except:
                            continue
            if len(fetched_nums) < req_count and (is_zenex_allowed and not is_voltx_req and not is_firstroot_req and not is_zenex_req):
                zenex_keys = bot_settings.get("zenex_keys", [])
                for _ in range(req_count - len(fetched_nums)):
                    for api_key in zenex_keys:
                        try:
                            range_for_zenex = query
                            if not range_for_zenex.endswith("XXX") and not range_for_zenex.endswith("X"):
                                range_for_zenex = range_for_zenex + "XXX"
                            headers = {"mapikey": api_key}
                            payload = {"range": range_for_zenex, "is_national": False, "remove_plus": False}
                            res = requests.post(f"{ZENEX_BASE_URL}/getnum", json=payload, headers=headers, timeout=15)
                            resp_data = res.json()
                            if resp_data.get("meta", {}).get("code") == 200 and resp_data.get("data"):
                                num_str = str(resp_data["data"].get("full_number", "")).replace("+", "")
                                if not num_str:
                                    num_str = str(resp_data["data"].get("number", "")).replace("+", "")
                                if num_str:
                                    fetched_nums.append(num_str)
                                    total_assigned_stats += 1
                                    break
                        except:
                            continue
            if len(fetched_nums) < req_count and (is_stex_allowed and not is_voltx_req and not is_firstroot_req and not is_zenex_req):
                stex_keys = bot_settings.get("stex_keys", [])
                for _ in range(req_count - len(fetched_nums)):
                    for api_key in stex_keys:
                        try:
                            headers = {"mauthapi": api_key}
                            res = requests.post(f"{STEX_BASE_URL}/getnum", json={"rid": query}, headers=headers, timeout=10)
                            resp_data = res.json()
                            if resp_data.get("meta", {}).get("code") == 200 and resp_data.get("data"):
                                num_str = str(resp_data["data"].get("no_plus_number", "")).replace("+", "")
                                if not num_str: num_str = str(resp_data["data"].get("national_number", ""))
                                fetched_nums.append(num_str)
                                stex_assigned_numbers[num_str] = chat_id 
                                api_found = True
                                total_assigned_stats += 1
                                break
                        except: continue
            if not fetched_nums:
                answer_callback(call["id"], "❌ Number out of stock!", show_alert=True)
                delete_message(chat_id, wait_msg_id)
                return
            save_db()
        else:
            for num_str, rw in stock_picked:
                fetched_nums.append(num_str)
                session_rewards[num_str] = rw
        kb = []
        if service_from_cb:
            app_full_name, _ = get_service_info_html(service_from_cb)
            emoji_id_srv = "5337302974806922068"
            for app_key, app_data in bot_settings.get("premium_apps", {}).items():
                if service_from_cb.upper() == app_key or service_from_cb.upper() in app_key or app_key in service_from_cb.upper():
                    if "id" in app_data: emoji_id_srv = app_data["id"]; break
            kb.append([{"text": f"{app_full_name}", "icon_custom_emoji_id": emoji_id_srv, "callback_data": "ignore"}])
        flags_db = bot_settings.get("premium_flags", {})
        country_emoji_html = ""
        for num in fetched_nums:
            char_flag, iso = get_flag_and_code(num)
            display_num = f"+{num}" if not str(num).startswith("+") else str(num)
            flag_emoji_id = "5780471598922337683"
            for flag_code, flag_data in flags_db.items():
                if iso == flag_data.get("iso"):
                    if "id" in flag_data: 
                        flag_emoji_id = flag_data["id"]
                        country_emoji_html = f'<tg-emoji emoji-id="{flag_emoji_id}">{flag_data["char"]}</tg-emoji>'
                    break
            if not country_emoji_html: country_emoji_html = char_flag
            kb.append([{"text": f"{display_num}", "icon_custom_emoji_id": flag_emoji_id, "copy_text": {"text": display_num}}])
        vtx_ext = "_vtx" if is_voltx_req else ""
        fr_ext = "_fr" if is_firstroot_req else ""
        zenex_ext = "_zenex" if is_zenex_req else ""
        srv_ext = f"_{service_from_cb}" if service_from_cb else ""
        kb.append([{"text": "Change Number", "icon_custom_emoji_id": "5465368548702446780", "callback_data": f"c_n_s_{query}{srv_ext}{vtx_ext}{fr_ext}{zenex_ext}"}])
        c_btns = bot_settings["custom_messages"].get("search_number", {}).get("buttons", [])
        for c_b in c_btns: 
            b_copy = c_b.copy()
            kb.append([b_copy])
        if service_from_cb:
            kb.append([{"text": "Change Country", "icon_custom_emoji_id": "5305517382138112561", "callback_data": f"g_s_{service_from_cb}"}])
        kb.append([{"text": "OTP Group", "icon_custom_emoji_id": "5190447043545438788", "url": bot_settings["otp_link"]}])
        text_numbers = render_body_text(build_number_card(country_emoji_html, service_from_cb))
        expire_previous_number(chat_id)
        msg_res = send_message(chat_id, text_numbers, reply_markup={"inline_keyboard": kb})
        if msg_res and "result" in msg_res:
            user_active_sessions[chat_id] = {"assigned_at": time.time(), 
                "msg_id": msg_res["result"]["message_id"],
                "nums": fetched_nums,
                "rewards": session_rewards
            }
        return
    elif data.startswith("c_n_"):
        parts = data.split("_")
        service = parts[2]
        country = parts[3]
        stock_picked = pick_stock_numbers(chat_id, bot_settings.get("num_req", 1), service=service, country=country)
        if not stock_picked:
            stex_srv_data = bot_settings.get("stex_services", {}).get(service, {}).get(country)
            voltx_srv_data = bot_settings.get("voltx_services", {}).get(service, {}).get(country)
            firstroot_srv_data = bot_settings.get("firstroot_services", {}).get(service, {}).get(country)
            zenex_srv_data = bot_settings.get("zenex_services", {}).get(service, {}).get(country)
            target_range = None
            is_voltx = False
            is_firstroot = False
            is_zenex = False
            if stex_srv_data and len(stex_srv_data) > 0:
                target_range = random.choice(stex_srv_data)
            elif voltx_srv_data and len(voltx_srv_data) > 0:
                target_range = random.choice(voltx_srv_data)
                is_voltx = True
            elif firstroot_srv_data and len(firstroot_srv_data) > 0:
                target_range = random.choice(firstroot_srv_data)
                is_firstroot = True
            elif zenex_srv_data and len(zenex_srv_data) > 0:
                target_range = random.choice(zenex_srv_data)
                is_zenex = True
            if target_range:
                user_cooldowns[chat_id] = 0
                flag = "_vtx" if is_voltx else "_fr" if is_firstroot else "_zenex" if is_zenex else ""
                handle_callback({"message": call["message"], "data": f"c_n_s_{target_range}_{service}{flag}", "id": call["id"]})
                return
        fetched_nums = []
        session_rewards = {}
        for num_str, rw in stock_picked:
            fetched_nums.append(num_str)
            session_rewards[num_str] = rw
        if not fetched_nums:
            answer_callback(call["id"], "❌ You have already taken all numbers or stock is empty!", show_alert=True)
            if data.startswith("c_n_"): delete_message(chat_id, msg_id)
            return
        app_full_name, _ = get_service_info_html(service)
        emoji_id = "5337302974806922068"
        apps_db = bot_settings.get("premium_apps", {})
        for app_key, app_data in apps_db.items():
            if service.upper() == app_key or service.upper() in app_key or app_key in service.upper():
                if "id" in app_data:
                    emoji_id = app_data["id"]
                    break
        kb = [[{"text": f"{app_full_name}", "icon_custom_emoji_id": emoji_id, "callback_data": "ignore"}]]
        flags_db = bot_settings.get("premium_flags", {})
        country_emoji_html = ""
        for num in fetched_nums:
            char_flag, iso = get_flag_and_code(num)
            display_num = f"+{num}" if not num.startswith("+") else num
            flag_emoji_id = "5780471598922337683"
            for flag_code, flag_data in flags_db.items():
                if iso == flag_data.get("iso"):
                    if "id" in flag_data: 
                        flag_emoji_id = flag_data["id"]
                        country_emoji_html = f'<tg-emoji emoji-id="{flag_emoji_id}">{flag_data["char"]}</tg-emoji>'
                    break
            if not country_emoji_html: country_emoji_html = char_flag
            kb.append([{"text": f"{display_num}", "icon_custom_emoji_id": flag_emoji_id, "copy_text": {"text": display_num}}])
        kb.append([{"text": "Change Number", "icon_custom_emoji_id": "5465368548702446780", "callback_data": f"c_n_{service}_{country}"}])
        c_btns = bot_settings["custom_messages"].get("get_number", {}).get("buttons", [])
        for c_b in c_btns: 
            b_copy = c_b.copy()
            kb.append([b_copy])
        kb.append([{"text": "Change Country", "icon_custom_emoji_id": "5305517382138112561", "callback_data": f"g_s_{service}"}])
        kb.append([{"text": "OTP Group", "icon_custom_emoji_id": "5190447043545438788", "url": bot_settings["otp_link"]}])
        text_numbers = render_body_text(build_number_card(country_emoji_html, service))
        expire_previous_number(chat_id)
        msg_res = send_message(chat_id, text_numbers, reply_markup={"inline_keyboard": kb})
        if msg_res and "result" in msg_res:
            user_active_sessions[chat_id] = {"assigned_at": time.time(), 
                "msg_id": msg_res["result"]["message_id"],
                "nums": fetched_nums,
                "rewards": session_rewards
            }
        return
    elif data.startswith("wapp_") or data.startswith("wrej_"):
        user_id_clicked = call["from"]["id"]
        if not is_admin(user_id_clicked):
            answer_callback(call["id"], "🚫 Only Bot Admins can process withdrawals!", show_alert=True)
            return
        action = "APPROVE" if data.startswith("wapp_") else "REJECT"
        req_id = data.replace("wapp_", "").replace("wrej_", "")
        if req_id in pending_withdrawals:
            req_data = pending_withdrawals[req_id]
            u_id, amt = req_data["user_id"], req_data["amount"]
            num = req_data["number"]
            full_name = req_data.get("full_name", u_id)
            if action == "APPROVE" and len(num) >= 7:
                masked_num = f"{num[:4]}❖AF❖{num[-3:]}"
            else:
                masked_num = num
            status_text = "APPROVED" if action == "APPROVE" else "REJECTED"
            emoji_icon_id = "5352694861990501856" if action == "APPROVE" else "5420130255174145507"
            new_text = txt_withdraw_admin(status_text, u_id, full_name, amt, masked_num, req_data['method'], req_id)
            kb = {"inline_keyboard": [[{"text": status_text, "icon_custom_emoji_id": emoji_icon_id, "callback_data": "ignore"}]]}
            edit_message(chat_id, msg_id, render_body_text(new_text), reply_markup=kb)
            if action == "REJECT":
                update_balance(u_id, amt) 
                send_message(u_id, render_body_text(_card("❌ WITHDRAWAL REJECTED") + ui_row("💰", "AMOUNT", f"<b>${fmt_usd(amt)} USDT</b>") + ui_note("Your balance has been refunded.")))
            else:
                send_message(u_id, render_body_text(_card("✅ WITHDRAWAL PAID") + ui_row("💰", "AMOUNT", f"<b>${fmt_usd(amt)} USDT</b>") + ui_note("Thank you for using our service.")))
            if db:
                try: db.collection('withdrawals').document(req_id).update({"status": "approved" if action == "APPROVE" else "rejected"})
                except: pass
            del pending_withdrawals[req_id]
        else:
            answer_callback(call["id"], "❌ Request already processed!", show_alert=True)


# ==========================================
# Listeners
# ==========================================
def stex_console_listener():
    global recent_traffic, bot_settings
    seen_console_hits = set()
    last_auto_update = time.time()
    while True:
        try:
            if not bot_settings.get("stex_on", True):
                time.sleep(5)
                continue
            stex_keys = bot_settings.get("stex_keys", [])
            if not stex_keys:
                time.sleep(5)
                continue
            api_key = stex_keys[0]
            headers = {"mauthapi": api_key}
            res = requests.get(f"{STEX_BASE_URL}/console", headers=headers, timeout=10)
            data = res.json()
            if data.get("meta", {}).get("code") == 200 and data.get("data", {}).get("hits"):
                current_time = time.time()
                new_hits = False
                for hit in data["data"]["hits"]:
                    range_str = str(hit.get("range", "")).replace("XXX", "").strip()
                    if len(range_str) > 9:
                        range_str = range_str[:9]
                    if not range_str:
                        continue
                    sid = str(hit.get("sid", "")).strip()
                    msg = str(hit.get("message", ""))
                    if not sid or sid.upper() in ["XX", "UNKNOWN", "HIDDEN"]:
                        detected = detect_service(msg)
                        if detected:
                            sid = detected
                        else:
                            continue
                    hit_time = hit.get("time", current_time * 1000) / 1000.0
                    unique_hit = f"{range_str}_{sid}_{hit.get('time', 0)}"
                    if unique_hit not in seen_console_hits:
                        seen_console_hits.add(unique_hit)
                        if len(seen_console_hits) > 2000:
                            seen_console_hits.clear()
                        char, iso = get_flag_and_code(range_str)
                        app_full_name, _ = get_service_info_html(sid, msg)
                        recent_traffic.append({
                            "service": app_full_name,
                            "iso": iso,
                            "flag": char,
                            "number": f"{range_str}XXX",
                            "time": hit_time,
                            "real_range": range_str,
                            "country": "Unknown"
                        })
                        new_hits = True
                if new_hits:
                    recent_traffic = [t for t in recent_traffic if current_time - t.get("time", 0) <= 3600]
                    save_local_db()
                if bot_settings.get("stex_auto", False) and current_time - last_auto_update > 120:
                    last_auto_update = current_time
                    changed = False
                    if "stex_services" not in bot_settings:
                        bot_settings["stex_services"] = {}
                    if "search_countries" not in bot_settings:
                        bot_settings["search_countries"] = []
                    valid_traffic = [t for t in recent_traffic if "real_range" in t and 
                                     t.get("service") and t["service"].upper() not in ["XX", "UNKNOWN", ""]]
                    srv_counts = Counter(t["service"].upper() for t in valid_traffic)
                    top_srvs = [s for s, c in srv_counts.most_common(6)]
                    for srv in top_srvs:
                        if srv not in bot_settings["stex_services"]:
                            bot_settings["stex_services"][srv] = {}
                            changed = True
                        country_name = "Unknown"
                        if country_name not in bot_settings["stex_services"][srv]:
                            bot_settings["stex_services"][srv][country_name] = []
                            changed = True
                        rng_counts = Counter(t["real_range"] for t in valid_traffic if t.get("service", "").upper() == srv)
                        top_rngs = [r for r, c in rng_counts.most_common(4)]
                        for rng in top_rngs:
                            if rng not in bot_settings["stex_services"][srv][country_name]:
                                bot_settings["stex_services"][srv][country_name].append(rng)
                                changed = True
                            country_code = rng[:3]
                            if country_code not in bot_settings["search_countries"]:
                                bot_settings["search_countries"].append(country_code)
                                changed = True
                    services_to_remove = []
                    for srv, countries in list(bot_settings["stex_services"].items()):
                        srv_hit = sum(1 for t in valid_traffic if t.get("service", "").upper() == srv.upper() and current_time - t.get("time", 0) <= 120)
                        if srv_hit < 1:
                            services_to_remove.append(srv)
                            continue
                        countries_to_remove = []
                        for country, ranges in list(countries.items()):
                            c_hit = sum(1 for t in valid_traffic if t.get("service", "").upper() == srv.upper() and t.get("country", "Unknown") == country and current_time - t.get("time", 0) <= 120)
                            if c_hit < 1:
                                countries_to_remove.append(country)
                                continue
                            ranges_to_remove = []
                            for rng in ranges:
                                r_hit = sum(1 for t in valid_traffic if t.get("service", "").upper() == srv.upper() and t.get("real_range") == rng and current_time - t.get("time", 0) <= 120)
                                if r_hit < 1:
                                    ranges_to_remove.append(rng)
                            for r in ranges_to_remove:
                                ranges.remove(r)
                                changed = True
                        for c in countries_to_remove:
                            del bot_settings["stex_services"][srv][c]
                            changed = True
                    for s in services_to_remove:
                        del bot_settings["stex_services"][s]
                        changed = True
                    if changed:
                        save_db()
        except Exception as e:
            pass
        time.sleep(3)

def voltx_console_listener():
    global recent_traffic, bot_settings
    seen_console_hits = set()
    last_auto_update = time.time()
    while True:
        try:
            if not bot_settings.get("voltx_on", True):
                time.sleep(5)
                continue
            voltx_keys = bot_settings.get("voltx_keys", [])
            if not voltx_keys:
                time.sleep(5)
                continue
            api_key = voltx_keys[0]
            headers = {"mauthapi": api_key}
            res = requests.get(f"{VOLTX_BASE_URL}/console", headers=headers, timeout=10)
            data = res.json()
            if data.get("meta", {}).get("code") == 200 and data.get("data", {}).get("hits"):
                current_time = time.time()
                new_hits = False
                for hit in data["data"]["hits"]:
                    range_str = str(hit.get("range", "")).replace("X", "").strip()
                    if len(range_str) > 9:
                        range_str = range_str[:9]
                    if not range_str:
                        continue
                    sid = str(hit.get("sid", "")).strip()
                    msg = str(hit.get("message", ""))
                    if not sid or sid.upper() in ["XX", "UNKNOWN", "HIDDEN"]:
                        detected = detect_service(msg)
                        if detected:
                            sid = detected
                        else:
                            continue
                    hit_time = hit.get("time", current_time * 1000) / 1000.0
                    unique_hit = f"{range_str}_{sid}_{hit.get('time', 0)}"
                    if unique_hit not in seen_console_hits:
                        seen_console_hits.add(unique_hit)
                        if len(seen_console_hits) > 2000:
                            seen_console_hits.clear()
                        char, iso = get_flag_and_code(range_str)
                        app_full_name, _ = get_service_info_html(sid, msg)
                        recent_traffic.append({
                            "service": app_full_name,
                            "iso": iso,
                            "flag": char,
                            "number": f"{range_str}XXX",
                            "time": hit_time,
                            "real_range": range_str,
                            "country": "Unknown"
                        })
                        new_hits = True
                if new_hits:
                    recent_traffic = [t for t in recent_traffic if current_time - t.get("time", 0) <= 3600]
                    save_local_db()
                if bot_settings.get("voltx_auto", False) and current_time - last_auto_update > 120:
                    last_auto_update = current_time
                    changed = False
                    if "voltx_services" not in bot_settings:
                        bot_settings["voltx_services"] = {}
                    if "voltx_search_countries" not in bot_settings:
                        bot_settings["voltx_search_countries"] = []
                    valid_traffic = [t for t in recent_traffic if "real_range" in t and 
                                     t.get("service") and t["service"].upper() not in ["XX", "UNKNOWN", ""]]
                    srv_counts = Counter(t["service"].upper() for t in valid_traffic)
                    top_srvs = [s for s, c in srv_counts.most_common(6)]
                    for srv in top_srvs:
                        if srv not in bot_settings["voltx_services"]:
                            bot_settings["voltx_services"][srv] = {}
                            changed = True
                        country_name = "Unknown"
                        if country_name not in bot_settings["voltx_services"][srv]:
                            bot_settings["voltx_services"][srv][country_name] = []
                            changed = True
                        rng_counts = Counter(t["real_range"] for t in valid_traffic if t.get("service", "").upper() == srv)
                        top_rngs = [r for r, c in rng_counts.most_common(4)]
                        for rng in top_rngs:
                            if rng not in bot_settings["voltx_services"][srv][country_name]:
                                bot_settings["voltx_services"][srv][country_name].append(rng)
                                changed = True
                            country_code = rng[:3]
                            if country_code not in bot_settings["voltx_search_countries"]:
                                bot_settings["voltx_search_countries"].append(country_code)
                                changed = True
                    services_to_remove = []
                    for srv, countries in list(bot_settings["voltx_services"].items()):
                        srv_hit = sum(1 for t in valid_traffic if t.get("service", "").upper() == srv.upper() and current_time - t.get("time", 0) <= 120)
                        if srv_hit < 1:
                            services_to_remove.append(srv)
                            continue
                        countries_to_remove = []
                        for country, ranges in list(countries.items()):
                            c_hit = sum(1 for t in valid_traffic if t.get("service", "").upper() == srv.upper() and t.get("country", "Unknown") == country and current_time - t.get("time", 0) <= 120)
                            if c_hit < 1:
                                countries_to_remove.append(country)
                                continue
                            ranges_to_remove = []
                            for rng in ranges:
                                r_hit = sum(1 for t in valid_traffic if t.get("service", "").upper() == srv.upper() and t.get("real_range") == rng and current_time - t.get("time", 0) <= 120)
                                if r_hit < 1:
                                    ranges_to_remove.append(rng)
                            for r in ranges_to_remove:
                                ranges.remove(r)
                                changed = True
                        for c in countries_to_remove:
                            del bot_settings["voltx_services"][srv][c]
                            changed = True
                    for s in services_to_remove:
                        del bot_settings["voltx_services"][s]
                        changed = True
                    if changed:
                        save_db()
        except Exception as e:
            pass
        time.sleep(3)

def firstroot_console_listener():
    global recent_traffic, bot_settings
    seen_console_hits = set()
    last_auto_update = time.time()
    last_max_id = 0
    while True:
        try:
            if not bot_settings.get("firstroot_on", True):
                time.sleep(5)
                continue
            keys = bot_settings.get("firstroot_keys", [])
            if not keys:
                time.sleep(5)
                continue
            api_key = keys[0]
            current_time = time.time()
            url = f"{FIRSTROOT_BASE_URL}/live-console?since={last_max_id}&limit=100"
            headers = {"X-API-Key": api_key}
            res = requests.get(url, headers=headers, timeout=10)
            data = res.json()
            if data.get("meta", {}).get("code") == 200 and data.get("data", {}).get("otps"):
                otps = data["data"]["otps"]
                if otps:
                    last_max_id = data["data"].get("max_id", last_max_id)
                    new_hits = False
                    for item in otps:
                        range_str = str(item.get("range", "")).replace("XXX", "").strip()
                        if not range_str:
                            continue
                        platform = str(item.get("platform", "")).strip()
                        if not platform or platform.upper() in ["***", "HIDDEN", "UNKNOWN"]:
                            msg = str(item.get("message", ""))
                            detected = detect_service(msg)
                            if detected:
                                platform = detected
                            else:
                                continue
                        unique_hit = f"{range_str}_{platform}_{item.get('id', '')}"
                        if unique_hit not in seen_console_hits:
                            seen_console_hits.add(unique_hit)
                            if len(seen_console_hits) > 2000:
                                seen_console_hits.clear()
                            app_full_name, _ = get_service_info_html(platform)
                            recent_traffic.append({
                                "service": app_full_name,
                                "iso": item.get("iso", "XX"),
                                "flag": "🌍",
                                "number": range_str,
                                "time": item.get("time", current_time * 1000) / 1000.0,
                                "real_range": range_str,
                                "country": item.get("country", "Unknown"),
                            })
                            new_hits = True
                    if new_hits:
                        recent_traffic = [t for t in recent_traffic if current_time - t.get("time", 0) <= 3600]
                        save_local_db()
            if bot_settings.get("firstroot_auto", False) and current_time - last_auto_update > 120:
                last_auto_update = current_time
                changed = False
                if "firstroot_services" not in bot_settings:
                    bot_settings["firstroot_services"] = {}
                if "firstroot_search_countries" not in bot_settings:
                    bot_settings["firstroot_search_countries"] = []
                valid_traffic = [t for t in recent_traffic if "real_range" in t and
                                 t.get("service") and t["service"].upper() not in ["", "UNKNOWN", "***"]]
                srv_counts = Counter(t["service"].upper() for t in valid_traffic)
                top_srvs = [s for s, c in srv_counts.most_common(6)]
                for srv in top_srvs:
                    if srv not in bot_settings["firstroot_services"]:
                        bot_settings["firstroot_services"][srv] = {}
                        changed = True
                    country_name = "Unknown"
                    if country_name not in bot_settings["firstroot_services"][srv]:
                        bot_settings["firstroot_services"][srv][country_name] = []
                        changed = True
                    rng_counts = Counter(t["real_range"] for t in valid_traffic if t.get("service", "").upper() == srv)
                    top_rngs = [r for r, c in rng_counts.most_common(4)]
                    for rng in top_rngs:
                        if rng not in bot_settings["firstroot_services"][srv][country_name]:
                            bot_settings["firstroot_services"][srv][country_name].append(rng)
                            changed = True
                        country_code = rng[:3]
                        if country_code not in bot_settings["firstroot_search_countries"]:
                            bot_settings["firstroot_search_countries"].append(country_code)
                            changed = True
                services_to_remove = []
                for srv, countries in list(bot_settings["firstroot_services"].items()):
                    srv_hit = sum(1 for t in valid_traffic if t.get("service", "").upper() == srv.upper() and current_time - t.get("time", 0) <= 120)
                    if srv_hit < 1:
                        services_to_remove.append(srv)
                        continue
                    countries_to_remove = []
                    for country, ranges in list(countries.items()):
                        c_hit = sum(1 for t in valid_traffic if t.get("service", "").upper() == srv.upper() and t.get("country", "Unknown") == country and current_time - t.get("time", 0) <= 120)
                        if c_hit < 1:
                            countries_to_remove.append(country)
                            continue
                        ranges_to_remove = []
                        for rng in ranges:
                            r_hit = sum(1 for t in valid_traffic if t.get("service", "").upper() == srv.upper() and t.get("real_range") == rng and current_time - t.get("time", 0) <= 120)
                            if r_hit < 1:
                                ranges_to_remove.append(rng)
                        for r in ranges_to_remove:
                            ranges.remove(r)
                            changed = True
                    for c in countries_to_remove:
                        del bot_settings["firstroot_services"][srv][c]
                        changed = True
                for s in services_to_remove:
                    del bot_settings["firstroot_services"][s]
                    changed = True
                if changed:
                    save_db()
        except Exception as e:
            pass
        time.sleep(3)

def firstroot_sms_listener():
    global processed_otps, recent_traffic, bot_settings
    firstroot_assigned_numbers = {}
    while True:
        try:
            firstroot_keys = bot_settings.get("firstroot_keys", [])
            for api_key in firstroot_keys:
                try:
                    headers = {"X-API-Key": api_key}
                    res = requests.get(f"{FIRSTROOT_BASE_URL}/success-otp-info", headers=headers, timeout=10)
                    resp_data = res.json()
                    if resp_data.get("meta", {}).get("code") == 200 and "data" in resp_data and "otps" in resp_data["data"]:
                        for item in resp_data["data"]["otps"]:
                            num = str(item.get("number", "")).replace("+", "")
                            msg_text = str(item.get("sms", ""))
                            otp = str(item.get("otp", "")) or extract_otp_code(msg_text) or "CODE"
                            raw_app = str(item.get("platform", "")).strip()
                            detected_app = detect_service(msg_text)
                            app_name = detected_app if detected_app else (
                                raw_app if raw_app and raw_app not in ["***", "UNKNOWN", "HIDDEN", ""] else "***"
                            )
                            unique_id = f"{num}_{otp}"
                            if unique_id not in processed_otps and num:
                                processed_otps.add(unique_id)
                                if len(processed_otps) > 20000:
                                    oldest = list(processed_otps)[:5000]
                                    for o in oldest:
                                        processed_otps.discard(o)
                                char, iso = get_flag_and_code(num)
                                app_full_name, prem_app_html = get_service_info_html(app_name, msg_text)
                                current_time = time.time()
                                recent_traffic = [t for t in recent_traffic if current_time - t.get("time", 0) <= 3600]
                                recent_traffic.append({
                                    "service": app_full_name, "iso": iso, "flag": char,
                                    "number": num, "time": current_time
                                })
                                save_local_db()
                                display_msg = build_otp_message(num, otp, msg_text, app_name, is_group=True)
                                for fw in bot_settings.get("fw_groups", []):
                                    kb = []
                                    temp_row = [{"text": f"{otp}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": otp}}]
                                    for btn in fw.get("buttons", []):
                                        b_obj = {"text": btn["text"], "url": btn["url"]}
                                        if "icon_custom_emoji_id" in btn:
                                            b_obj["icon_custom_emoji_id"] = btn["icon_custom_emoji_id"]
                                        temp_row.append(b_obj)
                                        if len(temp_row) == 2:
                                            kb.append(temp_row); temp_row = []
                                    if temp_row: kb.append(temp_row)
                                    _bg_pool.submit(send_message, fw["chat_id"], display_msg, reply_markup={"inline_keyboard": kb})
                                owner_id = None
                                owner_reward = float(bot_settings.get("otp_reward", 0.0))
                                clean_api_num = str(num).replace("+", "").replace(" ", "").replace("-", "").strip()
                                for uid, session_data in routing_sessions().items():
                                    for act_num in session_data.get("nums", []):
                                        act_clean = str(act_num).replace("+", "").replace(" ", "").replace("-", "").strip()
                                        if act_clean == clean_api_num or (len(act_clean) >= 8 and act_clean.endswith(clean_api_num[-8:])) or (len(clean_api_num) >= 8 and clean_api_num.endswith(act_clean[-8:])):
                                            owner_id = uid
                                            owner_reward = get_owner_reward(session_data, act_num, clean_api_num)
                                            break
                                    if owner_id: break
                                if not owner_id:
                                    for fr_n, n_owner in firstroot_assigned_numbers.items():
                                        clean_fr = str(fr_n).replace("+", "").replace(" ", "").replace("-", "").strip()
                                        if clean_fr == clean_api_num or (len(clean_fr) >= 8 and clean_fr.endswith(clean_api_num[-8:])) or (len(clean_api_num) >= 8 and clean_api_num.endswith(clean_fr[-8:])):
                                            owner_id = n_owner; break
                                if owner_id:
                                    inbox_msg = build_otp_message(num, otp, msg_text, app_name, is_group=False)
                                    inbox_kb = [[{"text": f"{otp}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": otp}}]]
                                    reward = owner_reward
                                    if reward > 0:
                                        update_balance(owner_id, reward)
                                        inbox_kb.append([{"text": f"Added ${reward} USDT", "icon_custom_emoji_id": "5420396762189831222", "callback_data": "ignore"}])
                                    send_message(owner_id, inbox_msg + inbox_footer(owner_id), reply_markup={"inline_keyboard": inbox_kb})
                                    if db:
                                        try: bump_otp_count(owner_id)
                                        except: pass
                except: pass
        except: pass
        time.sleep(1)

def zenex_console_listener():
    global recent_traffic, bot_settings
    seen_console_hits = set()
    last_auto_update = time.time()
    while True:
        try:
            if not bot_settings.get("zenex_on", True):
                time.sleep(5)
                continue
            zenex_keys = bot_settings.get("zenex_keys", [])
            if not zenex_keys:
                time.sleep(5)
                continue
            api_key = zenex_keys[0]
            headers = {"mapikey": api_key}
            res = requests.get(f"{ZENEX_WEB_URL}/global-broadcast", headers=headers, timeout=15)
            data = res.json()
            if data.get("success") and data.get("data"):
                current_time = time.time()
                new_hits = False
                for item in data["data"]:
                    number = str(item.get("number", ""))
                    if number and "XXX" in number:
                        range_str = number.replace("XXX", "").strip()
                    else:
                        clean_num = number.replace("+", "").strip()
                        range_str = clean_num[:7] if len(clean_num) >= 7 else clean_num
                    if not range_str:
                        continue
                    service = str(item.get("service", "")).strip().upper()
                    if not service or service in ["", "UNKNOWN", "HIDDEN", "***"]:
                        msg = str(item.get("otp", ""))
                        detected = detect_service(msg)
                        if detected:
                            service = detected
                        else:
                            continue
                    unique_hit = f"{range_str}_{service}_{item.get('id', '')}"
                    if unique_hit not in seen_console_hits:
                        seen_console_hits.add(unique_hit)
                        if len(seen_console_hits) > 2000:
                            seen_console_hits.clear()
                        char, iso = get_flag_and_code(range_str)
                        app_full_name, _ = get_service_info_html(service)
                        recent_traffic.append({
                            "service": app_full_name,
                            "iso": iso,
                            "flag": char,
                            "number": number,
                            "time": current_time,
                            "real_range": range_str,
                            "country": item.get("country", "Unknown"),
                            "operator": item.get("operator", ""),
                            "otp": item.get("otp", "")
                        })
                        new_hits = True
                if new_hits:
                    recent_traffic = [t for t in recent_traffic if current_time - t.get("time", 0) <= 3600]
                    save_local_db()
                if bot_settings.get("zenex_auto", False) and current_time - last_auto_update > 120:
                    last_auto_update = current_time
                    changed = False
                    if "zenex_services" not in bot_settings:
                        bot_settings["zenex_services"] = {}
                    if "zenex_search_countries" not in bot_settings:
                        bot_settings["zenex_search_countries"] = []
                    valid_traffic = [t for t in recent_traffic if "real_range" in t and 
                                     t.get("service") and t["service"].upper() not in ["XX", "UNKNOWN", ""]]
                    srv_counts = Counter(t["service"].upper() for t in valid_traffic)
                    top_srvs = [s for s, c in srv_counts.most_common(6)]
                    for srv in top_srvs:
                        if srv not in bot_settings["zenex_services"]:
                            bot_settings["zenex_services"][srv] = {}
                            changed = True
                        country_name = "Unknown"
                        if country_name not in bot_settings["zenex_services"][srv]:
                            bot_settings["zenex_services"][srv][country_name] = []
                            changed = True
                        rng_counts = Counter(t["real_range"] for t in valid_traffic if t.get("service", "").upper() == srv)
                        top_rngs = [r for r, c in rng_counts.most_common(4)]
                        for rng in top_rngs:
                            if rng not in bot_settings["zenex_services"][srv][country_name]:
                                bot_settings["zenex_services"][srv][country_name].append(rng)
                                changed = True
                            country_code = rng[:3]
                            if country_code not in bot_settings["zenex_search_countries"]:
                                bot_settings["zenex_search_countries"].append(country_code)
                                changed = True
                    services_to_remove = []
                    for srv, countries in list(bot_settings["zenex_services"].items()):
                        srv_hit = sum(1 for t in valid_traffic if t.get("service", "").upper() == srv.upper() and current_time - t.get("time", 0) <= 120)
                        if srv_hit < 1:
                            services_to_remove.append(srv)
                            continue
                        countries_to_remove = []
                        for country, ranges in list(countries.items()):
                            c_hit = sum(1 for t in valid_traffic if t.get("service", "").upper() == srv.upper() and t.get("country", "Unknown") == country and current_time - t.get("time", 0) <= 120)
                            if c_hit < 1:
                                countries_to_remove.append(country)
                                continue
                            ranges_to_remove = []
                            for rng in ranges:
                                r_hit = sum(1 for t in valid_traffic if t.get("service", "").upper() == srv.upper() and t.get("real_range") == rng and current_time - t.get("time", 0) <= 120)
                                if r_hit < 1:
                                    ranges_to_remove.append(rng)
                            for r in ranges_to_remove:
                                ranges.remove(r)
                                changed = True
                        for c in countries_to_remove:
                            del bot_settings["zenex_services"][srv][c]
                            changed = True
                    for s in services_to_remove:
                        del bot_settings["zenex_services"][s]
                        changed = True
                    if changed:
                        save_db()
        except Exception as e:
            pass
        time.sleep(3)

def voltx_sms_listener():
    global processed_otps, recent_traffic, voltx_assigned_numbers
    while True:
        try:
            voltx_keys = bot_settings.get("voltx_keys", [])
            for api_key in voltx_keys:
                try:
                    headers = {"mauthapi": api_key}
                    res = requests.get(f"{VOLTX_BASE_URL}/success-otp", headers=headers, timeout=10)
                    resp_data = res.json()
                    if resp_data.get("meta", {}).get("code") == 200 and "data" in resp_data and "otps" in resp_data["data"]:
                        for item in resp_data["data"]["otps"]:
                            num = str(item.get("number", "")).replace("+", "")
                            msg_text = str(item.get("message", ""))
                            otp = extract_otp_code(msg_text) or "CODE"
                            detected_app = detect_service(msg_text)
                            app_name = detected_app if detected_app else "***"
                            unique_id = f"{num}_{otp}"
                            if unique_id not in processed_otps and num:
                                processed_otps.add(unique_id)
                                if len(processed_otps) > 20000:
                                    oldest = list(processed_otps)[:5000]
                                    for o in oldest: processed_otps.discard(o)
                                char, iso = get_flag_and_code(num)
                                app_full_name, prem_app_html = get_service_info_html(app_name, msg_text)
                                current_time = time.time()
                                recent_traffic = [t for t in recent_traffic if current_time - t.get("time", 0) <= 3600]
                                recent_traffic.append({"service": app_full_name, "iso": iso, "flag": char, "number": num, "time": current_time})
                                save_local_db()
                                display_msg = build_otp_message(num, otp, msg_text, app_name, is_group=True)
                                for fw in bot_settings.get("fw_groups", []):
                                    kb = []
                                    temp_row = [{"text": f"{otp}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": otp}}]
                                    for btn in fw.get("buttons", []):
                                        b_obj = {"text": btn["text"], "url": btn["url"]}
                                        if "icon_custom_emoji_id" in btn: b_obj["icon_custom_emoji_id"] = btn["icon_custom_emoji_id"]
                                        temp_row.append(b_obj)
                                        if len(temp_row) == 2: kb.append(temp_row); temp_row = []
                                    if temp_row: kb.append(temp_row)
                                    _bg_pool.submit(send_message, fw["chat_id"], display_msg, reply_markup={"inline_keyboard": kb})
                                owner_id = None
                                owner_reward = float(bot_settings.get("otp_reward", 0.0))
                                clean_api_num = str(num).replace("+", "").replace(" ", "").replace("-", "").strip()
                                for uid, session_data in routing_sessions().items():
                                    for act_num in session_data.get("nums", []):
                                        act_clean = str(act_num).replace("+", "").replace(" ", "").replace("-", "").strip()
                                        if act_clean == clean_api_num or (len(act_clean) >= 8 and act_clean.endswith(clean_api_num[-8:])) or (len(clean_api_num) >= 8 and clean_api_num.endswith(act_clean[-8:])):
                                            owner_id = uid
                                            owner_reward = get_owner_reward(session_data, act_num, clean_api_num)
                                            break
                                    if owner_id: break
                                if not owner_id:
                                    for vtx_n, n_owner in voltx_assigned_numbers.items():
                                        clean_vtx = str(vtx_n).replace("+", "").replace(" ", "").replace("-", "").strip()
                                        if clean_vtx == clean_api_num or (len(clean_vtx) >= 8 and clean_vtx.endswith(clean_api_num[-8:])) or (len(clean_api_num) >= 8 and clean_api_num.endswith(clean_vtx[-8:])):
                                            owner_id = n_owner; break
                                if owner_id:
                                    inbox_msg = build_otp_message(num, otp, msg_text, app_name, is_group=False)
                                    inbox_kb = [[{"text": f"{otp}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": otp}}]]
                                    reward = owner_reward
                                    if reward > 0:
                                        update_balance(owner_id, reward)
                                        inbox_kb.append([{"text": f"Added ${reward} USDT", "icon_custom_emoji_id": "5420396762189831222", "callback_data": "ignore"}])
                                    send_message(owner_id, inbox_msg + inbox_footer(owner_id), reply_markup={"inline_keyboard": inbox_kb})
                                    if db:
                                        try: bump_otp_count(owner_id)
                                        except: pass
                except: pass
        except: pass
        time.sleep(1)

def global_sms_listener():
    global processed_otps, recent_traffic, stex_assigned_numbers
    while True:
        try:
            stex_keys = bot_settings.get("stex_keys", [])
            for api_key in stex_keys:
                try:
                    headers = {"mauthapi": api_key}
                    res = requests.get(f"{STEX_BASE_URL}/success-otp", headers=headers, timeout=10)
                    resp_data = res.json()
                    if resp_data.get("meta", {}).get("code") == 200 and "data" in resp_data and "otps" in resp_data["data"]:
                        for item in resp_data["data"]["otps"]:
                            num = str(item.get("number", "")).replace("+", "")
                            msg_text = str(item.get("message", ""))
                            otp = extract_otp_code(msg_text) or "CODE"
                            detected_app = detect_service(msg_text)
                            app_name = detected_app if detected_app else "***"
                            unique_id = f"{num}_{otp}"
                            if unique_id not in processed_otps and num:
                                processed_otps.add(unique_id)
                                if len(processed_otps) > 20000:
                                    oldest = list(processed_otps)[:5000]
                                    for o in oldest: processed_otps.discard(o)
                                char, iso = get_flag_and_code(num)
                                app_full_name, prem_app_html = get_service_info_html(app_name, msg_text)
                                current_time = time.time()
                                recent_traffic = [t for t in recent_traffic if current_time - t.get("time", 0) <= 3600]
                                recent_traffic.append({"service": app_full_name, "iso": iso, "flag": char, "number": num, "time": current_time})
                                save_local_db()
                                display_msg = build_otp_message(num, otp, msg_text, app_name, is_group=True)
                                for fw in bot_settings.get("fw_groups", []):
                                    kb = []
                                    temp_row = [{"text": f"{otp}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": otp}}]
                                    for btn in fw.get("buttons", []):
                                        b_obj = {"text": btn["text"], "url": btn["url"]}
                                        if "icon_custom_emoji_id" in btn: b_obj["icon_custom_emoji_id"] = btn["icon_custom_emoji_id"]
                                        temp_row.append(b_obj)
                                        if len(temp_row) == 2: kb.append(temp_row); temp_row = []
                                    if temp_row: kb.append(temp_row)
                                    _bg_pool.submit(send_message, fw["chat_id"], display_msg, reply_markup={"inline_keyboard": kb})
                                owner_id = None
                                owner_reward = float(bot_settings.get("otp_reward", 0.0))
                                clean_api_num = str(num).replace("+", "").replace(" ", "").replace("-", "").strip()
                                for uid, session_data in routing_sessions().items():
                                    for act_num in session_data.get("nums", []):
                                        act_clean = str(act_num).replace("+", "").replace(" ", "").replace("-", "").strip()
                                        if act_clean == clean_api_num or (len(act_clean) >= 8 and act_clean.endswith(clean_api_num[-8:])) or (len(clean_api_num) >= 8 and clean_api_num.endswith(act_clean[-8:])):
                                            owner_id = uid
                                            owner_reward = get_owner_reward(session_data, act_num, clean_api_num)
                                            break
                                    if owner_id: break
                                if not owner_id:
                                    for stex_n, n_owner in stex_assigned_numbers.items():
                                        clean_stex = str(stex_n).replace("+", "").replace(" ", "").replace("-", "").strip()
                                        if clean_stex == clean_api_num or (len(clean_stex) >= 8 and clean_stex.endswith(clean_api_num[-8:])) or (len(clean_api_num) >= 8 and clean_api_num.endswith(clean_stex[-8:])):
                                            owner_id = n_owner; break
                                if owner_id:
                                    inbox_msg = build_otp_message(num, otp, msg_text, app_name, is_group=False)
                                    inbox_kb = [[{"text": f"{otp}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": otp}}]]
                                    reward = owner_reward
                                    if reward > 0:
                                        update_balance(owner_id, reward)
                                        inbox_kb.append([{"text": f"Added ${reward} USDT", "icon_custom_emoji_id": "5420396762189831222", "callback_data": "ignore"}])
                                    send_message(owner_id, inbox_msg + inbox_footer(owner_id), reply_markup={"inline_keyboard": inbox_kb})
                                    if db:
                                        try: bump_otp_count(owner_id)
                                        except: pass
                except: pass
        except: pass
        time.sleep(1)

def zenex_sms_listener():
    global processed_otps, recent_traffic, bot_settings
    zenex_assigned_numbers = {}
    while True:
        try:
            zenex_keys = bot_settings.get("zenex_keys", [])
            for api_key in zenex_keys:
                try:
                    headers = {"mapikey": api_key}
                    res = requests.get(f"{ZENEX_BASE_URL}/numsuccess/info", headers=headers, timeout=15)
                    resp_data = res.json()
                    if resp_data.get("meta", {}).get("code") == 200 and "data" in resp_data and "otps" in resp_data["data"]:
                        for item in resp_data["data"]["otps"]:
                            num = str(item.get("number", "")).replace("+", "")
                            msg_text = str(item.get("otp", ""))
                            country = str(item.get("country", "Unknown"))
                            operator = str(item.get("operator", "Unknown"))
                            nid = str(item.get("nid", ""))
                            otp_code = extract_otp_code(msg_text) or "CODE"
                            detected_app = detect_service(msg_text)
                            app_name = detected_app if detected_app else "***"
                            unique_id = f"{num}_{otp_code}_{nid}"
                            if unique_id not in processed_otps and num:
                                processed_otps.add(unique_id)
                                if len(processed_otps) > 20000:
                                    oldest = list(processed_otps)[:5000]
                                    for o in oldest: processed_otps.discard(o)
                                char, iso = get_flag_and_code(num)
                                app_full_name, prem_app_html = get_service_info_html(app_name, msg_text)
                                current_time = time.time()
                                recent_traffic = [t for t in recent_traffic if current_time - t.get("time", 0) <= 3600]
                                recent_traffic.append({
                                    "service": app_full_name, "iso": iso, "flag": char,
                                    "number": num, "time": current_time,
                                    "country": country, "operator": operator
                                })
                                save_local_db()
                                display_msg = build_otp_message(num, otp_code, msg_text, app_name, is_group=True)
                                for fw in bot_settings.get("fw_groups", []):
                                    kb = []
                                    temp_row = [{"text": f"{otp_code}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": otp_code}}]
                                    for btn in fw.get("buttons", []):
                                        b_obj = {"text": btn["text"], "url": btn["url"]}
                                        if "icon_custom_emoji_id" in btn: b_obj["icon_custom_emoji_id"] = btn["icon_custom_emoji_id"]
                                        temp_row.append(b_obj)
                                        if len(temp_row) == 2: kb.append(temp_row); temp_row = []
                                    if temp_row: kb.append(temp_row)
                                    _bg_pool.submit(send_message, fw["chat_id"], display_msg, reply_markup={"inline_keyboard": kb})
                                owner_id = None
                                owner_reward = float(bot_settings.get("otp_reward", 0.0))
                                clean_api_num = str(num).replace("+", "").replace(" ", "").replace("-", "").strip()
                                for uid, session_data in routing_sessions().items():
                                    for act_num in session_data.get("nums", []):
                                        act_clean = str(act_num).replace("+", "").replace(" ", "").replace("-", "").strip()
                                        if act_clean == clean_api_num or (len(act_clean) >= 8 and act_clean.endswith(clean_api_num[-8:])) or (len(clean_api_num) >= 8 and clean_api_num.endswith(act_clean[-8:])):
                                            owner_id = uid
                                            owner_reward = get_owner_reward(session_data, act_num, clean_api_num)
                                            break
                                    if owner_id: break
                                if not owner_id:
                                    for z_num, n_owner in zenex_assigned_numbers.items():
                                        clean_zenex = str(z_num).replace("+", "").replace(" ", "").replace("-", "").strip()
                                        if clean_zenex == clean_api_num or (len(clean_zenex) >= 8 and clean_zenex.endswith(clean_api_num[-8:])) or (len(clean_api_num) >= 8 and clean_api_num.endswith(clean_zenex[-8:])):
                                            owner_id = n_owner; break
                                if owner_id:
                                    inbox_msg = build_otp_message(num, otp_code, msg_text, app_name, is_group=False)
                                    inbox_kb = [[{"text": f"{otp_code}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": otp_code}}]]
                                    reward = owner_reward
                                    if reward > 0:
                                        update_balance(owner_id, reward)
                                        inbox_kb.append([{"text": f"Added ${reward} USDT", "icon_custom_emoji_id": "5420396762189831222", "callback_data": "ignore"}])
                                    send_message(owner_id, inbox_msg + inbox_footer(owner_id), reply_markup={"inline_keyboard": inbox_kb})
                                    if db:
                                        try: bump_otp_count(owner_id)
                                        except: pass
                except: pass
        except: pass
        time.sleep(1)

def poll_otp_with_status(number_id, num_str, owner_id, api_key):
    headers = {"X-API-Key": api_key}
    for _ in range(150):
        try:
            res = requests.get(f"{STEX_BASE_URL}/api/v1/numbers/{number_id}/sms", headers=headers, timeout=10)
            data = res.json()
            if data.get("success") and data.get("otp"):
                otp = str(data["otp"])
                msg_text = data.get("message", f"Your code is {otp}")
                extracted_otp = extract_otp_code(msg_text)
                if extracted_otp and len(extracted_otp) > len(otp):
                    otp = extracted_otp
                detected_app = detect_service(msg_text)
                app_name = detected_app if detected_app else "***"
                unique_id = f"{num_str}_{otp}"
                if unique_id not in processed_otps and number_is_active(owner_id, num_str):
                    processed_otps.add(unique_id)
                    char, iso = get_flag_and_code(num_str)
                    app_full_name, prem_app_html = get_service_info_html(app_name, msg_text)
                    global recent_traffic
                    current_time = time.time()
                    recent_traffic = [t for t in recent_traffic if current_time - t.get("time", 0) <= 3600]
                    recent_traffic.append({"service": app_full_name, "iso": iso, "flag": char, "number": num_str, "time": current_time})
                    save_local_db()
                    display_msg = build_otp_message(num_str, otp, msg_text, app_name, is_group=True)
                    for fw in bot_settings.get("fw_groups", []):
                        kb = [[{"text": f"{otp}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": otp}}]]
                        for btn in fw.get("buttons", []):
                            b_obj = {"text": btn["text"], "url": btn["url"]}
                            if "icon_custom_emoji_id" in btn: b_obj["icon_custom_emoji_id"] = btn["icon_custom_emoji_id"]
                            kb.append([b_obj])
                        _bg_pool.submit(send_message, fw["chat_id"], display_msg, reply_markup={"inline_keyboard": kb})
                    owner_reward = float(bot_settings.get("otp_reward", 0.0))
                    if owner_id in routing_sessions():
                        session_data = routing_sessions()[owner_id]
                        for act_num in session_data.get("nums", []):
                            act_clean = str(act_num).replace("+", "").replace(" ", "").replace("-", "").strip()
                            clean_num = str(num_str).replace("+", "").replace(" ", "").replace("-", "").strip()
                            if act_clean == clean_num or (len(act_clean) >= 8 and act_clean.endswith(clean_num[-8:])) or (len(clean_num) >= 8 and clean_num.endswith(act_clean[-8:])):
                                owner_reward = get_owner_reward(session_data, act_num, clean_num)
                                break
                    inbox_msg = build_otp_message(num_str, otp, msg_text, app_name, is_group=False)
                    inbox_kb = [[{"text": f"{otp}", "icon_custom_emoji_id": "5353022963132174959", "copy_text": {"text": otp}}]]
                    reward = owner_reward
                    if reward > 0:
                        update_balance(owner_id, reward)
                        inbox_kb.append([{"text": f"Added ${reward} USDT", "icon_custom_emoji_id": "5420396762189831222", "callback_data": "ignore"}])
                    send_message(owner_id, inbox_msg + inbox_footer(owner_id), reply_markup={"inline_keyboard": inbox_kb})
                    if db:
                        try: bump_otp_count(owner_id)
                        except: pass
                break
        except: pass
        time.sleep(1)


# ==========================================================================
# 🏦 BANK NUMBERS  (private, admin-granted feature)
#
#  Flow
#   1. Admin grants a user access  ->  user gets a secret command (default /bank)
#   2. User opens it -> sees countries available in stock -> picks one -> types an amount
#      (amount must be inside the min..max limit that the admin set)
#   3. Request goes to every admin (Approve / Reject)
#   4. On approve the bot reserves that many numbers EXCLUSIVELY for the user, sends them
#      (message + .txt file) and moves them into the user's hidden "bank" session
#        - hidden: they are NOT shown in MY STATUS, the user only sees "N numbers active"
#        - every OTP that arrives on those numbers inside the admin-set window goes to the
#          user's inbox (with the normal reward) AND to the OTP groups
#   5. When the window ends the session closes automatically:
#        - later OTPs on those numbers go to the OTP groups only
#        - numbers that never received an OTP are released back to normal stock
#        - the user + admin get a summary
# ==========================================================================
_bank_lock = threading.RLock()
_bank_tmp = {}          # per-user temporary data (country list shown on screen)

BANK_DEFAULT_CFG = {"on": True, "command": "bank", "users": [], "auto": [], "min": 5, "max": 100, "life_min": 10, "max_pending": 1}


def bank_cfg():
    cfg = bot_settings.get("bank_cfg")
    if not isinstance(cfg, dict):
        cfg = {}
        bot_settings["bank_cfg"] = cfg
    for k, v in BANK_DEFAULT_CFG.items():
        if k not in cfg:
            cfg[k] = list(v) if isinstance(v, list) else v
    return cfg


def bank_orders():
    od = bot_settings.get("bank_orders")
    if not isinstance(od, dict):
        od = {}
        bot_settings["bank_orders"] = od
    return od


def bank_command():
    c = str(bank_cfg().get("command", "bank")).strip().lstrip("/").lower()
    return c or "bank"


def bank_allowed(uid):
    cfg = bank_cfg()
    if is_admin(uid):
        return True
    return bool(cfg.get("on")) and int(uid) in [int(x) for x in cfg.get("users", [])]


def _bank_life_sec():
    try:
        return max(30, int(float(bank_cfg().get("life_min", 10)) * 60))
    except Exception:
        return 600


def _fmt_dur(sec):
    sec = max(0, int(sec))
    m, s = divmod(sec, 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h}h {m}m"
    if m:
        return f"{m}m {s:02d}s" if s else f"{m}m"
    return f"{s}s"


def _bank_name(uid):
    try:
        ident = identity_cache.get(uid)
        if isinstance(ident, tuple):
            d = {"username": ident[0], "first_name": ident[1]}
        elif isinstance(ident, dict):
            d = ident
        else:
            d = get_user(uid) or {}
    except Exception:
        d = {}
    return display_name(d, uid)


def _bank_country_label(c):
    """Flag + readable name for a stock country label (admin types ISO or a name)."""
    c = str(c)
    flags = bot_settings.get("premium_flags", {})
    for code, fd in flags.items():
        if fd.get("iso", "").upper() == c.upper() or fd.get("name", "").lower() == c.lower():
            eid = fd.get("id")
            ico = f'<tg-emoji emoji-id="{eid}">{fd.get("char", "🌍")}</tg-emoji>' if eid else fd.get("char", "🌍")
            return f"{ico} {html.escape(fd.get('name', c))}"
    return f"🌍 {html.escape(c)}"


def _bank_held_nums():
    """Numbers locked inside active bank sessions (cleaned)."""
    out = set()
    for gl in list(grace_sessions.values()):
        for s in list(gl):
            if s.get("bank") and _session_alive(s):
                for n in s.get("nums", []):
                    out.add(_sc(n))
    return out


def bank_stock_countries():
    """{country: free_count} from normal stock (not OTP-done, not locked by a bank order)."""
    locked = _bank_held_nums()
    held = _held_map()
    res = {}
    with stock_lock:
        for b in number_batches.values():
            cn = b.get("country")
            if not cn:
                continue
            for n_obj in b.get("numbers", []):
                c = _sc(n_obj["num"])
                if c in locked or c in otp_done_numbers or held.get(c):
                    continue
                res[cn] = res.get(cn, 0) + 1
    return dict(sorted(res.items(), key=lambda kv: (-kv[1], str(kv[0]))))


def _bank_admins():
    ids = set(int(a) for a in bot_settings.get("admins", []))
    ids.add(int(OWNER_ID))
    return sorted(ids)


# ------------------------------ sessions ------------------------------
def _bank_make_session(o):
    return {"assigned_at": o["approved_at"], "life": o["life"], "nums": list(o["nums"]),
            "rewards": dict(o.get("rewards", {})), "hidden": True, "bank": o["id"], "msg_id": None}


def _bank_drop_session(oid, uid):
    gl = grace_sessions.get(uid)
    if not gl:
        return
    keep = [s for s in gl if s.get("bank") != oid]
    if keep:
        grace_sessions[uid] = keep
    else:
        grace_sessions.pop(uid, None)


def bank_restore():
    """After a restart: rebuild the hidden sessions of orders that are still inside their window."""
    now = time.time()
    n = 0
    for oid, o in list(bank_orders().items()):
        if o.get("status") != "active":
            continue
        if now - o.get("approved_at", 0) <= o.get("life", 0):
            grace_sessions.setdefault(o["uid"], []).append(_bank_make_session(o))
            n += 1
    if n:
        print(f"🏦 Bank: restored {n} active order(s)")


def bank_note_otps(keys):
    """Called when OTPs arrive: counts them on the matching active bank order."""
    if not keys:
        return
    try:
        with _bank_lock:
            for o in bank_orders().values():
                if o.get("status") != "active":
                    continue
                got = set(o.setdefault("got", []))
                for n in o.get("nums", []):
                    cn = _sc(n)
                    if cn in got:
                        continue
                    for k in keys:
                        if k == cn or (len(k) >= MIN_SUFFIX_LEN and len(cn) >= MIN_SUFFIX_LEN and (cn.endswith(k) or k.endswith(cn))):
                            got.add(cn)
                            break
                o["got"] = list(got)
                o["otps"] = len(got)
    except Exception as e:
        print(f"⚠️ bank_note_otps: {e}")


# ------------------------------ order lifecycle ------------------------------
def bank_create_order(uid, country, amount):
    with _bank_lock:
        cfg = bank_cfg()
        pend = [o for o in bank_orders().values() if o["uid"] == uid and o["status"] == "pending"]
        if len(pend) >= int(cfg.get("max_pending", 1)):
            return None, "You already have a pending request. Wait for the admin decision or cancel it."
        oid = uuid.uuid4().hex[:8]
        o = {"id": oid, "uid": uid, "name": _bank_name(uid), "country": country, "amount": int(amount),
             "status": "pending", "created": time.time(), "admin_msgs": {}}
        bank_orders()[oid] = o
        save_db()
        return o, None


def _bank_order_card(o, title, extra=""):
    st = {"pending": "⏳ PENDING", "active": "🟢 ACTIVE", "expired": "✅ COMPLETED", "rejected": "🔴 REJECTED", "cancelled": "⚪ CANCELLED"}.get(o["status"], o["status"])
    return (
        _card(title)
        + ui_row(PEM['user'], "USER", f"<a href=\"tg://user?id={o['uid']}\">{html.escape(str(o.get('name', o['uid'])))}</a> · <code>{o['uid']}</code>")
        + ui_row("🌍", "COUNTRY", _bank_country_label(o["country"]))
        + ui_row(PEM['num'], "AMOUNT", f"<b>{o['amount']}</b>")
        + ui_row("📍", "STATUS", f"<b>{st}</b>")
        + extra
    )


def bank_notify_admins(o):
    import traceback
    try:
        avail = bank_stock_countries().get(o["country"], 0)
    except Exception:
        print("❌ bank stock count failed:\n" + traceback.format_exc())
        avail = 0
    txt = _bank_order_card(o, "🏦 BANK NUMBER REQUEST", ui_row(PEM['rocket'], "IN STOCK", f"<b>{avail}</b>")
                           + ui_row("⏳", "WINDOW", f"<b>{_fmt_dur(_bank_life_sec())}</b>")
                           + ui_note(f"Order #{o['id']}"))
    kb = {"inline_keyboard": [[
        {"text": "Approve", "icon_custom_emoji_id": "5352694861990501856", "callback_data": f"bk_a_ok_{o['id']}"},
        {"text": "Reject", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"bk_a_no_{o['id']}"}]]}
    sent = 0
    for aid in _bank_admins():
        try:
            r = send_message(aid, render_body_text(txt), reply_markup=kb)
            if r and r.get("ok"):
                o["admin_msgs"][str(aid)] = r["result"]["message_id"]
                sent += 1
            else:
                print(f"❌ bank notify failed for admin {aid}: {r.get('description', r) if isinstance(r, dict) else r}")
        except Exception:
            print(f"❌ bank notify crash for admin {aid}:\n" + traceback.format_exc())
    print(f"🏦 bank order {o['id']} sent to {sent}/{len(_bank_admins())} admin(s)")
    try:
        save_db()
    except Exception:
        print("❌ save_db after notify failed:\n" + traceback.format_exc())


def _bank_refresh_admin_msgs(o, footer):
    txt = _bank_order_card(o, "🏦 BANK NUMBER REQUEST", footer)
    for aid, mid in list(o.get("admin_msgs", {}).items()):
        try:
            edit_message(int(aid), mid, render_body_text(txt), reply_markup={"inline_keyboard": []})
        except Exception:
            pass


def bank_approve(oid, admin_id):
    with _bank_lock:
        o = bank_orders().get(oid)
        if not o or o["status"] != "pending":
            return False, "This request was already handled."
        picked = pick_stock_numbers(o["uid"], o["amount"], country=o["country"], exclusive=True)
        if not picked:
            return False, "Out of stock for this country."
        life = _bank_life_sec()
        o.update(status="active", approved_at=time.time(), life=life, by=admin_id,
                 nums=[n for n, _ in picked], rewards={n: r for n, r in picked}, got=[], otps=0)
        grace_sessions.setdefault(o["uid"], []).append(_bank_make_session(o))
        save_db()
    _bg_pool.submit(_bank_deliver_numbers, o)
    _bank_refresh_admin_msgs(o, ui_row("✅", "APPROVED", f"<b>{len(o['nums'])}</b> numbers") + ui_note(f"By {admin_id} · {_stamp()}"))
    return True, len(o["nums"])


def _bank_deliver_numbers(o):
    nums = o["nums"]
    got_all = len(nums) == o["amount"]
    lst = "\n".join(f"<code>{n if str(n).startswith('+') else '+' + str(n)}</code>" for n in nums[:25])
    more = f"\n<i>+{len(nums) - 25} more in the file below</i>" if len(nums) > 25 else ""
    txt = (
        _card("🏦 BANK ORDER APPROVED")
        + ui_row("🌍", "COUNTRY", _bank_country_label(o["country"]))
        + ui_row(PEM['num'], "NUMBERS", f"<b>{len(nums)}</b>" + ("" if got_all else f" <i>(requested {o['amount']})</i>"))
        + ui_row("⏳", "ACTIVE FOR", f"<b>{_fmt_dur(o['life'])}</b>")
        + ui_row("🟢", "STATUS", f"<b>{len(nums)} numbers moved to your active list</b>")
        + f"<blockquote>{lst}{more}</blockquote>\n"
        + ui_note("Every OTP that arrives on these numbers inside the window lands in your inbox. After it ends they stay with the OTP group only.")
    )
    kb = {"inline_keyboard": [[
        {"text": "My Bank Orders", "icon_custom_emoji_id": "5352877703043258544", "callback_data": "bk_mine"}]]}
    send_message(o["uid"], render_body_text(txt), reply_markup=kb)
    send_document(o["uid"], f"bank_{o['country']}_{o['id']}.txt", "\n".join(n if str(n).startswith("+") else "+" + str(n) for n in nums))


def bank_admin_assign(target_uid, country, amount, admin_id):
    """Admin direct numbers assign kore. User er kono access / grant lagbe na."""
    if not is_admin(admin_id):
        return False, "Not allowed"
    try:
        target_uid = int(target_uid)
        amount = int(amount)
    except (TypeError, ValueError):
        return False, "Invalid user ID or amount"
    if amount < 1:
        return False, "Amount must be at least 1"
    # User bot ke start na korle DM jabe na, tai age theke check
    chk = api_call("getChat", {"chat_id": target_uid})
    if not (isinstance(chk, dict) and chk.get("ok")):
        return False, "User has not started the bot, or the ID is wrong"
    with _bank_lock:
        picked = pick_stock_numbers(target_uid, amount, country=country, exclusive=True)
        if not picked:
            return False, f"No stock for {country}"
        oid = uuid.uuid4().hex[:8]
        now = time.time()
        o = {
            "id": oid, "uid": target_uid, "name": _bank_name(target_uid),
            "country": country, "amount": amount, "status": "active",
            "created": now, "approved_at": now, "life": _bank_life_sec(),
            "by": admin_id, "source": "admin", "admin_msgs": {},
            "nums": [n for n, _ in picked],
            "rewards": {n: r for n, r in picked},
            "got": [], "otps": 0,
        }
        bank_orders()[oid] = o
        grace_sessions.setdefault(target_uid, []).append(_bank_make_session(o))
        save_db()
    _bg_pool.submit(_bank_deliver_numbers, o)
    return True, o


def bank_reject(oid, admin_id):
    with _bank_lock:
        o = bank_orders().get(oid)
        if not o or o["status"] != "pending":
            return False
        o["status"] = "rejected"
        save_db()
    send_message(o["uid"], render_body_text(_card("🏦 BANK REQUEST DECLINED")
                 + ui_row("🌍", "COUNTRY", _bank_country_label(o["country"])) + ui_row(PEM['num'], "AMOUNT", f"<b>{o['amount']}</b>")
                 + ui_note("Your request was not approved. Contact support if you need help.")))
    _bank_refresh_admin_msgs(o, ui_row("🔴", "REJECTED", f"<b>{admin_id}</b>") + ui_note(_stamp()))
    return True


def bank_cancel(oid, uid):
    with _bank_lock:
        o = bank_orders().get(oid)
        if not o or o["uid"] != uid or o["status"] != "pending":
            return False
        o["status"] = "cancelled"
        save_db()
    _bank_refresh_admin_msgs(o, ui_row("⚪", "CANCELLED", "by user") + ui_note(_stamp()))
    return True


def bank_finish(oid, forced=False):
    """Window over: close the hidden session, release un-used numbers back to stock, send summary."""
    with _bank_lock:
        o = bank_orders().get(oid)
        if not o or o["status"] != "active":
            return
        o["status"] = "expired"
        o["finished"] = time.time()
        _bank_drop_session(oid, o["uid"])
        got = set(o.get("got", []))
        left = [n for n in o["nums"] if _sc(n) not in got]
        for n in left:
            stock_reservations.get(_sc(n), {}).pop(o["uid"], None)
        o["returned"] = len(left)
        save_db()
    txt = (
        _card("🏦 BANK ORDER COMPLETED")
        + ui_row("🌍", "COUNTRY", _bank_country_label(o["country"]))
        + ui_row(PEM['num'], "NUMBERS", f"<b>{len(o['nums'])}</b>")
        + ui_row(PEM['ok'], "OTP RECEIVED", f"<b>{len(got)}</b>")
        + ui_row("♻️", "RETURNED TO STOCK", f"<b>{len(left)}</b>")
        + ui_note("Window closed. New OTPs on these numbers now go to the OTP group only.")
    )
    send_message(o["uid"], render_body_text(txt))
    for aid in _bank_admins():
        if aid != o["uid"]:
            send_message(aid, render_body_text(txt.replace("BANK ORDER COMPLETED", f"BANK ORDER #{o['id']} DONE")))
    # keep the order book small
    done = sorted([x for x in bank_orders().values() if x["status"] in ("expired", "rejected", "cancelled")], key=lambda x: x.get("created", 0))
    for x in done[:-200]:
        bank_orders().pop(x["id"], None)
    save_db()


def bank_sweeper_thread():
    while True:
        try:
            now = time.time()
            for oid, o in list(bank_orders().items()):
                if o.get("status") == "active" and now - o.get("approved_at", 0) > o.get("life", 0):
                    bank_finish(oid)
        except Exception as e:
            print(f"⚠️ bank sweeper: {e}")
        time.sleep(2)


# ------------------------------ pages ------------------------------
def bank_home_page(uid):
    orders = [o for o in bank_orders().values() if o["uid"] == uid]
    act = [o for o in orders if o["status"] == "active"]
    pend = [o for o in orders if o["status"] == "pending"]
    cfg = bank_cfg()
    live_nums = sum(len(o["nums"]) for o in act)
    live_otps = sum(int(o.get("otps", 0)) for o in act)
    txt = (
        _card("🏦 BANK NUMBERS")
        + ui_row("🟢", "ACTIVE NUMBERS", f"<b>{live_nums}</b>")
        + ui_row(PEM['ok'], "OTP RECEIVED", f"<b>{live_otps}</b>")
        + ui_row("⏳", "PENDING REQUESTS", f"<b>{len(pend)}</b>")
        + ui_row(PEM['num'], "LIMIT", f"<b>{cfg['min']} – {cfg['max']}</b>")
        + ui_row("⏱", "WINDOW", f"<b>{_fmt_dur(_bank_life_sec())}</b>")
        + ui_note("Pick a country, choose an amount, wait for approval.")
    )
    kb = [[{"text": "Bank Numbers", "icon_custom_emoji_id": "5352862640592949843", "callback_data": "bk_list", "style": "success"}],
          [{"text": "My Bank Orders", "icon_custom_emoji_id": "5352877703043258544", "callback_data": "bk_mine"},
           {"text": "Close", "icon_custom_emoji_id": "5420130255174145507", "callback_data": "close_msg"}]]
    return render_body_text(txt), {"inline_keyboard": kb}


def bank_countries_page(uid):
    cs = bank_stock_countries()
    _bank_tmp[uid] = {"countries": list(cs.keys())}
    if not cs:
        return render_body_text(_card("🏦 SELECT COUNTRY") + "<blockquote>🔴 <i>No numbers are available right now.</i></blockquote>"), \
            {"inline_keyboard": [[{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "bk_home"}]]}
    kb, row = [], []
    for i, (c, n) in enumerate(cs.items()):
        row.append({"text": f"{c} · {n}", "callback_data": f"bk_c_{i}"})
        if len(row) == 2:
            kb.append(row)
            row = []
    if row:
        kb.append(row)
    kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "bk_home"}])
    cfg = bank_cfg()
    return render_body_text(_card("🏦 SELECT COUNTRY") + ui_row(PEM['num'], "LIMIT", f"<b>{cfg['min']} – {cfg['max']}</b>")
                            + ui_note("Numbers in stock are shown next to each country.")), {"inline_keyboard": kb}


def bank_mine_page(uid):
    orders = sorted([o for o in bank_orders().values() if o["uid"] == uid], key=lambda x: -x.get("created", 0))[:6]
    now = time.time()
    if not orders:
        body = "<blockquote><i>No orders yet.</i></blockquote>"
    else:
        lines = []
        for o in orders:
            if o["status"] == "active":
                left = int(o["life"] - (now - o["approved_at"]))
                lines.append(f"🟢 {_bank_country_label(o['country'])}  ›  <b>{len(o['nums'])}</b> nums  ·  OTP <b>{o.get('otps', 0)}</b>  ·  ⏳ <b>{_fmt_dur(left)}</b>")
            elif o["status"] == "pending":
                lines.append(f"⏳ {_bank_country_label(o['country'])}  ›  <b>{o['amount']}</b>  ·  waiting for approval")
            elif o["status"] == "expired":
                lines.append(f"✅ {_bank_country_label(o['country'])}  ›  <b>{len(o.get('nums', []))}</b> nums  ·  OTP <b>{o.get('otps', 0)}</b>")
            else:
                lines.append(f"▫️ {_bank_country_label(o['country'])}  ›  {o['status']}")
        body = "<blockquote>" + "\n".join(lines) + "</blockquote>"
    kb = []
    for o in orders:
        if o["status"] == "pending":
            kb.append([{"text": f"Cancel request · {o['country']}", "callback_data": f"bk_cancel_{o['id']}"}])
        elif o["status"] == "active":
            kb.append([{"text": f"Numbers file · {o['country']}", "icon_custom_emoji_id": "5352721946054268944", "callback_data": f"bk_file_{o['id']}"}])
    kb.append([{"text": "Refresh", "icon_custom_emoji_id": "5465368548702446780", "callback_data": "bk_mine"},
               {"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "bk_home"}])
    return render_body_text(_card("🏦 MY BANK ORDERS") + body), {"inline_keyboard": kb}


# ------------------------------ admin ------------------------------
def bank_admin_page():
    cfg = bank_cfg()
    od = bank_orders().values()
    pend = sum(1 for o in od if o["status"] == "pending")
    act = [o for o in od if o["status"] == "active"]
    txt = (
        _card("🏦 BANK CONTROL")
        + ui_row("🔌", "FEATURE", "🟢 <b>ON</b>" if cfg["on"] else "🔴 <b>OFF</b>")
        + ui_row("🔑", "SECRET COMMAND", f"<code>/{bank_command()}</code>")
        + ui_row(PEM['user'], "ALLOWED USERS", f"<b>{len(cfg['users'])}</b>")
        + ui_row(PEM['num'], "LIMIT", f"<b>{cfg['min']} – {cfg['max']}</b>")
        + ui_row("⏱", "WINDOW", f"<b>{_fmt_dur(_bank_life_sec())}</b>")
        + ui_row("⏳", "PENDING", f"<b>{pend}</b>")
        + ui_row("🟢", "ACTIVE ORDERS", f"<b>{len(act)}</b> · <b>{sum(len(o['nums']) for o in act)}</b> numbers")
        + ui_note("Grant access: /bankgrant &lt;user_id&gt; · Revoke: /bankrevoke &lt;user_id&gt;")
    )
    kb = [[{"text": f"Feature: {'ON' if cfg['on'] else 'OFF'}", "callback_data": "bk_adm_on"},
           {"text": f"Command: /{bank_command()}", "icon_custom_emoji_id": "5197288647275071607", "callback_data": "bk_adm_cmd"}],
          [{"text": f"Min: {cfg['min']}", "callback_data": "bk_adm_min"}, {"text": f"Max: {cfg['max']}", "callback_data": "bk_adm_max"},
           {"text": f"Window: {cfg['life_min']}m", "icon_custom_emoji_id": "5337172996211648018", "callback_data": "bk_adm_life"}],
          [{"text": f"Users ({len(cfg['users'])})", "icon_custom_emoji_id": "5352861489541714456", "callback_data": "bk_adm_users"},
           {"text": f"Pending ({pend})", "icon_custom_emoji_id": "5337172996211648018", "callback_data": "bk_adm_pending"}],
          [{"text": "Assign Numbers", "icon_custom_emoji_id": "5420396762189831222", "callback_data": "bk_adm_assign"}],
          [{"text": f"Active Orders ({len(act)})", "icon_custom_emoji_id": "5352877703043258544", "callback_data": "bk_adm_active"}],
          [{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "system_settings"}]]
    return render_body_text(txt), {"inline_keyboard": kb}


def bank_admin_users_page():
    cfg = bank_cfg()
    kb = []
    for u in cfg["users"]:
        auto_on = bank_is_auto(int(u))
        auto_btn = {"text": "Auto: ON" if auto_on else "Auto: OFF", "callback_data": f"bk_adm_auto_{u}"}
        if auto_on:
            auto_btn["style"] = "success"
        kb.append([{"text": f"{_bank_name(int(u))} · {u}", "callback_data": "dummy_alert"},
                   auto_btn,
                   {"text": "Revoke", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"bk_adm_rev_{u}"}])
    kb.append([{"text": "Grant User", "icon_custom_emoji_id": "5420323438508155202", "callback_data": "bk_adm_grant"}])
    kb.append([{"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "bk_admin"}])
    body = "<blockquote><i>No user has bank access yet.</i></blockquote>" if not cfg["users"] else ""
    return render_body_text(_card("🏦 BANK USERS") + body + ui_note("Only these users (and admins) can use the secret command.")), {"inline_keyboard": kb}


def bank_admin_list_page(kind):
    now = time.time()
    rows = [o for o in bank_orders().values() if o["status"] == kind]
    rows.sort(key=lambda x: x.get("created", 0))
    kb = []
    lines = []
    for o in rows[:15]:
        if kind == "pending":
            lines.append(f"⏳ <code>{o['uid']}</code> · {_bank_country_label(o['country'])} · <b>{o['amount']}</b>")
            kb.append([{"text": f"Approve {o['amount']}·{o['country']}", "icon_custom_emoji_id": "5352694861990501856", "callback_data": f"bk_l_ok_{o['id']}"},
                       {"text": "Reject", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"bk_l_no_{o['id']}"}])
        else:
            left = int(o["life"] - (now - o["approved_at"]))
            lines.append(f"🟢 <code>{o['uid']}</code> · {_bank_country_label(o['country'])} · <b>{len(o['nums'])}</b> · OTP <b>{o.get('otps', 0)}</b> · ⏳ {_fmt_dur(left)}")
            kb.append([{"text": f"End now · {o['uid']}", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"bk_adm_end_{o['id']}"}])
    body = "<blockquote>" + ("\n".join(lines) if lines else "<i>Nothing here.</i>") + "</blockquote>"
    kb.append([{"text": "Refresh", "icon_custom_emoji_id": "5465368548702446780", "callback_data": f"bk_adm_{'pending' if kind == 'pending' else 'active'}"},
               {"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "bk_admin"}])
    return render_body_text(_card("🏦 PENDING REQUESTS" if kind == "pending" else "🏦 ACTIVE BANK ORDERS") + body), {"inline_keyboard": kb}


def bank_grant(uid_new, by=None):
    cfg = bank_cfg()
    if int(uid_new) not in [int(x) for x in cfg["users"]]:
        cfg["users"].append(int(uid_new))
        save_db()
        send_message(int(uid_new), render_body_text(_card("🏦 BANK ACCESS GRANTED")
                     + ui_row("🔑", "COMMAND", f"<code>/{bank_command()}</code>") + ui_note("Send this command here to open the Bank Numbers panel.")))
    return True


def bank_revoke(uid_old):
    cfg = bank_cfg()
    cfg["users"] = [int(x) for x in cfg["users"] if int(x) != int(uid_old)]
    cfg["auto"] = [int(x) for x in cfg.get("auto", []) if int(x) != int(uid_old)]
    save_db()


# ------------------------------ entry points ------------------------------
_BANK_ADMIN_SET = {
    "min": ("Minimum amount per request", int), "max": ("Maximum amount per request", int),
    "life": ("Window in minutes (how long OTPs reach the user)", float), "cmd": ("New secret command (letters/numbers, no slash)", str),
}


def bank_handle_message(chat_id, text, msg):
    """Returns True when the message was consumed by the bank system."""
    t = (text or "").strip()
    low = t.lower()
    is_cmd = low.startswith("/")
    cmd = low.split()[0].split("@")[0] if is_cmd else ""
    # ---- admin: /bankassign <user_id> <country> <amount> ----
    if is_admin(chat_id) and cmd == "/bankassign":
        parts = t.split()
        if len(parts) < 4 or not parts[1].lstrip("-").isdigit() or not parts[-1].isdigit():
            send_message(chat_id, "Usage: /bankassign <user_id> <country> <amount>", parse_mode=None)
            return True
        want = " ".join(parts[2:-1]).strip().lower()
        match = next((c for c in bank_stock_countries() if str(c).lower() == want), None)
        if not match:
            send_message(chat_id, render_body_text(f"❌ <b>Country not in stock</b> › <code>{html.escape(want)}</code>"))
            return True
        ok, info = bank_admin_assign(parts[1], match, parts[-1], chat_id)
        if ok:
            send_message(chat_id, render_body_text(f"{PEM['ok']} <b>Assigned</b> › <code>{parts[1]}</code> · {len(info['nums'])} numbers · {html.escape(str(match))}"))
        else:
            send_message(chat_id, render_body_text(f"❌ <b>{html.escape(str(info))}</b>"))
        return True
    # ---- admin shortcuts ----
    if is_admin(chat_id) and cmd in ("/bankgrant", "/bankrevoke", "/banklist", "/bankadmin"):
        parts = t.split()
        if cmd == "/bankadmin":
            tx, kb = bank_admin_page()
            send_message(chat_id, tx, reply_markup=kb)
        elif cmd == "/banklist":
            tx, kb = bank_admin_users_page()
            send_message(chat_id, tx, reply_markup=kb)
        elif len(parts) > 1 and parts[1].lstrip("-").isdigit():
            if cmd == "/bankgrant":
                bank_grant(int(parts[1]))
                send_message(chat_id, render_body_text(f"{PEM['ok']} <b>Bank access granted</b> › <code>{parts[1]}</code>"))
            else:
                bank_revoke(int(parts[1]))
                send_message(chat_id, render_body_text(f"{PEM['ok']} <b>Bank access revoked</b> › <code>{parts[1]}</code>"))
        else:
            send_message(chat_id, f"Usage: {cmd} <user_id>", parse_mode=None)
        return True
    # ---- secret command ----
    if is_cmd and cmd == "/" + bank_command():
        if bank_allowed(chat_id):
            user_states.pop(chat_id, None)
            tx, kb = bank_home_page(chat_id)
            send_message(chat_id, tx, reply_markup=kb)
        return True      # swallowed silently for everyone else -> the command stays private
    # ---- states ----
    st = user_states.get(chat_id)
    if not (isinstance(st, str) and st.startswith("bank_")):
        return False
    if t in ALL_MENU_BTNS or low.startswith("/start"):
        return False
    td = temp_data.get(chat_id, {})
    if st == "bank_amount":
        cfg = bank_cfg()
        if not bank_allowed(chat_id):
            user_states.pop(chat_id, None)
            return True
        if not t.isdigit():
            send_message(chat_id, render_body_text("❌ <b>Send a number</b>, e.g. <code>20</code>"), reply_markup=get_cancel_kb())
            return True
        amt = int(t)
        stock = bank_stock_countries().get(td.get("country"), 0)
        hi = min(int(cfg["max"]), stock)
        if amt < int(cfg["min"]) or amt > int(cfg["max"]):
            send_message(chat_id, render_body_text(f"❌ <b>Amount must be between {cfg['min']} and {cfg['max']}</b>"), reply_markup=get_cancel_kb())
            return True
        if amt > stock:
            send_message(chat_id, render_body_text(f"❌ <b>Only {stock} numbers are in stock</b> for this country. Send a smaller amount."), reply_markup=get_cancel_kb())
            return True
        user_states.pop(chat_id, None)
        temp_data.pop(chat_id, None)
        try:
            o, err = bank_create_order(chat_id, td["country"], amt)
        except Exception:
            import traceback
            print("❌ bank_create_order crash:\n" + traceback.format_exc())
            o, err = None, "Request could not be saved, please try again."
        if err:
            send_message(chat_id, render_body_text(f"❌ <b>{err}</b>"))
            return True
        if bank_is_auto(chat_id):
            try:
                ok_auto, info_auto = bank_approve(o["id"], "auto")
            except Exception:
                import traceback
                print("❌ bank auto-approve crash:\n" + traceback.format_exc())
                ok_auto, info_auto = False, None
            if ok_auto:
                for aid in _bank_admins():
                    send_message(aid, render_body_text(_card("🏦 AUTO BANK ORDER")
                                 + ui_row(PEM['user'], "USER", f"<code>{chat_id}</code>")
                                 + ui_row("🌍", "COUNTRY", _bank_country_label(o["country"]))
                                 + ui_row(PEM['num'], "NUMBERS", f"<b>{info_auto}</b>")
                                 + ui_note(f"Auto-approved · Order #{o['id']}")))
                return True
        kb = {"inline_keyboard": [[{"text": "Cancel request", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"bk_cancel_{o['id']}"}]]}
        send_message(chat_id, render_body_text(_card("🏦 REQUEST SENT") + ui_row("🌍", "COUNTRY", _bank_country_label(o["country"]))
                     + ui_row(PEM['num'], "AMOUNT", f"<b>{amt}</b>") + ui_note("Waiting for admin approval. You will get the numbers here.")), reply_markup=kb)
        try:
            bank_notify_admins(o)
        except Exception:
            import traceback
            print("❌ bank notify outer crash:\n" + traceback.format_exc())
        return True
    # ---- admin assign flow ----
    if st == "bank_assign_uid" and is_admin(chat_id):
        if not t.lstrip("-").isdigit():
            send_message(chat_id, render_body_text("❌ <b>Invalid user ID</b>"), reply_markup=get_cancel_kb())
            return True
        countries = list(bank_stock_countries().keys())
        if not countries:
            user_states.pop(chat_id, None)
            temp_data.pop(chat_id, None)
            send_message(chat_id, render_body_text("❌ <b>No numbers in stock</b>"))
            return True
        temp_data[chat_id] = {"uid": int(t), "countries": countries}
        user_states[chat_id] = "bank_assign_country"
        kb = {"inline_keyboard": [[{"text": str(c), "callback_data": f"bk_as_c_{i}"}] for i, c in enumerate(countries[:40])]}
        send_message(chat_id, render_body_text(_card("🎁 PICK COUNTRY") + ui_row(PEM['user'], "USER", f"<code>{int(t)}</code>")
                     + ui_note("Choose a country from the list.")), reply_markup=kb)
        return True
    if st == "bank_assign_amount" and is_admin(chat_id):
        if not t.isdigit() or int(t) < 1:
            send_message(chat_id, render_body_text("❌ <b>Send a number</b>, e.g. <code>20</code>"), reply_markup=get_cancel_kb())
            return True
        amt = int(t)
        stock = bank_stock_countries().get(td.get("country"), 0)
        if amt > stock:
            send_message(chat_id, render_body_text(f"❌ <b>Only {stock} numbers are in stock</b> for this country."), reply_markup=get_cancel_kb())
            return True
        td["amount"] = amt
        user_states[chat_id] = "bank_assign_confirm"
        kb = {"inline_keyboard": [[
            {"text": "Confirm", "callback_data": "bk_as_ok"},
            {"text": "Cancel", "callback_data": "bk_as_no"}]]}
        send_message(chat_id, render_body_text(_card("🎁 CONFIRM ASSIGN") + ui_row("🌍", "COUNTRY", _bank_country_label(td["country"]))
                     + ui_row(PEM['user'], "USER", f"<code>{td['uid']}</code>") + ui_row(PEM['num'], "AMOUNT", f"<b>{amt}</b>")
                     + ui_note("No access grant needed. Numbers go to the user's DM right away.")), reply_markup=kb)
        return True
    if st == "bank_grant" and is_admin(chat_id):
        user_states.pop(chat_id, None)
        temp_data.pop(chat_id, None)
        if t.lstrip("-").isdigit():
            bank_grant(int(t))
            tx, kb = bank_admin_users_page()
            send_message(chat_id, tx, reply_markup=kb)
        else:
            send_message(chat_id, render_body_text("❌ <b>Invalid user ID</b>"))
        return True
    if st.startswith("bank_set_") and is_admin(chat_id):
        key = st[len("bank_set_"):]
        user_states.pop(chat_id, None)
        temp_data.pop(chat_id, None)
        cfg = bank_cfg()
        try:
            if key == "cmd":
                v = re.sub(r'[^a-z0-9_]', '', t.lower().lstrip("/"))
                if not v:
                    raise ValueError
                cfg["command"] = v
            elif key in ("min", "max"):
                v = int(t)
                if v < 1:
                    raise ValueError
                cfg[key] = v
                if cfg["min"] > cfg["max"]:
                    cfg["min"], cfg["max"] = min(cfg["min"], cfg["max"]), max(cfg["min"], cfg["max"])
            elif key == "life":
                v = float(t)
                if v < 0.5:
                    raise ValueError
                cfg["life_min"] = int(v) if v == int(v) else v
            save_db()
        except Exception:
            send_message(chat_id, render_body_text("❌ <b>Invalid value</b>"))
        tx, kb = bank_admin_page()
        send_message(chat_id, tx, reply_markup=kb)
        return True
    return False


def bank_handle_callback(call, chat_id, msg_id, data):
    cb_id = call.get("id")
    adm = is_admin(chat_id)
    # ----- admin decisions (also reachable from the pending list) -----
    if data.startswith(("bk_a_", "bk_l_", "bk_adm_")) or data == "bk_admin":
        if not adm:
            answer_callback(cb_id, "Not allowed", True)
            return
    elif not bank_allowed(chat_id):
        answer_callback(cb_id, "Not available", True)
        return

    if data == "bk_home":
        tx, kb = bank_home_page(chat_id)
        edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data == "bk_list":
        tx, kb = bank_countries_page(chat_id)
        edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data.startswith("bk_c_"):
        try:
            idx = int(data[5:])
            country = _bank_tmp.get(chat_id, {}).get("countries", [])[idx]
        except Exception:
            tx, kb = bank_countries_page(chat_id)
            edit_message(chat_id, msg_id, tx, reply_markup=kb)
            return
        cfg = bank_cfg()
        stock = bank_stock_countries().get(country, 0)
        if stock < int(cfg["min"]):
            answer_callback(cb_id, f"Only {stock} in stock (minimum {cfg['min']})", True)
            return
        user_states[chat_id] = "bank_amount"
        temp_data[chat_id] = {"country": country, "msg_id": msg_id}
        edit_message(chat_id, msg_id, render_body_text(
            _card("🏦 ENTER AMOUNT") + ui_row("🌍", "COUNTRY", _bank_country_label(country))
            + ui_row(PEM['rocket'], "IN STOCK", f"<b>{stock}</b>") + ui_row(PEM['num'], "ALLOWED", f"<b>{cfg['min']} – {min(int(cfg['max']), stock)}</b>")
            + ui_note("Send the amount as a number.")), reply_markup=get_cancel_kb())
    elif data == "bk_mine":
        tx, kb = bank_mine_page(chat_id)
        edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data.startswith("bk_cancel_"):
        ok = bank_cancel(data[10:], chat_id)
        answer_callback(cb_id, "Request cancelled" if ok else "Nothing to cancel")
        tx, kb = bank_mine_page(chat_id)
        edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data.startswith("bk_file_"):
        o = bank_orders().get(data[8:])
        if o and o["uid"] == chat_id and o["status"] == "active":
            send_document(chat_id, f"bank_{o['country']}_{o['id']}.txt", "\n".join(n if str(n).startswith("+") else "+" + str(n) for n in o["nums"]))
    # ----- admin -----
    elif data.startswith("bk_a_ok_") or data.startswith("bk_l_ok_"):
        ok, info = bank_approve(data[8:], chat_id)
        answer_callback(cb_id, f"Approved · {info} numbers sent" if ok else str(info), not ok)
        if data.startswith("bk_l_"):
            tx, kb = bank_admin_list_page("pending")
            edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data.startswith("bk_a_no_") or data.startswith("bk_l_no_"):
        ok = bank_reject(data[8:], chat_id)
        answer_callback(cb_id, "Rejected" if ok else "Already handled")
        if data.startswith("bk_l_"):
            tx, kb = bank_admin_list_page("pending")
            edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data == "bk_admin":
        user_states.pop(chat_id, None)
        tx, kb = bank_admin_page()
        edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data == "bk_adm_on":
        cfg = bank_cfg()
        cfg["on"] = not cfg["on"]
        save_db()
        tx, kb = bank_admin_page()
        edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data in ("bk_adm_min", "bk_adm_max", "bk_adm_life", "bk_adm_cmd"):
        key = data[7:]
        user_states[chat_id] = f"bank_set_{key}"
        temp_data[chat_id] = {"msg_id": msg_id}
        send_message(chat_id, render_body_text(_card("🏦 BANK SETTING") + f"<blockquote>{_BANK_ADMIN_SET[key][0]}</blockquote>"), reply_markup=get_cancel_kb())
    elif data == "bk_adm_users":
        tx, kb = bank_admin_users_page()
        edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data == "bk_adm_grant":
        user_states[chat_id] = "bank_grant"
        temp_data[chat_id] = {"msg_id": msg_id}
        send_message(chat_id, render_body_text(_card("🏦 GRANT ACCESS") + "<blockquote>Send the user's Telegram ID</blockquote>"), reply_markup=get_cancel_kb())
    elif data.startswith("bk_adm_auto_"):
        uid_auto = int(data[len("bk_adm_auto_"):])
        cfg = bank_cfg()
        lst = [int(x) for x in cfg.get("auto", [])]
        if uid_auto in lst:
            lst.remove(uid_auto)
        else:
            lst.append(uid_auto)
        cfg["auto"] = lst
        save_db()
        tx, kb = bank_admin_users_page()
        edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data.startswith("bk_adm_rev_"):
        bank_revoke(int(data[11:]))
        tx, kb = bank_admin_users_page()
        edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data == "bk_adm_pending":
        tx, kb = bank_admin_list_page("pending")
        edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data == "bk_adm_active":
        tx, kb = bank_admin_list_page("active")
        edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data.startswith("bk_adm_end_"):
        bank_finish(data[11:], forced=True)
        tx, kb = bank_admin_list_page("active")
        edit_message(chat_id, msg_id, tx, reply_markup=kb)
    elif data == "bk_adm_assign":
        user_states[chat_id] = "bank_assign_uid"
        temp_data[chat_id] = {"msg_id": msg_id}
        send_message(chat_id, render_body_text(_card("🎁 ASSIGN NUMBERS") + "<blockquote>Send the user's Telegram ID</blockquote>"), reply_markup=get_cancel_kb())
    elif data.startswith("bk_as_c_"):
        td = temp_data.get(chat_id, {})
        try:
            country = td["countries"][int(data[8:])]
        except Exception:
            answer_callback(cb_id, "Session expired, start again", True)
            return
        stock = bank_stock_countries().get(country, 0)
        if stock < 1:
            answer_callback(cb_id, "Out of stock", True)
            return
        td["country"] = country
        user_states[chat_id] = "bank_assign_amount"
        answer_callback(cb_id)
        edit_message(chat_id, msg_id, render_body_text(_card("🎁 ENTER AMOUNT") + ui_row("🌍", "COUNTRY", _bank_country_label(country))
                     + ui_row(PEM['rocket'], "IN STOCK", f"<b>{stock}</b>") + ui_note("Send the amount as a number.")), reply_markup=get_cancel_kb())
    elif data == "bk_as_ok":
        td = temp_data.pop(chat_id, {})
        user_states.pop(chat_id, None)
        if not all(k in td for k in ("uid", "country", "amount")):
            answer_callback(cb_id, "Session expired, start again", True)
            return
        ok, info = bank_admin_assign(td["uid"], td["country"], td["amount"], chat_id)
        if ok:
            answer_callback(cb_id, "Assigned")
            edit_message(chat_id, msg_id, render_body_text(_card("🎁 NUMBERS ASSIGNED") + ui_row(PEM['user'], "USER", f"<code>{info['uid']}</code>")
                         + ui_row("🌍", "COUNTRY", _bank_country_label(info["country"]))
                         + ui_row(PEM['num'], "NUMBERS", f"<b>{len(info['nums'])}</b>")
                         + ui_note(f"File sent to user · Order #{info['id']}")), reply_markup={"inline_keyboard": []})
        else:
            answer_callback(cb_id, str(info), True)
    elif data == "bk_as_no":
        temp_data.pop(chat_id, None)
        user_states.pop(chat_id, None)
        answer_callback(cb_id, "Cancelled")
        edit_message(chat_id, msg_id, render_body_text(_card("🎁 ASSIGN CANCELLED")), reply_markup={"inline_keyboard": []})
    else:
        answer_callback(cb_id)


# ------------------------------ auto-approve + per-user number control ------------------------------
def bank_is_auto(uid):
    """True when the admin gave this user the auto-approve permission (orders are delivered instantly)."""
    try:
        return int(uid) in [int(x) for x in bank_cfg().get("auto", [])]
    except Exception:
        return False


def user_live_numbers(uid):
    """{clean_number: (seconds_left, kind)} for every number currently active on this user's account (MY STATUS + bank)."""
    uid = int(uid)
    now = time.time()
    secs = number_active_seconds()
    sessions = []
    if uid in user_active_sessions:
        sessions.append(user_active_sessions[uid])
    sessions.extend(grace_sessions.get(uid, []))
    rows = {}
    for s in sessions:
        if s.get("bank"):
            kind, life = "BANK", _life_of(s)
        else:
            kind, life = "NORMAL", secs
        left = int(life - (now - s.get("assigned_at", 0)))
        if left <= 0:
            continue
        for n in s.get("nums", []):
            key = _clean_num(n)
            if key not in rows or rows[key][0] < left:
                rows[key] = (left, kind)
    return rows


def admin_deactivate_user_numbers(uid):
    """Take every active number off this user's account. Numbers go back to stock (other users can get them),
    OTPs on them go to the OTP groups only. Active bank orders are closed the same way (unused numbers return)."""
    uid = int(uid)
    raw = []
    with stock_lock:
        cur = user_active_sessions.pop(uid, None)
        if cur:
            raw.extend(cur.get("nums", []))
        keep = []
        for s in grace_sessions.get(uid, []):
            if s.get("bank"):
                keep.append(s)
            else:
                raw.extend(s.get("nums", []))
        if keep:
            grace_sessions[uid] = keep
        else:
            grace_sessions.pop(uid, None)
        for n in raw:
            stock_reservations.get(_sc(n), {}).pop(uid, None)
    bank_ids = [o["id"] for o in list(bank_orders().values()) if o.get("uid") == uid and o.get("status") == "active"]
    bank_count = sum(len(bank_orders()[oid].get("nums", [])) for oid in bank_ids if oid in bank_orders())
    for oid in bank_ids:
        try:
            bank_finish(oid, forced=True)
        except Exception:
            import traceback
            print("❌ deactivate: bank_finish failed:\n" + traceback.format_exc())
    save_db()
    return len(raw) + bank_count


def _um_numbers_view(uid):
    rows = user_live_numbers(uid)
    items = list(rows.items())
    lines = [f"{PEM['phone']} <code>+{k}</code>  ›  ⏳ <b>{_fmt_dur(left)}</b>  ·  {kind}" for k, (left, kind) in items[:30]]
    body = ("<blockquote>" + "\n".join(lines) + "</blockquote>") if lines else "<blockquote><i>No active numbers on this account.</i></blockquote>"
    if len(items) > 30:
        body += f"\n<i>+{len(items) - 30} more not shown</i>"
    txt = (
        _card("📡 USER ACTIVE NUMBERS")
        + ui_row(PEM['user'], "USER", f"<code>{uid}</code>")
        + ui_row("🟢", "ACTIVE", f"<b>{len(items)}</b>")
        + body + "\n"
        + ui_note("Deactivate All removes every number from this account. They go back to stock and OTPs go to the OTP groups only.")
    )
    kb = []
    if items:
        kb.append([{"text": f"Deactivate All ({len(items)})", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"um_deact_ask_{uid}"}])
    kb.append([{"text": "Refresh", "icon_custom_emoji_id": "5465368548702446780", "callback_data": f"um_act_{uid}"},
               {"text": "Back", "icon_custom_emoji_id": "5267490665117275176", "callback_data": "user_management"}])
    return render_body_text(txt), {"inline_keyboard": kb}


def _um_confirm_view(uid):
    n = len(user_live_numbers(uid))
    txt = (
        _card("⚠️ CONFIRM DEACTIVATE")
        + ui_row(PEM['user'], "USER", f"<code>{uid}</code>")
        + ui_row(PEM['num'], "NUMBERS", f"<b>{n}</b>")
        + ui_note("All active numbers will be removed from this account and returned to stock.")
    )
    kb = {"inline_keyboard": [[
        {"text": "Confirm", "icon_custom_emoji_id": "5352694861990501856", "callback_data": f"um_deact_ok_{uid}"},
        {"text": "Cancel", "icon_custom_emoji_id": "5420130255174145507", "callback_data": f"um_act_{uid}"}]]}
    return render_body_text(txt), kb


import traceback as _tb

def handle_message(msg):
    try:
        _handle_message_impl(msg)
    except Exception:
        print("❌ handle_message CRASH:\n" + _tb.format_exc())
        try:
            cid = msg.get("chat", {}).get("id")
            if cid and msg.get("chat", {}).get("type") == "private":
                send_message(cid, "⚠️ Something went wrong. Please try again.", parse_mode=None)
        except Exception:
            pass

def handle_callback(call):
    try:
        _handle_callback_impl(call)
    except Exception:
        print("❌ handle_callback CRASH:\n" + _tb.format_exc())
        try:
            answer_callback(call.get("id"), "⚠️ Something went wrong. Try again.", True)
        except Exception:
            pass

def main():
    global BOT_USERNAME
    res = api_call("getMe")
    if res.get("ok"):
        BOT_USERNAME = res["result"]["username"]
    print(f"🤖 Bot is starting... @{BOT_USERNAME}")
    print(f"🔒 WITHDRAW GROUP ID: {WITHDRAW_GROUP_ID}")
    load_seen()
    threading.Thread(target=_seen_saver_thread, daemon=True).start()
    threading.Thread(target=panel_monitor_thread, daemon=True).start()
    threading.Thread(target=traffic_cleaner_thread, daemon=True).start()
    threading.Thread(target=number_window_sweeper, daemon=True).start()
    bank_restore()
    threading.Thread(target=bank_sweeper_thread, daemon=True).start()
    threading.Thread(target=live_traffic_report_thread, daemon=True).start()
    threading.Thread(target=global_sms_listener, daemon=True).start()
    threading.Thread(target=voltx_sms_listener, daemon=True).start()
    threading.Thread(target=voltx_console_listener, daemon=True).start()
    threading.Thread(target=stex_console_listener, daemon=True).start()
    threading.Thread(target=firstroot_console_listener, daemon=True).start()
    threading.Thread(target=firstroot_sms_listener, daemon=True).start()
    threading.Thread(target=zenex_console_listener, daemon=True).start()
    threading.Thread(target=zenex_sms_listener, daemon=True).start()
    print("📡 Background APIs, Global SMS Listener & Fake OTP Generator Started!")
    executor = ThreadPoolExecutor(max_workers=100)
    # ওয়েবহুক সেট থাকলে getUpdates কাজ করে না, তাই আগে মুছে দেওয়া হচ্ছে
    api_call("deleteWebhook", {"drop_pending_updates": False})
    offset = None
    while True:
        try:
            params = {"timeout": 30, "allowed_updates": ["message", "callback_query"]}
            if offset is not None:
                params["offset"] = offset
            try:
                resp = tg_session.post(f"{BASE_URL}/getUpdates", json=params, timeout=45)
                updates = resp.json()
            except requests.exceptions.RequestException as e:
                print(f"⚠️ getUpdates network error: {e}")
                time.sleep(3)
                continue
            if not updates.get("ok"):
                print(f"❌ getUpdates error: {updates.get('description', updates)}")
                time.sleep(5)
                continue
            for update in updates.get("result", []):
                offset = update["update_id"] + 1
                if "message" in update:
                    executor.submit(handle_message, update["message"])
                elif "callback_query" in update:
                    executor.submit(handle_callback, update["callback_query"])
        except Exception as e:
            print(f"❌ Main loop error: {e}")
            time.sleep(2)

if __name__ == "__main__":
    main()