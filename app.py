import gzip
import json
import html
import math
import os
import uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import quote

import numpy as np
import pandas as pd
import requests
import streamlit as st
import threading
import time

try:
    from streamlit_autorefresh import st_autorefresh
except Exception:
    st_autorefresh = None

# ============================================================
# FO PRO TRADER ASSISTANT — LIVE UPSTOX VERSION
# Restored fuller trade-plan design:
# PoP, Entry, SL, Target 1-4, Exit, Delta, IV,
# PCR, OI support/resistance, live option chain and analysis.
# ============================================================

st.set_page_config(
    page_title="FO PRO Trader Assistant",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# App password login removed at the user's request.

API_BASE = "https://api.upstox.com"

st.markdown(
    """
<style>
.stApp { background:#f6f8fb; }
.block-container { padding-top:1rem; padding-bottom:2rem; max-width:1500px; }
.topbar {
    background:linear-gradient(100deg,#102a43,#1f4b73);
    padding:18px 24px; border-radius:14px; color:white; margin-bottom:18px;
}
.topbar-title {font-size:30px;font-weight:800;}
.topbar-sub {font-size:16px;opacity:.82;margin-top:3px;}
.status-pill {
    display:inline-block;padding:7px 12px;border-radius:20px;
    background:#1f9d55;color:white;font-size:15px;font-weight:700;
}
.card {
    background:white;border:1px solid #e7ebf0;border-radius:14px;
    padding:18px;margin-bottom:16px;box-shadow:0 2px 8px rgba(16,42,67,.04);
}
.section-title {font-size:23px;font-weight:800;color:#182230;margin-bottom:12px;}
.trade-call {
    background:#eaf8ef;border:1px solid #bde5c9;border-radius:12px;
    padding:14px 16px;font-weight:800;color:#147a3d;
}
.trade-put {
    background:#fff0f1;border:1px solid #f2c5c8;border-radius:12px;
    padding:14px 16px;font-weight:800;color:#b4232f;
}
.trade-neutral {
    background:#f2f4f7;border:1px solid #dfe3e8;border-radius:12px;
    padding:14px 16px;font-weight:800;color:#475467;
}

/* ============================================================
   REDESIGNED DASHBOARD VISUAL SYSTEM
   ============================================================ */
.topbar-dashboard {
    display:flex;align-items:center;justify-content:space-between;gap:18px;
}
.header-live,.live-block,.closed-block {
    color:#fff;padding:10px 16px;border-radius:9px;font-size:16px;
    font-weight:800;letter-spacing:.2px;text-align:center;white-space:nowrap;
}
.header-live { background:rgba(255,255,255,.14); }
.live-block { background:#16a34a; }
.closed-block { background:#dc2626; }
.hero-price {font-size:32px;font-weight:850;line-height:1.05;color:#182230;}
.section-heading {
    font-size:22px;font-weight:850;color:#182230;margin:20px 0 10px;
    letter-spacing:.15px;
}
.metric-card,.entry-card {
    background:#fff;border:1px solid #e7ebf0;border-radius:13px;
    padding:15px 14px;min-height:105px;box-shadow:0 2px 8px rgba(16,42,67,.035);
}
.metric-card span,.entry-card span,.decision-stats span,.status-grid span,
.option-grid span,.exit-rule span {
    display:block;font-size:13px;font-weight:800;color:#667085;letter-spacing:.55px;
}
.metric-card b,.entry-card b {display:block;font-size:23px;color:#182230;margin-top:8px;line-height:1.15;}
.metric-card small,.entry-card small {display:block;color:#98a2b3;font-size:13px;margin-top:7px;}
.metric-positive b {color:#147a3d;}.metric-negative b {color:#b4232f;}
.metric-support b {color:#147a3d;}.metric-resistance b {color:#b4232f;}
.metric-neutral b {color:#475467;}
.decision-card {
    border-radius:16px;padding:23px 25px;border:1px solid #dfe5eb;
    background:#fff;box-shadow:0 3px 12px rgba(16,42,67,.055);
}
.decision-call {border-color:#bde5c9;background:linear-gradient(180deg,#f5fcf7,#fff);}
.decision-put {border-color:#f2c5c8;background:linear-gradient(180deg,#fff7f7,#fff);}
.decision-neutral {border-color:#dfe3e8;background:#fbfcfd;}
.decision-main {font-size:35px;font-weight:900;text-align:center;line-height:1.1;}
.decision-call .decision-main {color:#147a3d;}.decision-put .decision-main {color:#b4232f;}.decision-neutral .decision-main {color:#475467;}
.decision-sub {text-align:center;color:#667085;margin:9px 0 20px;font-size:16px;}
.decision-stats {display:grid;grid-template-columns:repeat(4,1fr);gap:10px;}
.decision-stats>div {background:rgba(255,255,255,.78);border:1px solid #edf0f3;border-radius:10px;padding:11px;text-align:center;}
.decision-stats b {display:block;font-size:22px;margin-top:5px;color:#182230;}
.decision-stats .decision-value {display:block;font-size:22px;font-weight:800;margin-top:5px;color:#182230;}
.decision-stats .decision-value span {display:inline;font-size:14px;font-weight:600;color:#98a2b3;margin-left:3px;}
.status-panel {border-radius:14px;padding:18px 20px;border:1px solid #e4e7ec;background:#fff;box-shadow:0 2px 8px rgba(16,42,67,.035);}
.status-green {border-color:#bde5c9;background:#f4fbf6;}.status-yellow {border-color:#f1d79b;background:#fffbf1;}.status-red {border-color:#f2c5c8;background:#fff6f6;}.status-grey {border-color:#dfe3e8;background:#f8fafc;}
.status-title {font-size:25px;font-weight:900;text-align:center;margin-bottom:15px;}
.status-green .status-title{color:#147a3d}.status-yellow .status-title{color:#9a6700}.status-red .status-title{color:#b4232f}.status-grey .status-title{color:#475467}
.status-grid {display:grid;grid-template-columns:repeat(3,1fr);gap:12px;}
.status-grid>div {background:#fff;border:1px solid #e8ebef;border-radius:10px;padding:11px;text-align:center;}
.status-grid b {display:block;font-size:21px;color:#182230;margin-top:5px;}
.status-note {margin-top:12px;text-align:center;color:#667085;font-size:15px;line-height:1.5;}
.check-card {background:#fff;border:1px solid #e7ebf0;border-radius:14px;padding:8px 18px;box-shadow:0 2px 8px rgba(16,42,67,.035);}
.check-row {display:grid;grid-template-columns:1.35fr .8fr 2fr;align-items:center;gap:10px;padding:12px 3px;border-bottom:1px solid #eef0f2;}
.check-row>span {font-weight:750;color:#344054;font-size:16px;}.check-row small {color:#98a2b3;font-size:14px;}.check-pass{color:#147a3d}.check-wait{color:#9a6700}.check-fail{color:#b4232f}
.check-total {display:flex;justify-content:space-between;align-items:center;padding:13px 3px 7px;font-size:15px;font-weight:850;color:#667085;}.check-total b{font-size:21px;color:#182230;}
.option-card {border:1px solid #e5e7eb;border-radius:15px;background:#fff;padding:17px;box-shadow:0 2px 9px rgba(16,42,67,.035);}
.option-call {border-top:4px solid #16a34a;}.option-put {border-top:4px solid #dc2626;}.option-selected{box-shadow:0 4px 16px rgba(16,42,67,.09);}
.option-head {display:flex;justify-content:space-between;align-items:center;font-size:19px;font-weight:900;color:#182230;}.option-call .option-head>span:first-child{color:#147a3d}.option-put .option-head>span:first-child{color:#b4232f}
.selected-tag {font-size:12px;background:#eef7f0;color:#147a3d;padding:5px 8px;border-radius:12px;letter-spacing:.4px;}
.option-strike {font-size:27px;font-weight:900;color:#182230;margin:8px 0 14px;}.option-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;}.option-grid>div{background:#f8fafc;border-radius:9px;padding:9px;}.option-grid b{display:block;font-size:17px;margin-top:5px;color:#182230;}
.option-readiness {margin-top:13px;border-radius:8px;text-align:center;padding:8px;font-size:14px;font-weight:900;letter-spacing:.4px;}.option-readiness.status-green{color:#147a3d}.option-readiness.status-yellow{color:#9a6700}.option-readiness.status-red{color:#b4232f}.option-readiness.status-grey{color:#475467}
.option-empty {padding:28px 5px;color:#98a2b3;text-align:center;font-size:16px;}.option-muted{border-top:4px solid #98a2b3;}
.exit-rule {background:#f8fafc;border:1px solid #e7ebf0;border-radius:11px;padding:13px 15px;margin-top:12px;}.exit-rule b{display:block;color:#344054;font-size:15px;margin-top:5px;line-height:1.5;}
.why-card {background:#fff;border:1px solid #e7ebf0;border-radius:14px;padding:7px 18px;box-shadow:0 2px 8px rgba(16,42,67,.035);}.why-item{padding:10px 3px;border-bottom:1px solid #eef0f2;color:#344054;font-size:15px;}.why-item:last-child{border-bottom:0}.why-warning{color:#9a6700;background:#fffbf1;border-radius:7px;padding-left:9px;padding-right:9px;margin:5px 0;}
.sr-map {display:grid;grid-template-columns:1fr 1.15fr 1fr;align-items:stretch;gap:0;background:#fff;border:1px solid #e7ebf0;border-radius:15px;overflow:hidden;box-shadow:0 2px 8px rgba(16,42,67,.035);min-height:150px;}.sr-side{display:flex;flex-direction:column;justify-content:center;align-items:center;padding:18px;text-align:center;}.sr-side span{font-size:13px;font-weight:900;letter-spacing:.4px}.sr-side b{font-size:28px;margin:7px 0;color:#182230}.sr-side small{color:#667085;font-size:14px}.sr-resistance{background:#fff7f7}.sr-resistance span{color:#b4232f}.sr-support{background:#f4fbf6}.sr-support span{color:#147a3d}.sr-line{display:flex;flex-direction:column;justify-content:center;align-items:center;gap:8px;background:#fff;border-left:1px dashed #dfe3e8;border-right:1px dashed #dfe3e8;}.room-label{font-size:14px;color:#98a2b3;font-weight:700}.current-marker{font-size:20px;font-weight:900;color:#182230;background:#f2f4f7;border:1px solid #e1e5ea;border-radius:20px;padding:8px 14px}.current-marker span{font-size:12px;color:#667085;margin-left:5px;letter-spacing:.4px;}
.tab-alert{border-radius:12px;padding:14px 16px;margin-bottom:16px;line-height:1.55;font-size:15px;}.tab-positive{background:#f4fbf6;border:1px solid #bde5c9;color:#147a3d}.tab-danger{background:#fff6f6;border:1px solid #f2c5c8;color:#b4232f}
@media (max-width:900px){.decision-stats,.status-grid{grid-template-columns:repeat(2,1fr)}.option-grid{grid-template-columns:repeat(2,1fr)}.sr-map{grid-template-columns:1fr}.sr-line{padding:15px;border-top:1px dashed #dfe3e8;border-bottom:1px dashed #dfe3e8}.topbar-dashboard{align-items:flex-start}.header-live{display:none}}
@media (max-width:600px){.block-container{padding-left:.7rem;padding-right:.7rem}.decision-main{font-size:28px}.check-row{grid-template-columns:1fr .9fr}.check-row small{grid-column:1 / -1}.metric-card,.entry-card{min-height:95px}.option-grid{grid-template-columns:repeat(2,1fr)}}

/* ============================================================
   COLOR CLARITY UPGRADE — UI ONLY
   ============================================================ */
.stApp { background:linear-gradient(180deg,#f3f7fb 0%,#eef3f8 100%); }
.topbar-dashboard { background:linear-gradient(105deg,#0b1f3a 0%,#123f67 55%,#176b87 100%); box-shadow:0 8px 24px rgba(11,31,58,.16); }
.section-heading { color:#12395b; border-left:5px solid #1f8a9e; padding-left:10px; }
.metric-card { position:relative; overflow:hidden; border-top:4px solid #5b8def; background:linear-gradient(180deg,#ffffff,#f8fbff); }
.metric-card:nth-child(1) { border-top-color:#2563eb; }
.metric-card:nth-child(2) { border-top-color:#7c3aed; }
.metric-card:nth-child(3) { border-top-color:#0891b2; }
.metric-card:nth-child(4) { border-top-color:#16a34a; }
.metric-card:nth-child(5) { border-top-color:#dc2626; }
.metric-card:nth-child(6) { border-top-color:#f59e0b; }
.metric-card span { color:#52657a; }
.metric-card b { color:#102a43; }
.decision-card { border:2px solid #cbd5e1; box-shadow:0 8px 24px rgba(16,42,67,.08); }
.decision-call { background:linear-gradient(135deg,#ecfdf3,#f8fffb); border-color:#4ade80; }
.decision-call .decision-main { color:#087f3e; }
.decision-put { background:linear-gradient(135deg,#fff1f2,#fffafb); border-color:#fb7185; }
.decision-put .decision-main { color:#c81e3a; }
.decision-neutral { background:linear-gradient(135deg,#f8fafc,#eef2f7); border-color:#94a3b8; }
.decision-neutral .decision-main { color:#475569; }
.decision-stats>div { background:#fff; box-shadow:0 2px 8px rgba(15,23,42,.05); }
.decision-stats>div:nth-child(1) { border-top:3px solid #2563eb; }
.decision-stats>div:nth-child(2) { border-top:3px solid #16a34a; }
.decision-stats>div:nth-child(3) { border-top:3px solid #f59e0b; }
.decision-stats>div:nth-child(4) { border-top:3px solid #8b5cf6; }
.status-panel { box-shadow:0 5px 18px rgba(16,42,67,.06); }
.status-green { background:#ecfdf3; border-color:#4ade80; }
.status-yellow { background:#fffbeb; border-color:#fbbf24; }
.status-red { background:#fff1f2; border-color:#fb7185; }
.status-grey { background:#f1f5f9; border-color:#94a3b8; }
.check-pass { color:#087f3e; font-weight:800; }
.check-wait { color:#b45309; font-weight:800; }
.check-fail { color:#c81e3a; font-weight:800; }
.option-call { border-top:5px solid #16a34a; background:linear-gradient(180deg,#f0fdf4,#ffffff); }
.option-put { border-top:5px solid #dc2626; background:linear-gradient(180deg,#fff1f2,#ffffff); }
.option-selected { box-shadow:0 8px 22px rgba(15,23,42,.10); transform:translateY(-1px); }
.selected-tag { background:#dcfce7; color:#087f3e; border:1px solid #86efac; }
.option-readiness.status-green { background:#dcfce7; border:1px solid #86efac; }
.option-readiness.status-yellow { background:#fef3c7; border:1px solid #fbbf24; }
.option-readiness.status-red { background:#ffe4e6; border:1px solid #fb7185; }
.option-readiness.status-grey { background:#e2e8f0; border:1px solid #94a3b8; }
.option-grid>div { background:#f1f5f9; border:1px solid #e2e8f0; }
.sr-resistance { background:linear-gradient(180deg,#fff1f2,#fff); }
.sr-support { background:linear-gradient(180deg,#ecfdf3,#fff); }
.current-marker { background:#e0f2fe; border-color:#7dd3fc; color:#075985; }
.why-warning { background:#fffbeb; border-left:4px solid #f59e0b; }
.exit-rule { background:#eff6ff; border-color:#bfdbfe; }
.tab-positive { background:#ecfdf3; border-color:#86efac; }
.tab-danger { background:#fff1f2; border-color:#fb7185; }
</style>
""",
    unsafe_allow_html=True,
)


class UpstoxError(RuntimeError):
    pass


class UpstoxRateLimitError(UpstoxError):
    def __init__(self, message, retry_after=30):
        super().__init__(message)
        self.retry_after = int(retry_after or 30)


# Global pacing is intentionally conservative because Streamlit can rerun the
# script very quickly (manual refresh, auto-refresh, reconnects, etc.).
# This prevents request bursts from multiple app reruns/sessions.
_API_REQUEST_LOCK = threading.Lock()
_LAST_API_REQUEST = 0.0
_MIN_API_GAP = 0.50


def get_token():
    try:
        return str(st.secrets.get("UPSTOX_ACCESS_TOKEN", "")).strip()
    except Exception:
        return ""


TOKEN = get_token()

if not TOKEN:
    st.error(
        "Upstox access token is not configured. Add UPSTOX_ACCESS_TOKEN "
        "under Streamlit → App settings → Secrets, then reload the app."
    )
    st.stop()

HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/json",
    "Authorization": f"Bearer {TOKEN}",
}


def api_get(path, params=None, timeout=20):
    """GET from Upstox with pacing and explicit Cloudflare/429 handling.

    Important: a 429 is NOT retried immediately. Upstox/Cloudflare supplies a
    retry_after value, and hammering the endpoint while blocked can prolong the
    rate limit. The caller receives a clear, actionable error instead.
    """
    global _LAST_API_REQUEST

    # Keep requests from arriving in a tight burst after Streamlit reruns.
    with _API_REQUEST_LOCK:
        now = time.monotonic()
        wait_for = _MIN_API_GAP - (now - _LAST_API_REQUEST)
        if wait_for > 0:
            time.sleep(wait_for)
        _LAST_API_REQUEST = time.monotonic()

    try:
        response = requests.get(
            f"{API_BASE}{path}",
            headers=HEADERS,
            params=params,
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise UpstoxError(f"Network error while contacting Upstox: {exc}") from exc

    if response.status_code == 429:
        retry_after = 30
        try:
            body = response.json()
            if isinstance(body, dict):
                retry_after = int(body.get("retry_after") or 30)
                detail = body.get("detail") or body.get("message") or body
            else:
                detail = body
        except Exception:
            detail = response.text[:500]

        raise UpstoxRateLimitError(
            f"Upstox is rate-limiting this app (HTTP 429). "
            f"Please wait at least {retry_after} seconds before trying again. "
            f"The app has stopped sending requests while rate-limited.",
            retry_after=retry_after,
        )

    if response.status_code != 200:
        try:
            body = response.json()
            message = body.get("errors") or body.get("message") or body
        except Exception:
            message = response.text[:500]
        raise UpstoxError(f"Upstox API {response.status_code}: {message}")

    try:
        return response.json()
    except Exception as exc:
        raise UpstoxError("Upstox returned invalid JSON.") from exc


def fmt_price(value):
    try:
        x = float(value)
    except Exception:
        return "—"
    if np.isnan(x):
        return "—"
    return f"₹{x:,.2f}" if abs(x) < 1000 else f"₹{x:,.0f}"


def fmt_num(value):
    try:
        x = float(value)
    except Exception:
        return "—"
    if np.isnan(x):
        return "—"
    return f"{x:,.0f}"


def safe_float(value, default=np.nan):
    try:
        return float(value)
    except Exception:
        return default


def alias_symbol(symbol):
    """Normalize common index aliases and known company-name inputs."""
    raw = str(symbol or "").strip().upper()
    compact = "".join(ch for ch in raw if ch.isalnum())
    aliases = {
        "NIFTY50": "NIFTY",
        "NIFTYBANK": "BANKNIFTY",
        "NIFTYFIN": "FINNIFTY",
        "MIDCAPNIFTY": "MIDCPNIFTY",
        # Kaynes Technology company-name variants -> NSE F&O symbol.
        "KAYNESTECHNOLOGIES": "KAYNES",
        "KAYNESTECHNOLOGY": "KAYNES",
        "KAYNESTECHNOLOGYINDIALTD": "KAYNES",
        "KAYNESTECHNOLOGIESINDIALTD": "KAYNES",
    }
    return aliases.get(compact, raw)


def _search_queries_for_symbol(symbol):
    """Build safe Upstox search variants for symbol or company-name input."""
    raw = str(symbol or "").strip().upper()
    compact = "".join(ch for ch in raw if ch.isalnum())
    queries = []

    for value in (raw, compact):
        if value and value not in queries:
            queries.append(value[:50])

    # Upstox Instrument Search supports partial matching.  Prefix variants
    # make long company-name input such as KAYNESTECHNOLOGIES resolvable.
    if len(compact) >= 6:
        for n in (10, 8, 6):
            prefix = compact[:n]
            if prefix not in queries:
                queries.append(prefix)

    # Also try the first word for normal company-name input.
    words = [w for w in raw.replace("-", " ").split() if w]
    if words:
        first_word = "".join(ch for ch in words[0] if ch.isalnum())
        if len(first_word) >= 4 and first_word not in queries:
            queries.append(first_word[:50])

    return queries


@st.cache_data(ttl=60, show_spinner=False)
def search_underlying(symbol):
    """Resolve a real option-capable underlying across NSE and BSE.

    Frontend remains unchanged. The backend checks NSE first and then BSE,
    and only accepts an underlying when Upstox confirms that CE/PE contracts
    exist on that exchange. Company names are resolved through multiple safe
    Upstox search variants, so users do not need to know the exact NSE symbol.
    """
    original = str(symbol or "").strip().upper()
    symbol = alias_symbol(original)

    if not original:
        raise UpstoxError(
            "Please enter an NSE/BSE F&O stock symbol or company name, such as HDFCBANK, KAYNES or NIFTY."
        )

    queries = _search_queries_for_symbol(symbol)

    def _compact(value):
        return "".join(ch for ch in str(value or "").upper() if ch.isalnum())

    target = _compact(symbol)

    def _item_fields(item):
        return [
            _compact(item.get("trading_symbol")),
            _compact(item.get("short_name")),
            _compact(item.get("name")),
            _compact(item.get("underlying_symbol")),
        ]

    def _rank_item(item, query):
        q = _compact(query)
        if not q:
            return -1
        score = 0
        for field in _item_fields(item):
            if not field:
                continue
            if field == q:
                score = max(score, 1000)
            elif field.startswith(q):
                score = max(score, 800)
            elif q in field:
                score = max(score, 650)
            elif field in q and len(field) >= 4:
                score = max(score, 550)
        segment = str(item.get("segment") or "")
        if segment.endswith("_EQ") or segment.endswith("_INDEX"):
            score += 100
        elif segment.endswith("_FO"):
            score += 25
        return score

    def _resolve_for_exchange(exchange):
        expected_eq = f"{exchange}_EQ"
        expected_index = f"{exchange}_INDEX"
        expected_fo = f"{exchange}_FO"

        results = []
        seen_keys = set()

        # Search several variants instead of relying only on the exact input.
        # This fixes long company-name inputs while retaining normal symbol
        # lookup and the existing NSE/BSE exchange fallback.
        for query in queries:
            for segment in ("EQ", "INDEX"):
                try:
                    payload = api_get(
                        "/v2/instruments/search",
                        params={
                            "query": query,
                            "exchanges": exchange,
                            "segments": segment,
                            "page_number": 1,
                            "records": 30,
                        },
                    )
                except UpstoxError:
                    continue

                for item in payload.get("data", []) or []:
                    key = item.get("instrument_key")
                    if key and key in seen_keys:
                        continue
                    if key:
                        seen_keys.add(key)
                    results.append(item)

        # Exact normalized symbol wins.
        exact = [
            item for item in results
            if target and target in _item_fields(item)
            and str(item.get("segment", "")) in {expected_eq, expected_index}
        ]

        # Preserve the existing NSE index behaviour exactly.
        if exchange == "NSE" and symbol in {"NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY"}:
            indexes = [x for x in results if x.get("segment") == expected_index]
            direct = indexes[0] if indexes else None
        else:
            if exact:
                direct = sorted(exact, key=lambda x: _rank_item(x, symbol), reverse=True)[0]
            else:
                eligible = [
                    x for x in results
                    if x.get("segment") in {expected_eq, expected_index}
                ]
                direct = (
                    sorted(eligible, key=lambda x: max(_rank_item(x, q) for q in queries), reverse=True)[0]
                    if eligible else None
                )

        # A normal EQ/INDEX result is usable only when option contracts exist.
        if direct is not None:
            try:
                probe = api_get(
                    "/v2/option/contract",
                    params={"instrument_key": direct.get("instrument_key")},
                    timeout=30,
                )
                contracts = probe.get("data", []) or []
                if any(
                    str(c.get("segment", "")) == expected_fo
                    and str(c.get("instrument_type", "")).upper() in {"CE", "PE"}
                    for c in contracts
                ):
                    return direct
            except UpstoxError:
                pass

        # Fall back to the actual F&O segment and use its underlying_key.
        fo_candidates = {}
        for query in queries + [original]:
            query = str(query or "").strip().upper()
            if not query:
                continue
            try:
                payload = api_get(
                    "/v2/instruments/search",
                    params={
                        "query": query,
                        "exchanges": exchange,
                        "segments": "FO",
                        "page_number": 1,
                        "records": 100,
                    },
                )
            except UpstoxError:
                continue

            for item in payload.get("data", []) or []:
                if str(item.get("segment", "")) != expected_fo:
                    continue
                if str(item.get("instrument_type", "")).upper() not in {"CE", "PE", "FUT"}:
                    continue
                if item.get("underlying_type") not in {"EQUITY", "INDEX"}:
                    continue

                underlying_key = item.get("underlying_key")
                underlying_symbol = str(item.get("underlying_symbol") or "").strip().upper()
                if not underlying_key or not underlying_symbol:
                    continue

                score = _rank_item(item, query)
                if underlying_symbol == symbol:
                    score += 100
                if underlying_symbol == original:
                    score += 80
                if str(item.get("trading_symbol", "")).upper().startswith(symbol + " "):
                    score += 20
                if str(item.get("instrument_type", "")).upper() in {"CE", "PE"}:
                    score += 5

                current = fo_candidates.get(underlying_key)
                if current is None or score > current["score"]:
                    fo_candidates[underlying_key] = {"score": score, "item": item}

        if fo_candidates:
            best = sorted(
                fo_candidates.values(),
                key=lambda x: x["score"],
                reverse=True,
            )[0]["item"]
            underlying_key = best.get("underlying_key")
            underlying_symbol = str(best.get("underlying_symbol") or symbol).strip().upper()
            return {
                "name": best.get("name", ""),
                "segment": expected_eq if best.get("underlying_type") == "EQUITY" else expected_index,
                "exchange": exchange,
                "instrument_key": underlying_key,
                "trading_symbol": underlying_symbol,
                "short_name": best.get("name", ""),
                "underlying_symbol": underlying_symbol,
            }

        return None

    # Keep the existing NSE behaviour first; BSE is a backend fallback.
    for exchange in ("NSE", "BSE"):
        resolved = _resolve_for_exchange(exchange)
        if resolved is not None:
            return resolved

    raise UpstoxError(
        f"No NSE/BSE option-capable instrument found for '{original}'. "
        "Enter an NSE/BSE F&O stock symbol or company name such as HDFCBANK or KAYNES."
    )


@st.cache_data(ttl=300, show_spinner=False)
def get_contracts(underlying_key):
    payload = api_get(
        "/v2/option/contract",
        params={"instrument_key": underlying_key},
        timeout=30,
    )
    contracts = payload.get("data", [])
    if not contracts:
        raise UpstoxError("Upstox returned no option contracts for this instrument.")
    return contracts


def available_expiries(contracts):
    today = date.today().isoformat()
    return sorted(
        {
            str(item.get("expiry"))
            for item in contracts
            if item.get("expiry") and str(item.get("expiry")) >= today
        }
    )


@st.cache_data(ttl=45, show_spinner=False)
def get_option_chain(underlying_key, expiry):
    payload = api_get(
        "/v2/option/chain",
        params={
            "instrument_key": underlying_key,
            "expiry_date": expiry,
        },
        timeout=30,
    )
    rows = payload.get("data", [])
    if not rows:
        raise UpstoxError(f"No option-chain data returned for expiry {expiry}.")
    return rows


@st.cache_data(ttl=30, show_spinner=False)
def get_quote(instrument_key):
    payload = api_get(
        "/v3/market-quote/quotes",
        params={"instrument_key": instrument_key},
    )
    data = payload.get("data", {})
    if not data:
        raise UpstoxError("No live quote returned by Upstox.")
    return next(iter(data.values()))



@st.cache_data(ttl=90, show_spinner=False)
def get_intraday_candles(instrument_key, interval=5):
    """Current-session intraday candles used for entry timing."""
    path = (
        f"/v3/historical-candle/intraday/{quote(instrument_key, safe='')}"
        f"/minutes/{interval}"
    )
    payload = api_get(path, timeout=30)
    candles = payload.get("data", {}).get("candles", [])
    if not candles:
        return pd.DataFrame()
    df = pd.DataFrame(
        candles,
        columns=["timestamp", "open", "high", "low", "close", "volume", "oi"],
    )
    for column in ["open", "high", "low", "close", "volume", "oi"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    return df.sort_values("timestamp").reset_index(drop=True)


@st.cache_data(ttl=600, show_spinner=False)
def get_30m_candles(instrument_key):
    end_date = date.today()
    start_date = end_date - timedelta(days=90)
    path = (
        f"/v3/historical-candle/{quote(instrument_key, safe='')}"
        f"/minutes/30/{end_date.isoformat()}/{start_date.isoformat()}"
    )
    payload = api_get(path, timeout=30)
    candles = payload.get("data", {}).get("candles", [])
    if not candles:
        return pd.DataFrame()
    df = pd.DataFrame(
        candles,
        columns=["timestamp", "open", "high", "low", "close", "volume", "oi"],
    )
    for column in ["open", "high", "low", "close", "volume", "oi"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    return df.sort_values("timestamp").reset_index(drop=True)


@st.cache_data(ttl=1800, show_spinner=False)
def get_daily_candles(instrument_key):
    end_date = date.today()
    start_date = end_date - timedelta(days=220)
    path = (
        f"/v3/historical-candle/{quote(instrument_key, safe='')}"
        f"/days/1/{end_date.isoformat()}/{start_date.isoformat()}"
    )
    payload = api_get(path, timeout=30)
    candles = payload.get("data", {}).get("candles", [])
    if not candles:
        return pd.DataFrame()
    df = pd.DataFrame(
        candles,
        columns=["timestamp", "open", "high", "low", "close", "volume", "oi"],
    )
    for column in ["open", "high", "low", "close", "volume", "oi"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    return df.sort_values("timestamp").reset_index(drop=True)


def _rsi(close, period=14):
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def technicals(df, spot):
    """Trend, volatility, candle-quality and entry-timing features for one timeframe."""
    if df.empty or len(df) < 20:
        return {
            "rsi": 50.0, "ema20": spot, "ema50": spot, "atr": spot * 0.01,
            "trend": "Unavailable", "adx": 0.0, "momentum": 0.0,
            "volume_ratio": 1.0, "vwap": spot, "recent_high": spot,
            "recent_low": spot, "body_strength": 0.0, "close_location": 0.5,
            "breakout_up": False, "breakout_down": False, "volatility_pct": 1.0,
        }

    close = df["close"].astype(float)
    high = df["high"].astype(float)
    low = df["low"].astype(float)
    open_ = df["open"].astype(float)
    volume = df["volume"].fillna(0).astype(float)

    rsi = _rsi(close)
    ema20 = close.ewm(span=20, adjust=False).mean()
    ema50 = close.ewm(span=50, adjust=False).mean()
    prev_close = close.shift(1)
    tr = pd.concat([(high-low), (high-prev_close).abs(), (low-prev_close).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1/14, adjust=False).mean()

    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = pd.Series(np.where((up_move > down_move) & (up_move > 0), up_move, 0.0), index=df.index)
    minus_dm = pd.Series(np.where((down_move > up_move) & (down_move > 0), down_move, 0.0), index=df.index)
    atr_safe = atr.replace(0, np.nan)
    plus_di = 100 * plus_dm.ewm(alpha=1/14, adjust=False).mean() / atr_safe
    minus_di = 100 * minus_dm.ewm(alpha=1/14, adjust=False).mean() / atr_safe
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    adx = dx.ewm(alpha=1/14, adjust=False).mean()

    typical = (high + low + close) / 3
    if volume.sum() > 0:
        vwap = (typical * volume).cumsum() / volume.cumsum().replace(0, np.nan)
        latest_vwap = safe_float(vwap.iloc[-1], spot)
    else:
        latest_vwap = spot

    lookback = min(10, len(close)-1)
    momentum = ((close.iloc[-1] / close.iloc[-1-lookback] - 1) * 100) if lookback > 0 and close.iloc[-1-lookback] else 0.0
    vol_base = volume.rolling(20).median().iloc[-1]
    volume_ratio = volume.iloc[-1] / vol_base if vol_base and np.isfinite(vol_base) else 1.0

    e20 = safe_float(ema20.iloc[-1], spot)
    e50 = safe_float(ema50.iloc[-1], spot)
    r = safe_float(rsi.iloc[-1], 50.0)
    a = safe_float(atr.iloc[-1], spot * 0.01)
    adx_v = safe_float(adx.iloc[-1], 0.0)

    bullish = spot > e20 > e50
    bearish = spot < e20 < e50
    if bullish: trend = "Bullish"
    elif bearish: trend = "Bearish"
    else: trend = "Sideways"

    recent_high = safe_float(high.iloc[-11:-1].max(), spot) if len(high) > 11 else spot
    recent_low = safe_float(low.iloc[-11:-1].min(), spot) if len(low) > 11 else spot
    last_range = max(safe_float(high.iloc[-1]) - safe_float(low.iloc[-1]), 0.0)
    last_body = abs(safe_float(close.iloc[-1]) - safe_float(open_.iloc[-1]))
    body_strength = last_body / max(last_range, a * 0.10, 0.0001)
    close_location = (safe_float(close.iloc[-1]) - safe_float(low.iloc[-1])) / max(last_range, 0.0001)
    breakout_up = bool(close.iloc[-1] > recent_high + max(a * 0.05, spot * 0.0005))
    breakout_down = bool(close.iloc[-1] < recent_low - max(a * 0.05, spot * 0.0005))
    volatility_pct = a / max(spot, 1) * 100

    return {
        "rsi": r, "ema20": e20, "ema50": e50, "atr": max(a, spot*0.001),
        "trend": trend, "adx": adx_v, "momentum": momentum,
        "volume_ratio": volume_ratio, "vwap": latest_vwap,
        "recent_high": recent_high, "recent_low": recent_low,
        "body_strength": float(np.clip(body_strength, 0, 1.5)),
        "close_location": float(np.clip(close_location, 0, 1)),
        "breakout_up": breakout_up, "breakout_down": breakout_down,
        "volatility_pct": volatility_pct,
    }


def overall_trend(tf5, tf30, daily):
    trends = [tf5.get("trend"), tf30.get("trend"), daily.get("trend")]
    bullish = trends.count("Bullish")
    bearish = trends.count("Bearish")
    if bullish >= 2 and bearish == 0:
        return "Bullish", bullish
    if bearish >= 2 and bullish == 0:
        return "Bearish", bearish
    return "Mixed", max(bullish, bearish)


def timeframe_score(side, tf5, tf30, daily):
    desired = "Bullish" if side == "CE" else "Bearish"
    opposite = "Bearish" if side == "CE" else "Bullish"
    values = [tf5, tf30, daily]
    score = 0
    alignment = 0
    for tf in values:
        if tf.get("trend") == desired:
            score += 10
            alignment += 1
        elif tf.get("trend") == "Sideways":
            score += 3
        elif tf.get("trend") == opposite:
            score -= 8
    return float(np.clip(score, 0, 30)), alignment


def oi_levels(chain, spot):
    """Build practical OI support/resistance and OI-wall context.

    Uses a local strike band, then separates the nearest meaningful wall from
    the largest wall so a very distant strike does not dominate the decision.
    """
    valid = chain.dropna(subset=["Strike"]).copy()
    if valid.empty or not np.isfinite(spot):
        return spot, spot, np.nan, {"put_walls": [], "call_walls": [],
                                    "major_support": spot, "major_resistance": spot,
                                    "nearest_support": spot, "nearest_resistance": spot}

    # Keep OI analysis close enough to the underlying to remain actionable.
    band = valid[(valid["Strike"] >= spot * 0.90) & (valid["Strike"] <= spot * 1.10)].copy()
    if band.empty:
        band = valid.copy()

    band["PE OI"] = pd.to_numeric(band["PE OI"], errors="coerce").fillna(0)
    band["CE OI"] = pd.to_numeric(band["CE OI"], errors="coerce").fillna(0)
    band["PE Chg OI"] = pd.to_numeric(band["PE Chg OI"], errors="coerce").fillna(0)
    band["CE Chg OI"] = pd.to_numeric(band["CE Chg OI"], errors="coerce").fillna(0)

    below = band[band["Strike"] <= spot].copy()
    above = band[band["Strike"] >= spot].copy()

    # Nearest walls provide the immediate decision barrier.
    nearest_support = float(below["Strike"].max()) if not below.empty else float(band["Strike"].min())
    nearest_resistance = float(above["Strike"].min()) if not above.empty else float(band["Strike"].max())

    # Major walls use OI, but only among strikes on the correct side.
    support_row = below.loc[below["PE OI"].idxmax()] if not below.empty else band.loc[band["PE OI"].idxmax()]
    resistance_row = above.loc[above["CE OI"].idxmax()] if not above.empty else band.loc[band["CE OI"].idxmax()]

    major_support = float(support_row["Strike"])
    major_resistance = float(resistance_row["Strike"])

    total_call_oi = float(band["CE OI"].sum())
    total_put_oi = float(band["PE OI"].sum())
    pcr = total_put_oi / total_call_oi if total_call_oi > 0 else np.nan

    put_walls = band.nlargest(3, "PE OI")[["Strike", "PE OI", "PE Chg OI"]].to_dict("records")
    call_walls = band.nlargest(3, "CE OI")[["Strike", "CE OI", "CE Chg OI"]].to_dict("records")

    return (
        major_support,
        major_resistance,
        pcr,
        {
            "put_walls": put_walls,
            "call_walls": call_walls,
            "major_support": major_support,
            "major_resistance": major_resistance,
            "nearest_support": nearest_support,
            "nearest_resistance": nearest_resistance,
            "support_room_pct": max((spot - major_support) / max(spot, 1) * 100, 0),
            "resistance_room_pct": max((major_resistance - spot) / max(spot, 1) * 100, 0),
        },
    )


def nearest_row(chain, strike):
    if chain.empty or not np.isfinite(strike):
        return None
    index = (chain["Strike"] - strike).abs().idxmin()
    return chain.loc[index]


def normalize_chain(rows):
    """Normalize the Upstox option chain while preserving all useful Greeks/depth."""
    records = []
    for item in rows:
        strike = safe_float(item.get("strike_price"))
        call = item.get("call_options") or {}
        put = item.get("put_options") or {}
        call_market = call.get("market_data") or {}
        call_greeks = call.get("option_greeks") or {}
        put_market = put.get("market_data") or {}
        put_greeks = put.get("option_greeks") or {}

        call_oi = safe_float(call_market.get("oi"), 0)
        put_oi = safe_float(put_market.get("oi"), 0)
        call_prev_oi = safe_float(call_market.get("prev_oi"), 0)
        put_prev_oi = safe_float(put_market.get("prev_oi"), 0)

        records.append({
            "Strike": strike,
            "CE Key": call.get("instrument_key"),
            "CE LTP": safe_float(call_market.get("ltp")),
            "CE Bid": safe_float(call_market.get("bid_price")),
            "CE Ask": safe_float(call_market.get("ask_price")),
            "CE Bid Qty": safe_float(call_market.get("bid_qty"), 0),
            "CE Ask Qty": safe_float(call_market.get("ask_qty"), 0),
            "CE Prev Close": safe_float(call_market.get("close_price")),
            "CE OI": call_oi,
            "CE Chg OI": call_oi - call_prev_oi,
            "CE Volume": safe_float(call_market.get("volume"), 0),
            "CE IV": safe_float(call_greeks.get("iv")),
            "CE Delta": safe_float(call_greeks.get("delta")),
            "CE Gamma": safe_float(call_greeks.get("gamma")),
            "CE Theta": safe_float(call_greeks.get("theta")),
            "CE Vega": safe_float(call_greeks.get("vega")),
            "CE PoP": safe_float(call_greeks.get("pop")),
            "PE Key": put.get("instrument_key"),
            "PE LTP": safe_float(put_market.get("ltp")),
            "PE Bid": safe_float(put_market.get("bid_price")),
            "PE Ask": safe_float(put_market.get("ask_price")),
            "PE Bid Qty": safe_float(put_market.get("bid_qty"), 0),
            "PE Ask Qty": safe_float(put_market.get("ask_qty"), 0),
            "PE Prev Close": safe_float(put_market.get("close_price")),
            "PE OI": put_oi,
            "PE Chg OI": put_oi - put_prev_oi,
            "PE Volume": safe_float(put_market.get("volume"), 0),
            "PE IV": safe_float(put_greeks.get("iv")),
            "PE Delta": safe_float(put_greeks.get("delta")),
            "PE Gamma": safe_float(put_greeks.get("gamma")),
            "PE Theta": safe_float(put_greeks.get("theta")),
            "PE Vega": safe_float(put_greeks.get("vega")),
            "PE PoP": safe_float(put_greeks.get("pop")),
        })
    if not records:
        return pd.DataFrame()
    return pd.DataFrame(records).sort_values("Strike").reset_index(drop=True)


def _pct_distance(a, b):
    a, b = safe_float(a), safe_float(b)
    if not np.isfinite(a) or not np.isfinite(b) or b == 0:
        return np.nan
    return abs(a - b) / abs(b) * 100


def market_regime(tf5, tf30, daily, spot):
    """Classify the current environment without changing the visible UI."""
    trends = [tf5.get("trend"), tf30.get("trend"), daily.get("trend")]
    adx5 = safe_float(tf5.get("adx"), 0)
    adx30 = safe_float(tf30.get("adx"), 0)
    atr_pct = safe_float(tf5.get("atr"), spot * 0.01) / max(spot, 1) * 100
    momentum = safe_float(tf5.get("momentum"), 0)
    breakout_up = bool(tf5.get("breakout_up"))
    breakout_down = bool(tf5.get("breakout_down"))

    if breakout_up and momentum > 0:
        regime = "BREAKOUT"
    elif breakout_down and momentum < 0:
        regime = "BREAKDOWN"
    elif atr_pct >= 1.5 or adx5 >= 32:
        regime = "HIGH VOLATILITY"
    elif adx5 < 17 and adx30 < 20 and len(set([t for t in trends if t])) <= 2:
        regime = "RANGE"
    elif trends.count("Bullish") >= 2:
        regime = "TRENDING UP"
    elif trends.count("Bearish") >= 2:
        regime = "TRENDING DOWN"
    else:
        regime = "MIXED"
    return regime


def oi_levels(chain, spot):
    """Build support/resistance plus OI behaviour and wall strength."""
    valid = chain.dropna(subset=["Strike"]).copy()
    if valid.empty or not np.isfinite(spot):
        return spot, spot, np.nan, {
            "put_walls": [], "call_walls": [], "major_support": spot,
            "major_resistance": spot, "nearest_support": spot,
            "nearest_resistance": spot, "support_strength": 0,
            "resistance_strength": 0, "ce_behavior": "Unknown", "pe_behavior": "Unknown",
        }

    band = valid[(valid["Strike"] >= spot * 0.90) & (valid["Strike"] <= spot * 1.10)].copy()
    if band.empty:
        band = valid.copy()
    for c in ["PE OI", "CE OI", "PE Chg OI", "CE Chg OI", "PE LTP", "CE LTP"]:
        band[c] = pd.to_numeric(band[c], errors="coerce").fillna(0)

    below = band[band["Strike"] <= spot].copy()
    above = band[band["Strike"] >= spot].copy()
    nearest_support = float(below["Strike"].max()) if not below.empty else float(band["Strike"].min())
    nearest_resistance = float(above["Strike"].min()) if not above.empty else float(band["Strike"].max())

    support_row = below.loc[below["PE OI"].idxmax()] if not below.empty else band.loc[band["PE OI"].idxmax()]
    resistance_row = above.loc[above["CE OI"].idxmax()] if not above.empty else band.loc[band["CE OI"].idxmax()]
    major_support = float(support_row["Strike"])
    major_resistance = float(resistance_row["Strike"])

    total_call_oi = float(band["CE OI"].sum())
    total_put_oi = float(band["PE OI"].sum())
    pcr = total_put_oi / total_call_oi if total_call_oi > 0 else np.nan

    put_walls = band.nlargest(3, "PE OI")[["Strike", "PE OI", "PE Chg OI"]].to_dict("records")
    call_walls = band.nlargest(3, "CE OI")[["Strike", "CE OI", "CE Chg OI"]].to_dict("records")

    # Relative wall strength prevents a tiny OI spike from being treated as a major barrier.
    put_max = max(float(band["PE OI"].max()), 1.0)
    call_max = max(float(band["CE OI"].max()), 1.0)
    support_strength = float(np.clip(support_row["PE OI"] / put_max * 100, 0, 100))
    resistance_strength = float(np.clip(resistance_row["CE OI"] / call_max * 100, 0, 100))

    # OI behaviour is directional context, not proof of writing/unwinding.
    def behaviour(oi, chg, ltp, prev_oi):
        if chg > 0 and ltp <= 0:
            return "OI BUILDUP"
        if chg > 0:
            return "OI BUILDUP"
        if chg < 0:
            return "OI UNWINDING"
        return "NEUTRAL"

    ce_behavior = behaviour(resistance_row["CE OI"], resistance_row["CE Chg OI"], resistance_row.get("CE LTP", 0), 0)
    pe_behavior = behaviour(support_row["PE OI"], support_row["PE Chg OI"], support_row.get("PE LTP", 0), 0)

    return major_support, major_resistance, pcr, {
        "put_walls": put_walls, "call_walls": call_walls,
        "major_support": major_support, "major_resistance": major_resistance,
        "nearest_support": nearest_support, "nearest_resistance": nearest_resistance,
        "support_room_pct": max((spot - major_support) / max(spot, 1) * 100, 0),
        "resistance_room_pct": max((major_resistance - spot) / max(spot, 1) * 100, 0),
        "support_strength": support_strength, "resistance_strength": resistance_strength,
        "ce_behavior": ce_behavior, "pe_behavior": pe_behavior,
        "support_chg_oi": safe_float(support_row.get("PE Chg OI"), 0),
        "resistance_chg_oi": safe_float(resistance_row.get("CE Chg OI"), 0),
    }


def nearest_row(chain, strike):
    if chain.empty or not np.isfinite(strike):
        return None
    index = (chain["Strike"] - strike).abs().idxmin()
    return chain.loc[index]



def oi_price_behavior(row, prefix):
    """Classify price/OI interaction using the current option snapshot.

    The labels are context only. Because prev_oi/close_price are session-reference
    fields, they are not treated as proof of intraday institutional activity.
    """
    ltp = safe_float(row.get(f"{prefix} LTP"))
    prev_close = safe_float(row.get(f"{prefix} Prev Close"))
    chg_oi = safe_float(row.get(f"{prefix} Chg OI"), 0)
    if not np.isfinite(ltp) or not np.isfinite(prev_close) or prev_close <= 0:
        return "UNKNOWN"
    price_up = ltp > prev_close * 1.002
    price_down = ltp < prev_close * 0.998
    if price_up and chg_oi > 0: return "LONG BUILDUP"
    if price_down and chg_oi > 0: return "SHORT BUILDUP"
    if price_up and chg_oi < 0: return "SHORT COVERING"
    if price_down and chg_oi < 0: return "LONG UNWINDING"
    return "NEUTRAL"

def score_option(row, side, spot, pcr, tf5, tf30, daily, chain,
                 support=None, resistance=None, oi_wall_info=None, regime="MIXED",
                 mode="BUY"):
    """Realistic 0-100 setup-quality score.

    The score is deliberately calibrated as a quality grade, not a probability.
    It uses bounded component scores and explicit conflict penalties so a setup
    cannot reach the high 90s merely because several indicators agree.
    """
    prefix = "CE" if side == "CE" else "PE"
    premium = safe_float(row[f"{prefix} LTP"])
    delta = safe_float(row[f"{prefix} Delta"])
    iv = safe_float(row[f"{prefix} IV"])
    gamma = safe_float(row[f"{prefix} Gamma"])
    theta = safe_float(row[f"{prefix} Theta"])
    vega = safe_float(row[f"{prefix} Vega"])
    pop = safe_float(row[f"{prefix} PoP"])
    chg_oi = safe_float(row[f"{prefix} Chg OI"], 0)
    oi_behavior = oi_price_behavior(row, prefix)
    volume = safe_float(row[f"{prefix} Volume"], 0)
    oi = safe_float(row[f"{prefix} OI"], 0)
    bid = safe_float(row[f"{prefix} Bid"])
    ask = safe_float(row[f"{prefix} Ask"])
    bid_qty = safe_float(row[f"{prefix} Bid Qty"], 0)
    ask_qty = safe_float(row[f"{prefix} Ask Qty"], 0)

    is_sell = mode == "SELL"
    desired = ("Bearish" if side == "CE" else "Bullish") if is_sell else ("Bullish" if side == "CE" else "Bearish")
    opposite = "Bullish" if desired == "Bearish" else "Bearish"
    tf_points_raw, alignment = timeframe_score("PE" if is_sell and side == "CE" else "CE" if is_sell and side == "PE" else side, tf5, tf30, daily)
    trends = [tf5.get("trend"), tf30.get("trend"), daily.get("trend")]

    # 1) Multi-timeframe structure.
    trend_points = 0.0
    for trend in trends:
        if trend == desired:
            trend_points += 8.0
        elif trend == "Sideways":
            trend_points += 3.0
        elif trend == opposite:
            trend_points -= 7.0
    trend_points = float(np.clip(trend_points, 0, 24))

    # 2) Intraday momentum / RSI.
    momentum = safe_float(tf5.get("momentum"), 0)
    rsi = safe_float(tf5.get("rsi"), 50)
    momentum_points = 0.0
    if tf5.get("trend") == desired:
        momentum_points += 5
    if (not is_sell and side == "CE") or (is_sell and side == "PE"):
        if 52 <= rsi <= 68: momentum_points += 4
        elif 68 < rsi <= 72: momentum_points += 2
        if momentum > 0: momentum_points += 4
    else:
        if 32 <= rsi <= 48: momentum_points += 4
        elif 28 <= rsi < 32: momentum_points += 2
        if momentum < 0: momentum_points += 4
    if safe_float(tf5.get("adx"), 0) >= 25:
        momentum_points += 2
    momentum_points = float(np.clip(momentum_points, 0, 15))

    # 3) VWAP alignment.
    vwap = safe_float(tf5.get("vwap"), spot)
    vwap_gap_pct = (spot - vwap) / max(spot, 1) * 100 if np.isfinite(vwap) else 0
    vwap_points = 0.0
    if (not is_sell and side == "CE") or (is_sell and side == "PE"):
        if spot > vwap and momentum > 0: vwap_points = 10
        elif spot > vwap: vwap_points = 7
        elif spot >= vwap * 0.998: vwap_points = 3
    else:
        if spot < vwap and momentum < 0: vwap_points = 10
        elif spot < vwap: vwap_points = 7
        elif spot <= vwap * 1.002: vwap_points = 3

    # 4) Regime fit. A breakout is good for directional BUYs but risky for
    # short-premium SELLs, even when the underlying direction is favorable.
    regime_points = 0.0
    if is_sell:
        if regime == "RANGE": regime_points = 12
        elif side == "CE" and regime in {"TRENDING DOWN", "BREAKDOWN"}: regime_points = 12
        elif side == "PE" and regime in {"TRENDING UP", "BREAKOUT"}: regime_points = 8
        elif regime in {"TRENDING UP", "TRENDING DOWN"}: regime_points = 6
        elif regime in {"BREAKOUT", "BREAKDOWN"}: regime_points = 0
        elif regime == "HIGH VOLATILITY": regime_points = 2
    else:
        if side == "CE" and regime in {"TRENDING UP", "BREAKOUT"}: regime_points = 10
        elif side == "PE" and regime in {"TRENDING DOWN", "BREAKDOWN"}: regime_points = 10
        elif regime == "HIGH VOLATILITY": regime_points = 5
        elif regime == "RANGE": regime_points = 2

    # 5) OI structure.
    oi_points = 0.0
    wall_room = np.nan
    if oi_wall_info:
        if side == "CE":
            wall_room = (resistance - spot) / max(spot, 1) * 100
            wall_strength = safe_float(oi_wall_info.get("resistance_strength"), 0)
            wall_chg = safe_float(oi_wall_info.get("resistance_chg_oi"), 0)
        else:
            wall_room = (spot - support) / max(spot, 1) * 100
            wall_strength = safe_float(oi_wall_info.get("support_strength"), 0)
            wall_chg = safe_float(oi_wall_info.get("support_chg_oi"), 0)
        if wall_strength >= 70: oi_points += 6
        elif wall_strength >= 40: oi_points += 4
        elif wall_strength >= 20: oi_points += 2
        if is_sell:
            if wall_chg > 0: oi_points += 5
            elif wall_chg == 0: oi_points += 2
        else:
            if wall_chg > 0: oi_points += 4
            elif wall_chg < 0: oi_points += 2
    if oi_behavior in {"LONG BUILDUP", "SHORT BUILDUP"}:
        oi_points += 2
    elif oi_behavior in {"SHORT COVERING", "LONG UNWINDING"}:
        oi_points -= 1
    oi_points = float(np.clip(oi_points, 0, 15))

    # 6) Option liquidity / execution quality.
    abs_delta = abs(delta) if np.isfinite(delta) else np.nan
    spread_pct = (
        max(ask - bid, 0) / max((ask + bid) / 2, 0.01) * 100
        if np.isfinite(ask) and np.isfinite(bid) and ask > 0 and bid > 0 else 999
    )
    depth_ratio = min(bid_qty, ask_qty) / max(max(bid_qty, ask_qty), 1)
    liquidity_points = 0.0
    if spread_pct <= 1: liquidity_points += 5
    elif spread_pct <= 2: liquidity_points += 4
    elif spread_pct <= 3: liquidity_points += 2
    elif spread_pct <= 4: liquidity_points += 1
    if volume >= 10000: liquidity_points += 4
    elif volume >= 3000: liquidity_points += 3
    elif volume >= 1000: liquidity_points += 2
    elif volume >= 500: liquidity_points += 1
    if oi >= 10000: liquidity_points += 3
    elif oi >= 3000: liquidity_points += 2
    elif oi > 0: liquidity_points += 1
    if depth_ratio >= 0.50: liquidity_points += 3
    elif depth_ratio >= 0.25: liquidity_points += 2
    elif depth_ratio > 0: liquidity_points += 1
    liquidity_points = float(np.clip(liquidity_points, 0, 15))

    # 7) Strike location and room to the relevant OI wall.
    distance_pct = abs(float(row["Strike"]) - spot) / max(spot, 1) * 100
    strike_points = 5 if distance_pct <= 1 else 4 if distance_pct <= 2 else 2 if distance_pct <= 3 else 0
    room_points = 0
    if np.isfinite(wall_room):
        if wall_room >= 2.0: room_points = 6
        elif wall_room >= 1.25: room_points = 4
        elif wall_room >= 0.75: room_points = 2
        elif wall_room >= 0.50: room_points = 1
    room_quality = float(np.clip(strike_points + room_points, 0, 11))

    # 8) Greeks / IV context. This is deliberately small so Greeks cannot
    # manufacture a high score without underlying confirmation.
    greek_points = 0.0
    if np.isfinite(abs_delta):
        if is_sell:
            if 0.18 <= abs_delta <= 0.35: greek_points += 3
            elif 0.15 <= abs_delta <= 0.45: greek_points += 2
            elif 0.10 <= abs_delta <= 0.50: greek_points += 1
        else:
            if 0.45 <= abs_delta <= 0.65: greek_points += 3
            elif 0.35 <= abs_delta <= 0.75: greek_points += 2
            elif 0.30 <= abs_delta <= 0.80: greek_points += 1
    if np.isfinite(iv):
        if is_sell:
            if 20 <= iv <= 45: greek_points += 2
            elif 45 < iv <= 60: greek_points += 1
            elif iv < 12: greek_points -= 1
        else:
            if 20 <= iv <= 50: greek_points += 1
            elif iv >= 80: greek_points -= 2
    if np.isfinite(theta) and np.isfinite(premium) and premium > 0:
        theta_pct = abs(theta) / premium
        if is_sell and theta_pct > 0.02: greek_points += 1
        elif not is_sell and theta_pct > 0.15: greek_points -= 2
    greek_points = float(np.clip(greek_points, 0, 6))

    # PoP is intentionally capped at 4 points and never acts as a proxy for
    # strategy win probability.
    pop_points = float(np.clip((pop - 55) / 4.0, 0, 4)) if np.isfinite(pop) else 0

    # Explicit conflicts. These are applied after component scoring so one
    # strong feature cannot hide a structural contradiction.
    conflict_penalty = 0.0
    if tf5.get("trend") == opposite: conflict_penalty += 8
    if tf30.get("trend") == opposite and daily.get("trend") == opposite: conflict_penalty += 6
    if (not is_sell and side == "CE" and spot < vwap * 0.997) or (not is_sell and side == "PE" and spot > vwap * 1.003):
        conflict_penalty += 5
    if is_sell and regime in {"BREAKOUT", "BREAKDOWN"}: conflict_penalty += 8
    if spread_pct > 4: conflict_penalty += 8
    if not np.isfinite(abs_delta): conflict_penalty += 6

    # Base maximum before penalties is 100. The score is intentionally harder
    # to push above 90: 90+ means very strong confluence, not merely a good setup.
    raw = (trend_points + momentum_points + vwap_points + regime_points +
           oi_points + liquidity_points + room_quality + greek_points + pop_points)
    # Normalize against the theoretical component maximum instead of simply
    # clipping the raw sum. This prevents a setup from reaching 95-100 merely
    # because several components can each award points above the intended
    # 100-point scale.
    theoretical_max = 110.0 if not is_sell else 112.0
    score = float(np.clip((raw / theoretical_max) * 100.0 - conflict_penalty, 0, 100))

    return {
        "score": score, "premium": premium, "delta": delta, "iv": iv,
        "gamma": gamma, "theta": theta, "vega": vega, "pop": pop,
        "chg_oi": chg_oi, "oi_behavior": oi_behavior, "volume": volume, "oi": oi,
        "bid_qty": bid_qty, "ask_qty": ask_qty, "depth_ratio": depth_ratio,
        "spread_pct": spread_pct, "alignment": alignment, "distance_pct": distance_pct,
        "quality": liquidity_points, "vwap": vwap, "vwap_gap_pct": vwap_gap_pct,
        "room_pct": wall_room, "regime_points": regime_points,
        "greek_adjust": greek_points, "conflict_penalty": conflict_penalty,
        "trend_points": trend_points, "momentum_points": momentum_points,
        "vwap_points": vwap_points, "oi_points": oi_points,
        "liquidity_points": liquidity_points, "room_quality": room_quality,
        "greek_points": greek_points, "pop_points": pop_points,
    }

def adaptive_buy_levels(entry, side, spot, support, resistance, tf5, delta, iv, risk_profile):
    """Derive option levels from underlying ATR + Delta instead of fixed premium multiples."""
    atr = max(safe_float(tf5.get("atr"), spot * 0.01), spot * 0.001)
    abs_delta = max(abs(safe_float(delta, 0.50)), 0.25)
    risk_mult = {"Conservative": 0.55, "Balanced": 0.70, "Aggressive": 0.85}.get(risk_profile, 0.70)
    underlying_risk = atr * risk_mult
    # First-order premium sensitivity. Add a modest volatility cushion when IV is high.
    iv_factor = 1.0 + max(min((safe_float(iv, 20) - 25) / 200, 0.25), -0.05)
    premium_risk = max(entry * 0.12, underlying_risk * abs_delta * iv_factor)
    sl = max(entry - premium_risk, entry * 0.55)

    t1_risk = premium_risk * {"Conservative": 1.15, "Balanced": 1.30, "Aggressive": 1.45}.get(risk_profile, 1.30)
    t2_risk = premium_risk * {"Conservative": 1.70, "Balanced": 2.00, "Aggressive": 2.30}.get(risk_profile, 2.00)
    t3_risk = premium_risk * {"Conservative": 2.30, "Balanced": 2.70, "Aggressive": 3.10}.get(risk_profile, 2.70)
    t4_risk = premium_risk * {"Conservative": 2.85, "Balanced": 3.40, "Aggressive": 4.00}.get(risk_profile, 3.40)
    target1 = entry + t1_risk
    target2 = entry + t2_risk
    target3 = entry + t3_risk
    target4 = entry + t4_risk

    # Do not advertise an impossible target if the underlying barrier is extremely close.
    barrier = resistance if side == "CE" else support
    room = max((barrier - spot) if side == "CE" else (spot - barrier), 0)
    if room > 0 and room < atr * 0.80:
        target2 = min(target2, entry + premium_risk * 1.55)
        target3 = min(target3, entry + premium_risk * 1.90)
        target4 = min(target4, entry + premium_risk * 2.25)
    if target2 <= target1:
        target2 = target1 + max(entry * 0.08, premium_risk * 0.35)
    if target3 <= target2:
        target3 = target2 + max(entry * 0.08, premium_risk * 0.35)
    if target4 <= target3:
        target4 = target3 + max(entry * 0.08, premium_risk * 0.35)

    return round(sl, 2), round(target1, 2), round(target2, 2), round(target3, 2), round(target4, 2)


def build_plan(row, side, spot, support, resistance, pcr, tf5, tf30, daily,
               risk_profile, chain, oi_wall_info=None, regime="MIXED"):
    if row is None:
        return None
    scored = score_option(row, side, spot, pcr, tf5, tf30, daily, chain,
                          support=support, resistance=resistance,
                          oi_wall_info=oi_wall_info, regime=regime, mode="BUY")
    ask = safe_float(row[f"{side} Ask"])
    ltp = safe_float(row[f"{side} LTP"])
    entry = ask if np.isfinite(ask) and ask > 0 else ltp
    if not np.isfinite(entry) or entry <= 0:
        return None

    sl, target1, target2, target3, target4 = adaptive_buy_levels(entry, side, spot, support, resistance,
                                                                    tf5, scored["delta"], scored["iv"], risk_profile)
    rr1 = (target1 - entry) / max(entry - sl, 0.01)
    rr2 = (target2 - entry) / max(entry - sl, 0.01)
    rr3 = (target3 - entry) / max(entry - sl, 0.01)
    rr4 = (target4 - entry) / max(entry - sl, 0.01)

    atr = max(tf5.get("atr", spot * 0.01), spot * 0.001)
    trigger_buffer = max(atr * 0.12, spot * 0.001)
    recent_high = safe_float(tf5.get("recent_high"), resistance)
    recent_low = safe_float(tf5.get("recent_low"), support)
    body_strength = safe_float(tf5.get("body_strength"), 0)
    close_location = safe_float(tf5.get("close_location"), 0.5)
    volume_ratio = safe_float(tf5.get("volume_ratio"), 1.0)

    if side == "CE":
        trigger_level = max(resistance, recent_high) + trigger_buffer
        trigger_hit = spot >= trigger_level
        candle_confirmed = (
            tf5.get("trend") == "Bullish" and momentum_positive(tf5) and
            rsi_ok_for_breakout(tf5, "CE") and close_location >= 0.60 and body_strength >= 0.35
        )
        volume_confirmed = volume_ratio >= 1.05
        extension_pct = (spot - vwap_value(tf5, spot)) / max(spot, 1) * 100
        late_entry = extension_pct > max(1.8, atr / max(spot, 1) * 100 * 1.8)
        trigger = f"Enter only after spot breaks {fmt_price(trigger_level)} with a strong 5m close and volume confirmation."
        exit_rule = f"Exit if spot loses support {fmt_price(support)} or premium hits {fmt_price(sl)}. After Target 1, trail below the latest 5m swing low."
    else:
        trigger_level = min(support, recent_low) - trigger_buffer
        trigger_hit = spot <= trigger_level
        candle_confirmed = (
            tf5.get("trend") == "Bearish" and momentum_negative(tf5) and
            rsi_ok_for_breakout(tf5, "PE") and close_location <= 0.40 and body_strength >= 0.35
        )
        volume_confirmed = volume_ratio >= 1.05
        extension_pct = (vwap_value(tf5, spot) - spot) / max(spot, 1) * 100
        late_entry = extension_pct > max(1.8, atr / max(spot, 1) * 100 * 1.8)
        trigger = f"Enter only after spot breaks {fmt_price(trigger_level)} with a strong 5m close and volume confirmation."
        exit_rule = f"Exit if spot reclaims resistance {fmt_price(resistance)} or premium hits {fmt_price(sl)}. After Target 1, trail above the latest 5m swing high."

    hard_fail = []
    if tf5.get("trend") in {"Bearish" if side == "CE" else "Bullish"}:
        hard_fail.append("5m trend conflict")
    if scored["spread_pct"] > 3:
        hard_fail.append("wide option spread")
    if not np.isfinite(scored["delta"]) or not (0.30 <= abs(scored["delta"]) <= 0.80):
        hard_fail.append("poor delta")
    if scored["volume"] < 1000:
        hard_fail.append("weak option liquidity")
    if scored["oi"] <= 0:
        hard_fail.append("no option OI")
    vwap = vwap_value(tf5, spot)
    if side == "CE" and spot < vwap * 0.997:
        hard_fail.append("price below VWAP")
    if side == "PE" and spot > vwap * 1.003:
        hard_fail.append("price above VWAP")
    wall_room = (resistance - spot) / max(spot, 1) * 100 if side == "CE" else (spot - support) / max(spot, 1) * 100
    if wall_room < 0.50 and not trigger_hit:
        hard_fail.append("OI wall too close")
    if late_entry:
        hard_fail.append("late entry / overextended")
    if scored["conflict_penalty"] >= 12:
        hard_fail.append("multi-factor conflict")

    if not trigger_hit:
        readiness = "WAIT FOR TRIGGER"
    elif not candle_confirmed or not volume_confirmed:
        readiness = "WAIT FOR CONFIRMATION"
    elif late_entry:
        readiness = "LATE ENTRY"
    else:
        readiness = "READY"

    # A BUY quality score must also reflect entry risk. These penalties stop
    # strong directional indicators from producing an unrealistically high
    # score when the option is late, trapped near a wall, or has poor payoff.
    buy_risk_penalty = 0.0
    if late_entry:
        buy_risk_penalty += 8
    if wall_room < 0.75:
        buy_risk_penalty += 8
    elif wall_room < 1.00:
        buy_risk_penalty += 4
    if rr1 < 0.80:
        buy_risk_penalty += 5
    elif rr1 < 1.00:
        buy_risk_penalty += 2
    adjusted_score = float(np.clip(scored["score"] - buy_risk_penalty, 0, 100))

    return {
        "side": side, "strike": float(row["Strike"]), "entry": float(entry),
        "sl": sl, "target1": target1, "target2": target2, "target3": target3, "target4": target4,
        "pop": scored["pop"], "delta": scored["delta"], "iv": scored["iv"],
        "score": adjusted_score, "rr1": rr1, "rr2": rr2, "rr3": rr3, "rr4": rr4,
        "trigger": trigger, "trigger_level": trigger_level, "trigger_hit": trigger_hit,
        "candle_confirmed": candle_confirmed, "volume_confirmed": volume_confirmed,
        "readiness": readiness, "fail_reasons": hard_fail,
        "score_gate": scored["score"] >= 65, "watch_score_gate": scored["score"] >= 58,
        "alignment_gate": scored["alignment"] >= 2,
        "pop_ok": np.isfinite(scored["pop"]) and scored["pop"] >= 45,
        "strong_pop": np.isfinite(scored["pop"]) and scored["pop"] >= 55,
        "exit": exit_rule, "oi": scored["oi"], "chg_oi": scored["chg_oi"], "oi_behavior": scored["oi_behavior"],
        "volume": scored["volume"], "spread_pct": scored["spread_pct"],
        "alignment": scored["alignment"], "vwap": scored["vwap"],
        "room_pct": scored["room_pct"], "gamma": scored["gamma"],
        "theta": scored["theta"], "vega": scored["vega"],
        "regime": regime, "late_entry": late_entry, "risk_penalty": buy_risk_penalty,
    }


def vwap_value(tf, spot):
    return safe_float(tf.get("vwap"), spot)


def momentum_positive(tf):
    return safe_float(tf.get("momentum"), 0) > 0


def momentum_negative(tf):
    return safe_float(tf.get("momentum"), 0) < 0


def rsi_ok_for_breakout(tf, side):
    r = safe_float(tf.get("rsi"), 50)
    return 52 <= r <= 72 if side == "CE" else 28 <= r <= 48


def build_sell_plan(row, side, spot, support, resistance, pcr, tf5, tf30, daily,
                    risk_profile, chain, oi_wall_info=None, regime="MIXED"):
    """Build a premium-selling plan using the same calibrated quality framework.

    SELL scores are intentionally stricter than BUY scores. A high option PoP
    cannot compensate for a poor market regime, weak liquidity, close wall or
    unattractive risk/reward.
    """
    if row is None:
        return None
    prefix = "CE" if side == "CE" else "PE"
    ltp = safe_float(row[f"{prefix} LTP"])
    bid = safe_float(row[f"{prefix} Bid"])
    ask = safe_float(row[f"{prefix} Ask"])
    entry = bid if np.isfinite(bid) and bid > 0 else ltp
    if not np.isfinite(entry) or entry <= 0:
        return None

    scored = score_option(row, side, spot, pcr, tf5, tf30, daily, chain,
                          support=support, resistance=resistance,
                          oi_wall_info=oi_wall_info, regime=regime, mode="SELL")
    delta = scored["delta"]
    iv = scored["iv"]
    gamma = scored["gamma"]
    theta = scored["theta"]
    vega = scored["vega"]
    oi = scored["oi"]
    chg_oi = scored["chg_oi"]
    volume = scored["volume"]
    spread_pct = scored["spread_pct"]
    depth_ratio = scored["depth_ratio"]
    long_pop = safe_float(row[f"{prefix} PoP"])
    # Keep the legacy display meaning, but do not treat it as a measured win rate.
    short_pop = 100.0 - long_pop if np.isfinite(long_pop) else np.nan
    abs_delta = abs(delta) if np.isfinite(delta) else np.nan
    oi_behavior = scored["oi_behavior"]

    wall_room = ((resistance - spot) / max(spot, 1) * 100
                 if side == "CE" else
                 (spot - support) / max(spot, 1) * 100)

    # Adaptive seller risk.
    atr = max(safe_float(tf5.get("atr"), spot * 0.01), spot * 0.001)
    underlying_risk = atr * {"Conservative": 0.50, "Balanced": 0.65, "Aggressive": 0.80}.get(risk_profile, 0.65)
    premium_risk = max(
        entry * 0.18,
        underlying_risk * max(abs_delta if np.isfinite(abs_delta) else 0.20, 0.20)
        * (1 + max((safe_float(iv, 20) - 30) / 200, 0))
    )
    sl = round(entry + premium_risk, 2)
    target1 = round(max(entry - premium_risk * 0.90, entry * 0.45), 2)
    target2 = round(max(entry - premium_risk * 1.35, entry * 0.25), 2)
    target3 = round(max(entry - premium_risk * 1.80, entry * 0.15), 2)
    target4 = round(max(entry - premium_risk * 2.25, entry * 0.05), 2)
    if target2 >= target1:
        target2 = round(max(entry * 0.30, target1 - entry * 0.10), 2)
    if target3 >= target2:
        target3 = round(max(entry * 0.15, target2 - entry * 0.10), 2)
    if target4 >= target3:
        target4 = round(max(entry * 0.05, target3 - entry * 0.10), 2)

    rr1 = (entry - target1) / max(sl - entry, 0.01)
    rr2 = (entry - target2) / max(sl - entry, 0.01)
    rr3 = (entry - target3) / max(sl - entry, 0.01)
    rr4 = (entry - target4) / max(sl - entry, 0.01)

    # Seller-specific quality penalties. These are the main calibration change:
    # a setup with a near wall or poor T1 reward cannot remain in the 90s.
    risk_penalty = 0.0
    if wall_room < 0.75:
        risk_penalty += 18
    elif wall_room < 1.00:
        risk_penalty += 10
    elif wall_room < 1.50:
        risk_penalty += 5

    if rr1 < 0.75:
        risk_penalty += 8
    elif rr1 < 1.00:
        risk_penalty += 5
    if rr2 < 1.20:
        risk_penalty += 3

    if regime in {"BREAKOUT", "BREAKDOWN"}:
        risk_penalty += 8
    if spread_pct > 3:
        risk_penalty += 7
    if depth_ratio < 0.20:
        risk_penalty += 4
    if np.isfinite(abs_delta) and abs_delta > 0.45:
        risk_penalty += 5
    if np.isfinite(gamma) and gamma > 0 and np.isfinite(abs_delta) and abs_delta > 0.35:
        risk_penalty += 3

    score = float(np.clip(scored["score"] - risk_penalty, 0, 100))

    hard_fail = []
    if tf5.get("trend") == ("Bullish" if side == "CE" else "Bearish"):
        hard_fail.append("5m trend conflict")
    if spread_pct > 4:
        hard_fail.append("wide option spread")
    if not np.isfinite(abs_delta) or not (0.15 <= abs_delta <= 0.55):
        hard_fail.append("delta unsuitable for selling")
    if volume < 500:
        hard_fail.append("weak option liquidity")
    if oi <= 0:
        hard_fail.append("no option OI")
    if not np.isfinite(short_pop) or short_pop < 50:
        hard_fail.append("low strategy PoP")
    if side == "CE" and spot >= resistance:
        hard_fail.append("resistance breached")
    if side == "PE" and spot <= support:
        hard_fail.append("support breached")
    if wall_room < 0.75:
        hard_fail.append("insufficient room to wall")
    if regime in {"BREAKOUT", "BREAKDOWN"}:
        hard_fail.append("breakout regime unsuitable for short premium")
    if rr1 < 0.75:
        hard_fail.append("poor target 1 risk/reward")
    if score < 60:
        hard_fail.append("quality score below threshold")

    if side == "CE":
        trigger = f"Sell only while spot remains below {fmt_price(resistance)} and 5m shows rejection/weakness; avoid fresh shorts after a breakout."
        exit_rule = f"Exit if spot sustains above resistance {fmt_price(resistance)} or premium reaches {fmt_price(sl)}. Book profit progressively."
    else:
        trigger = f"Sell only while spot remains above {fmt_price(support)} and 5m shows rejection/strength; avoid fresh shorts after a breakdown."
        exit_rule = f"Exit if spot sustains below support {fmt_price(support)} or premium reaches {fmt_price(sl)}. Book profit progressively."

    readiness = "READY" if not hard_fail and score >= 65 and np.isfinite(short_pop) and short_pop >= 55 else "NO TRADE"
    return {
        "side": side, "strike": float(row["Strike"]),
        "action": "CALL SELL" if side == "CE" else "PUT SELL",
        "entry": entry, "sl": sl, "target1": target1, "target2": target2, "target3": target3, "target4": target4,
        "pop": short_pop, "long_pop": long_pop, "delta": delta, "iv": iv,
        "oi_behavior": oi_behavior, "gamma": gamma, "theta": theta, "vega": vega,
        "score": score, "rr1": rr1, "rr2": rr2, "rr3": rr3, "rr4": rr4,
        "trigger": trigger, "trigger_level": resistance if side == "CE" else support,
        "trigger_hit": not hard_fail, "fail_reasons": hard_fail,
        "oi": oi, "chg_oi": chg_oi, "volume": volume, "spread_pct": spread_pct,
        "alignment": scored["alignment"], "vwap": scored["vwap"], "room_pct": wall_room,
        "readiness": readiness, "exit": exit_rule, "regime": regime,
        "depth_ratio": depth_ratio, "risk_penalty": risk_penalty,
    }


# ============================================================
# BACKEND QUALITY / LOGGING HELPERS — NO UI CHANGES
# ============================================================
def _signal_log_path():
    return "/tmp/fo_pro_trader_signal_log.csv"


def log_signal(symbol, expiry, decision, plan, spot, pcr, support, resistance, tf5, tf30, daily, regime):
    """Append selected signals for objective forward testing. No UI is changed."""
    if not plan or decision == "NO TRADE":
        return
    try:
        row = {
            "timestamp": datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(),
            "symbol": symbol, "expiry": expiry, "decision": decision,
            "spot": spot, "strike": plan.get("strike"), "pop": plan.get("pop"),
            "score": plan.get("score"), "entry": plan.get("entry"), "sl": plan.get("sl"),
            "target1": plan.get("target1"), "target2": plan.get("target2"),
            "delta": plan.get("delta"), "iv": plan.get("iv"),
            "gamma": plan.get("gamma"), "theta": plan.get("theta"), "vega": plan.get("vega"),
            "pcr": pcr, "support": support, "resistance": resistance,
            "vwap": tf5.get("vwap"), "trend5": tf5.get("trend"),
            "trend30": tf30.get("trend"), "trend_daily": daily.get("trend"),
            "regime": regime,
        }
        df = pd.DataFrame([row])
        path = _signal_log_path()
        if __import__("os").path.exists(path):
            df.to_csv(path, mode="a", header=False, index=False)
        else:
            df.to_csv(path, index=False)
    except Exception:
        pass


# ============================================================
# PAPER-TRADING LEDGER — LIVE QUOTES ONLY, NO BROKER ORDERS
# ============================================================
PAPER_COLUMNS = [
    "trade_id", "opened_at", "symbol", "expiry", "action", "side", "is_credit_spread",
    "long_strike", "short_strike", "entry_value", "stop_loss", "target1", "target2",
    "target3", "target4", "lot_size", "lots", "quantity", "cost_per_lot",
    "status", "last_mark", "last_updated", "exit_price", "exit_reason", "closed_at",
    "gross_pnl", "net_pnl", "model_pop", "quality_score", "strategy_kind", "legs_json",
]


def _paper_ledger_path():
    # Local CSV is retained as a fallback/import source, but is not durable on
    # Streamlit Community Cloud. Configure Supabase secrets for durable storage.
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "fo_pro_paper_trades.csv")


def _paper_supabase_config():
    """Return durable-storage config when Supabase secrets are configured."""
    try:
        url = str(st.secrets.get("SUPABASE_URL", "")).strip().rstrip("/")
        key = str(st.secrets.get("SUPABASE_SERVICE_ROLE_KEY", "")).strip()
    except Exception:
        url, key = "", ""
    if url and key:
        return url, key
    return None


def _paper_supabase_request(method, params=None, payload=None):
    config = _paper_supabase_config()
    if not config:
        raise RuntimeError("Supabase persistent storage is not configured.")
    base_url, service_key = config
    headers = {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }
    try:
        response = requests.request(
            method,
            f"{base_url}/rest/v1/fo_paper_ledger",
            headers=headers,
            params=params,
            json=payload,
            timeout=20,
        )
    except requests.RequestException as exc:
        raise RuntimeError(f"Could not reach Supabase paper-trade storage: {exc}") from exc
    if response.status_code not in (200, 201, 204):
        detail = response.text[:800] if response.text else f"HTTP {response.status_code}"
        raise RuntimeError(
            f"Supabase paper-trade storage returned HTTP {response.status_code}: {detail}. "
            "Check the table and Streamlit secrets; existing trades were not replaced with an empty ledger."
        )
    if not response.content:
        return None
    try:
        return response.json()
    except ValueError:
        return None


def _normalize_paper_ledger(frame):
    frame = frame.copy()
    for col in PAPER_COLUMNS:
        if col not in frame.columns:
            frame[col] = np.nan
    numeric_cols = [
        "long_strike", "short_strike", "entry_value", "stop_loss", "target1", "target2",
        "target3", "target4", "lot_size", "lots", "quantity", "cost_per_lot", "last_mark",
        "exit_price", "gross_pnl", "net_pnl", "model_pop", "quality_score",
    ]
    for col in numeric_cols:
        frame[col] = pd.to_numeric(frame[col], errors="coerce").astype(float)
    text_cols = [
        "trade_id", "opened_at", "symbol", "expiry", "action", "side",
        "status", "last_updated", "exit_reason", "closed_at", "strategy_kind", "legs_json",
    ]
    for col in text_cols:
        frame[col] = frame[col].fillna("").astype(object)
    return frame[PAPER_COLUMNS]


def _paper_credit_spread_width(trade):
    """Infer the defined-risk width from saved legs, falling back to vertical strikes."""
    try:
        raw_legs = str(trade.get("legs_json", "") or "").strip()
        legs = json.loads(raw_legs) if raw_legs and raw_legs not in ("nan", "None", "[]") else []
        widths = []
        if isinstance(legs, list) and legs:
            for option_side in ("CE", "PE"):
                strikes = [safe_float(leg.get("strike"), np.nan) for leg in legs
                           if str(leg.get("side", "")).upper() == option_side]
                strikes = [x for x in strikes if np.isfinite(x)]
                if len(strikes) >= 2:
                    widths.append(max(strikes) - min(strikes))
        if widths:
            positive = [x for x in widths if x > 0]
            return max(positive) if positive else np.nan
        long_strike = safe_float(trade.get("long_strike"), np.nan)
        short_strike = safe_float(trade.get("short_strike"), np.nan)
        if np.isfinite(long_strike) and np.isfinite(short_strike):
            width = abs(long_strike - short_strike)
            return width if width > 0 else np.nan
    except Exception:
        pass
    return np.nan


def _tighten_existing_open_credit_stops(frame):
    """One-time-safe migration: tighten overly distant stops on existing open credit trades."""
    frame = _normalize_paper_ledger(frame)
    changed = False
    for idx, trade in frame.iterrows():
        if str(trade.get("status", "")).upper() != "OPEN":
            continue
        if str(trade.get("is_credit_spread", "False")).lower() not in ("true", "1", "yes"):
            continue
        entry = safe_float(trade.get("entry_value"), np.nan)
        if not np.isfinite(entry) or entry <= 0:
            continue
        width = _paper_credit_spread_width(trade)
        proposed = round(entry * 1.25, 2)
        if np.isfinite(width) and width > entry:
            proposed = min(proposed, round(width, 2))
        proposed = max(proposed, round(entry + 0.01, 2))
        old_stop = safe_float(trade.get("stop_loss"), np.nan)
        # Never widen a stop that is already tighter than the new rule.
        new_stop = min(old_stop, proposed) if np.isfinite(old_stop) and old_stop > entry else proposed
        new_stop = round(new_stop, 2)
        if not np.isfinite(old_stop) or abs(old_stop - new_stop) >= 0.005:
            frame.at[idx, "stop_loss"] = new_stop
            changed = True
    return _normalize_paper_ledger(frame), changed


def _paper_local_load():
    """Read the local recovery ledger without ever treating a read error as empty."""
    path = _paper_ledger_path()
    if not os.path.exists(path):
        return pd.DataFrame(columns=PAPER_COLUMNS)
    try:
        return _normalize_paper_ledger(pd.read_csv(path))
    except Exception as exc:
        raise RuntimeError(
            f"Could not read the local recovery copy at {path}: {exc}. "
            "The app has not replaced it with an empty ledger."
        ) from exc


def _paper_local_save(frame):
    """Atomically save a local recovery copy before attempting network storage."""
    frame = _normalize_paper_ledger(frame)
    path = _paper_ledger_path()
    folder = os.path.dirname(path) or "."
    os.makedirs(folder, exist_ok=True)
    temp_path = path + ".tmp"
    backup_path = path + ".bak"
    if os.path.exists(path):
        try:
            import shutil
            shutil.copy2(path, backup_path)
        except Exception:
            pass
    frame.to_csv(temp_path, index=False)
    os.replace(temp_path, path)


def _paper_merge_ledgers(primary, secondary):
    """Merge by trade ID, keeping the most recently updated version of each trade."""
    a = _normalize_paper_ledger(primary)
    b = _normalize_paper_ledger(secondary)
    if a.empty:
        return b
    if b.empty:
        return a
    combined = pd.concat([a, b], ignore_index=True)
    combined["_sort_time"] = combined["last_updated"].astype(str)
    combined["_sort_time"] = combined["_sort_time"].where(
        combined["_sort_time"].str.len() > 0, combined["opened_at"].astype(str)
    )
    combined = combined.sort_values("_sort_time").drop_duplicates(
        subset=["trade_id"], keep="last"
    )
    combined = combined.drop(columns=["_sort_time"], errors="ignore")
    return _normalize_paper_ledger(combined.reset_index(drop=True))


def _paper_remote_write(frame):
    """Write one complete ledger document to Supabase."""
    records = json.loads(_normalize_paper_ledger(frame).to_json(orient="records", date_format="iso"))
    _paper_supabase_request(
        "POST",
        params={"on_conflict": "id"},
        payload={
            "id": "main",
            "trades": records,
            "updated_at": datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(timespec="seconds"),
        },
    )


def _load_paper_ledger():
    """
    Prefer Supabase, but fall back to the local recovery copy on DNS/network/API
    failure. When Supabase returns, merge local-only trades into the remote
    ledger and sync the merged result back to both locations.
    """
    local_frame = _paper_local_load()
    if not _paper_supabase_config():
        st.session_state["_paper_storage_mode"] = "LOCAL_ONLY"
        st.session_state["_paper_storage_warning"] = (
            "Supabase is not configured. Paper trades are being saved to this "
            "app's local recovery CSV; Streamlit Cloud may erase it on restart or redeploy."
        )
        return local_frame

    try:
        rows = _paper_supabase_request(
            "GET", params={"id": "eq.main", "select": "trades"}
        )
        remote_frame = pd.DataFrame(columns=PAPER_COLUMNS)
        if rows:
            trades = rows[0].get("trades") or []
            remote_frame = _normalize_paper_ledger(
                pd.DataFrame(trades, columns=PAPER_COLUMNS)
            )
        merged = _paper_merge_ledgers(remote_frame, local_frame)

        # Sync if the local recovery copy contains trades/updates missing remotely,
        # or if the remote ledger has changed since the local copy.
        remote_ids = set(remote_frame["trade_id"].astype(str)) if not remote_frame.empty else set()
        merged_ids = set(merged["trade_id"].astype(str)) if not merged.empty else set()
        if merged_ids != remote_ids or not merged.equals(remote_frame):
            _paper_remote_write(merged)
        _paper_local_save(merged)
        st.session_state["_paper_storage_mode"] = "SUPABASE"
        st.session_state["_paper_storage_warning"] = ""
        return merged
    except Exception as exc:
        st.session_state["_paper_storage_mode"] = "LOCAL_RECOVERY"
        st.session_state["_paper_storage_warning"] = (
            f"Supabase is temporarily unreachable: {exc} "
            "The app is using its local recovery copy and will retry Supabase on the next refresh. "
            "This local copy is not guaranteed to survive a Streamlit Cloud restart/redeployment."
        )
        return local_frame


def _save_paper_ledger(frame):
    """
    Save locally first, then sync to Supabase. A temporary DNS/network outage
    does not block paper-trade recording or manual closure. The UI reports which
    storage location accepted the latest save.
    """
    frame = _normalize_paper_ledger(frame)
    _paper_local_save(frame)
    if not _paper_supabase_config():
        st.session_state["_paper_storage_mode"] = "LOCAL_ONLY"
        st.session_state["_paper_storage_warning"] = (
            "Paper trade saved to the local recovery CSV only. Configure/fix Supabase "
            "for durable storage across Streamlit Cloud restarts and redeployments."
        )
        return "LOCAL_ONLY"

    try:
        rows = _paper_supabase_request(
            "GET", params={"id": "eq.main", "select": "trades"}
        )
        remote_frame = pd.DataFrame(columns=PAPER_COLUMNS)
        if rows:
            remote_frame = _normalize_paper_ledger(
                pd.DataFrame(rows[0].get("trades") or [], columns=PAPER_COLUMNS)
            )
        merged = _paper_merge_ledgers(remote_frame, frame)
        _paper_remote_write(merged)
        _paper_local_save(merged)
        st.session_state["_paper_storage_mode"] = "SUPABASE"
        st.session_state["_paper_storage_warning"] = ""
        return "SUPABASE"
    except Exception as exc:
        st.session_state["_paper_storage_mode"] = "LOCAL_RECOVERY"
        st.session_state["_paper_storage_warning"] = (
            f"Saved to the local recovery copy, but Supabase sync is pending: {exc} "
            "The local copy may be lost if Streamlit Cloud restarts/redeploys before sync succeeds."
        )
        return "LOCAL_RECOVERY"


def _paper_current_trade_mark(chain_frame, trade):
    """Executable-side close estimate for legacy verticals and saved multi-leg strategies."""
    try:
        raw_legs = str(trade.get("legs_json", "") or "").strip()
        legs = json.loads(raw_legs) if raw_legs and raw_legs not in ("nan", "None", "[]") else []
        if isinstance(legs, list) and len(legs) >= 3:
            close_value = 0.0
            for leg in legs:
                side = str(leg.get("side", "CE"))
                strike = safe_float(leg.get("strike"), np.nan)
                action = str(leg.get("action", "")).upper()
                row = nearest_row(chain_frame, strike)
                if row is None or side not in {"CE", "PE"}:
                    return np.nan
                # To close: buy back a short at ask; sell a long at bid.
                quote_col = f"{side} {'Ask' if action == 'SELL' else 'Bid'}"
                px = safe_float(row.get(quote_col), np.nan)
                if not np.isfinite(px) or px <= 0:
                    return np.nan
                close_value += px if action == "SELL" else -px
            return float(max(close_value, 0.0))

        side = str(trade.get("side", "CE"))
        long_row = nearest_row(chain_frame, float(trade.get("long_strike")))
        short_row = nearest_row(chain_frame, float(trade.get("short_strike")))
        if long_row is None or short_row is None:
            return np.nan
        long_bid = safe_float(long_row.get(f"{side} Bid"))
        short_ask = safe_float(short_row.get(f"{side} Ask"))
        if not np.isfinite(long_bid) or not np.isfinite(short_ask) or long_bid <= 0 or short_ask <= 0:
            return np.nan
        is_credit = str(trade.get("is_credit_spread", "False")).lower() in ("true", "1", "yes")
        mark = (short_ask - long_bid) if is_credit else (long_bid - short_ask)
        return float(max(mark, 0.0)) if np.isfinite(mark) else np.nan
    except Exception:
        return np.nan


def _paper_current_spread_mark(chain_frame, side, long_strike, short_strike, is_credit):
    """Compatibility wrapper retained for existing callers."""
    return _paper_current_trade_mark(chain_frame, {
        "side": side, "long_strike": long_strike, "short_strike": short_strike,
        "is_credit_spread": is_credit,
    })


def _update_paper_trades_for_snapshot(frame, symbol_value, expiry_value, chain_frame, timestamp):
    """Refresh marks for matching open trades; ONLY the user can close a trade."""
    if frame.empty or chain_frame is None or chain_frame.empty:
        return frame, False
    changed = False
    for idx, trade in frame.iterrows():
        if str(trade.get("status", "")) != "OPEN":
            continue
        if str(trade.get("symbol", "")) != str(symbol_value) or str(trade.get("expiry", "")) != str(expiry_value):
            continue
        mark = _paper_current_trade_mark(chain_frame, trade)
        if not np.isfinite(mark):
            continue
        is_credit = str(trade.get("is_credit_spread", "False")).lower() in ("true", "1", "yes")
        entry = safe_float(trade.get("entry_value"))
        qty = safe_float(trade.get("quantity"), 0.0)
        costs = safe_float(trade.get("cost_per_lot"), 0.0) * safe_float(trade.get("lots"), 1.0)
        if not all(np.isfinite(x) for x in (entry, qty, costs)):
            continue
        gross = ((entry - mark) if is_credit else (mark - entry)) * qty
        frame.at[idx, "last_mark"] = round(mark, 2)
        frame.at[idx, "last_updated"] = timestamp
        frame.at[idx, "gross_pnl"] = round(gross, 2)
        frame.at[idx, "net_pnl"] = round(gross - costs, 2)
        # Stop-loss and target are advisory levels. They never close a paper
        # trade automatically; the user closes it explicitly in the tracker.
        changed = True
    return frame, changed


def _refresh_all_open_paper_trades(frame, timestamp, preferred_symbol=None,
                                   preferred_expiry=None, preferred_chain=None):
    """Refresh every open spread from Upstox; never auto-close any trade."""
    if frame.empty:
        return frame, False, []
    open_rows = frame[frame["status"].astype(str) == "OPEN"]
    if open_rows.empty:
        return frame, False, []

    changed_any = False
    errors = []
    pairs = list(dict.fromkeys(
        (str(row.get("symbol", "")).strip(), str(row.get("expiry", "")).strip())
        for _, row in open_rows.iterrows()
        if str(row.get("symbol", "")).strip() and str(row.get("expiry", "")).strip()
    ))
    for symbol_value, expiry_value in pairs:
        try:
            if (str(symbol_value) == str(preferred_symbol)
                    and str(expiry_value) == str(preferred_expiry)
                    and preferred_chain is not None and not preferred_chain.empty):
                chain_frame = preferred_chain
            else:
                underlying = search_underlying(symbol_value)
                underlying_key = str(underlying.get("instrument_key", "")).strip()
                if not underlying_key:
                    raise UpstoxError(f"Could not resolve the Upstox underlying for {symbol_value}.")
                raw_chain = get_option_chain(underlying_key, expiry_value)
                chain_frame = normalize_chain(raw_chain)
            frame, changed = _update_paper_trades_for_snapshot(
                frame, symbol_value, expiry_value, chain_frame, timestamp
            )
            changed_any = changed_any or changed
            # If quotes were returned but one/both spread legs had no usable
            # bid/ask, preserve the last valid mark and report this pair as stale.
            pair_rows = frame[
                (frame["status"].astype(str) == "OPEN")
                & (frame["symbol"].astype(str) == symbol_value)
                & (frame["expiry"].astype(str) == expiry_value)
            ]
            if not pair_rows.empty and not pair_rows["last_updated"].astype(str).eq(timestamp).all():
                errors.append(f"{symbol_value} {expiry_value}: one or more spread legs had missing/invalid bid-ask quotes; last valid values were kept.")
        except Exception as exc:
            errors.append(f"{symbol_value} {expiry_value}: {exc}")
    return frame, changed_any, errors


# ============================================================
# FULL F&O TRADE ALERT SCANNER — USES THIS FILE'S EXISTING ENGINE
# ============================================================

FNO_MASTER_URLS = {
    "NSE": "https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz",
    "BSE": "https://assets.upstox.com/market-quote/instruments/exchange/BSE.json.gz",
}


@st.cache_data(ttl=3600, show_spinner=False)
def get_fno_underlyings():
    """Build the combined NSE + BSE equity F&O universe from Upstox BOD masters.

    This is backend-only. The scanner UI remains exactly the same as before.
    """
    today = date.today().isoformat()
    universe = {}
    errors = []

    for exchange, master_url in FNO_MASTER_URLS.items():
        try:
            response = requests.get(master_url, timeout=30)
            response.raise_for_status()
            raw = gzip.decompress(response.content)
            payload = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            errors.append(f"{exchange}: {exc}")
            continue

        records = payload.get("data", payload.get("instruments", [])) if isinstance(payload, dict) else payload

        for item in records:
            if not isinstance(item, dict):
                continue
            if item.get("segment") != f"{exchange}_FO":
                continue
            if item.get("instrument_type") not in {"CE", "PE", "FUT"}:
                continue
            if item.get("underlying_type") != "EQUITY":
                continue

            expiry_raw = str(item.get("expiry", "")).strip()
            underlying_key = item.get("underlying_key")
            symbol = str(item.get("underlying_symbol") or "").strip().upper()
            if not expiry_raw or not underlying_key or not symbol:
                continue

            if expiry_raw.isdigit():
                try:
                    expiry_date = datetime.fromtimestamp(
                        int(expiry_raw) / 1000,
                        tz=ZoneInfo("Asia/Kolkata")
                    ).date().isoformat()
                except Exception:
                    continue
            else:
                expiry_date = expiry_raw[:10]

            if expiry_date < today:
                continue

            # Keep NSE and BSE entries distinct internally. This lets the
            # scanner use the correct exchange-specific underlying key while
            # the final UI still shows only the normal stock/trade card.
            key = (exchange, underlying_key)
            current = universe.get(key)
            if current is None or expiry_date < current["expiry"]:
                universe[key] = {
                    "symbol": symbol,
                    "underlying_key": underlying_key,
                    "expiry": expiry_date,
                    "exchange": exchange,
                }

    if not universe and errors:
        raise UpstoxError(
            "Unable to load the Upstox NSE F&O instrument list: "
            + " | ".join(errors)
        )

    return sorted(universe.values(), key=lambda x: (x["symbol"], x["exchange"]))


@st.cache_data(ttl=45, show_spinner=False)
def get_scanner_chain(underlying_key, expiry):
    return get_option_chain(underlying_key, expiry)


def _scanner_spot_from_rows(rows):
    for row in rows:
        value = safe_float(row.get("underlying_spot_price"))
        if np.isfinite(value) and value > 0:
            return value
    return np.nan


def _scanner_spread_pct(market):
    bid = safe_float(market.get("bid_price"))
    ask = safe_float(market.get("ask_price"))
    if np.isfinite(bid) and np.isfinite(ask) and bid > 0 and ask > 0:
        return max(ask - bid, 0) / max((ask + bid) / 2, 0.01) * 100
    return 999.0


def _scanner_stage1_candidates(rows, spot, max_candidates=8):
    """
    Cheap option-chain-only filter. It deliberately does not create a trade
    signal. Its purpose is to reduce the number of stocks needing 5m/30m/daily
    technical requests in Stage 2.
    """
    candidates = []

    if not np.isfinite(spot) or spot <= 0:
        return candidates

    for raw in rows:
        strike = safe_float(raw.get("strike_price"))
        if not np.isfinite(strike):
            continue

        # Keep the scan practical and liquid around the underlying.
        if abs(strike - spot) / spot > 0.05:
            continue

        for side, action in (
            ("CE", "CALL BUY"),
            ("CE", "CALL SELL"),
            ("PE", "PUT BUY"),
            ("PE", "PUT SELL"),
        ):
            option = raw.get("call_options" if side == "CE" else "put_options") or {}
            market = option.get("market_data") or {}
            greeks = option.get("option_greeks") or {}

            ltp = safe_float(market.get("ltp"))
            oi = safe_float(market.get("oi"), 0)
            volume = safe_float(market.get("volume"), 0)
            pop = safe_float(greeks.get("pop"))
            delta = abs(safe_float(greeks.get("delta")))
            spread = _scanner_spread_pct(market)

            if not np.isfinite(ltp) or ltp <= 0 or oi <= 0:
                continue
            if not np.isfinite(pop) or pop < 55:
                continue

            # Stage 1 only rejects obviously unusable contracts.
            if volume < 300 or spread > 5:
                continue
            if not np.isfinite(delta) or delta < 0.10 or delta > 0.85:
                continue

            candidates.append({
                "raw": raw,
                "side": side,
                "action": action,
                "strike": strike,
                "pop": pop,
                "volume": volume,
                "oi": oi,
                "spread": spread,
                "distance": abs(strike - spot) / spot * 100,
            })

    # Diversify the shortlist across action/strike rather than allowing one
    # highly liquid underlying to dominate Stage 2.
    candidates.sort(
        key=lambda x: (
            -x["pop"],
            -x["volume"],
            x["spread"],
            x["distance"],
        )
    )

    selected = []
    seen = set()
    for item in candidates:
        key = (item["action"], round(item["strike"], 4))
        if key in seen:
            continue
        seen.add(key)
        selected.append(item)
        if len(selected) >= max_candidates:
            break

    return selected


def _scanner_actionable(plan, action):
    """Apply the same final action gates used by the main dashboard."""
    if not plan:
        return False

    score = safe_float(plan.get("score"), 0)
    pop = safe_float(plan.get("pop"))
    alignment = int(plan.get("alignment", 0) or 0)
    hard_fail = plan.get("fail_reasons") or []

    if score < 65 or not np.isfinite(pop) or pop < 55 or alignment < 2:
        return False
    if hard_fail or plan.get("readiness") != "READY":
        return False

    if action in {"CALL BUY", "PUT BUY"}:
        return bool(plan.get("candle_confirmed") and plan.get("volume_confirmed"))

    return safe_float(plan.get("rr1"), 0) >= 0.75


def _scanner_plan_for_candidate(candidate, symbol, expiry, risk_profile):
    """Run this file's existing scoring/build-plan logic on one shortlisted option."""
    rows = [candidate["raw"]]
    chain = normalize_chain(rows)
    if chain.empty:
        return None

    spot = _scanner_spot_from_rows(rows)
    if not np.isfinite(spot) or spot <= 0:
        return None

    support, resistance, pcr, oi_wall_info = oi_levels(chain, spot)

    # Technical data is the expensive part, so it is only requested for Stage-2
    # candidates. Cache decorators on these functions prevent repeated requests
    # for the same underlying during one scan.
    underlying_key = candidate["underlying_key"]
    daily = get_daily_candles(underlying_key)
    tf30 = get_30m_candles(underlying_key)
    tf5 = get_intraday_candles(underlying_key, 5)

    daily_tech = technicals(daily, spot)
    tf30_tech = technicals(tf30, spot)
    tf5_tech = technicals(tf5, spot)
    regime = market_regime(tf5_tech, tf30_tech, daily_tech, spot)

    # oi_levels needs the complete option chain for meaningful OI walls.
    # The full chain is already cached from Stage 1, so this is normally one
    # additional cached read rather than another network request.
    full_rows = get_scanner_chain(underlying_key, expiry)
    full_chain = normalize_chain(full_rows)
    if full_chain.empty:
        return None
    support, resistance, pcr, oi_wall_info = oi_levels(full_chain, spot)

    row = nearest_row(full_chain, candidate["strike"])
    if row is None:
        return None

    side = candidate["side"]
    action = candidate["action"]

    if action in {"CALL BUY", "PUT BUY"}:
        plan = build_plan(
            row, side, spot, support, resistance, pcr,
            tf5_tech, tf30_tech, daily_tech, risk_profile,
            full_chain, oi_wall_info, regime
        )
    else:
        plan = build_sell_plan(
            row, side, spot, support, resistance, pcr,
            tf5_tech, tf30_tech, daily_tech, risk_profile,
            full_chain, oi_wall_info, regime
        )

    if not plan or plan.get("action", action) != action and action in {"CALL SELL", "PUT SELL"}:
        return None

    if not _scanner_actionable(plan, action):
        return None

    return {
        "Stock": symbol,
        "Trade": action,
        "Exchange": candidate.get("exchange", "NSE"),
        "Strike": float(plan["strike"]),
        "Expiry": expiry,
        "PoP": safe_float(plan.get("pop")),
        "Quality": safe_float(plan.get("score"), 0),
        "Entry": safe_float(plan.get("entry")),
        "SL": safe_float(plan.get("sl")),
        "Target1": safe_float(plan.get("target1")),
        "Target2": safe_float(plan.get("target2")),
        "Target3": safe_float(plan.get("target3")),
        "Target4": safe_float(plan.get("target4")),
        "Exit": plan.get("exit", ""),
        "Delta": safe_float(plan.get("delta")),
        "IV": safe_float(plan.get("iv")),
        "Volume": safe_float(plan.get("volume"), 0),
        "OI": safe_float(plan.get("oi"), 0),
        "Alignment": int(plan.get("alignment", 0) or 0),
        "Regime": regime,
        "reason": (
            f"{regime} · {plan.get('readiness','')} · "
            f"{int(plan.get('alignment',0) or 0)}/3 timeframe alignment"
        ),
    }


def scan_fno_trade_alerts(risk_profile, top_alerts=5):
    """
    Full combined NSE + BSE equity F&O scan using the same strategy engine as the main page.

    Stage 1: option-chain filter only.
    Stage 2: existing technical + OI + quality + readiness gates.

    Only final actionable 4-way strategies are returned.
    """
    universe = get_fno_underlyings()
    stage1 = []
    scanned = 0
    failed = 0

    for idx, item in enumerate(universe, start=1):
        try:
            rows = get_scanner_chain(item["underlying_key"], item["expiry"])
            spot = _scanner_spot_from_rows(rows)
            candidates = _scanner_stage1_candidates(
                rows, spot, max_candidates=8
            )

            for candidate in candidates:
                candidate["symbol"] = item["symbol"]
                candidate["underlying_key"] = item["underlying_key"]
                candidate["expiry"] = item["expiry"]
                candidate["exchange"] = item.get("exchange", "NSE")
                stage1.append(candidate)

            scanned += 1
        except UpstoxRateLimitError:
            raise
        except Exception:
            failed += 1


    # Do not run expensive technical analysis on hundreds of candidates.
    # Keep the strongest chain candidates, with a per-stock cap.
    stage1.sort(
        key=lambda x: (
            -x["pop"],
            -x["volume"],
            x["spread"],
            x["distance"],
        )
    )

    shortlist = []
    per_stock = {}
    max_stage2 = max(24, top_alerts * 5)

    for item in stage1:
        count = per_stock.get(item["symbol"], 0)
        if count >= 2:
            continue
        shortlist.append(item)
        per_stock[item["symbol"]] = count + 1
        if len(shortlist) >= max_stage2:
            break

    alerts = []
    for idx, candidate in enumerate(shortlist, start=1):
        try:
            plan = _scanner_plan_for_candidate(
                candidate,
                candidate["symbol"],
                candidate["expiry"],
                risk_profile,
            )
            if plan:
                alerts.append(plan)
        except UpstoxRateLimitError:
            raise
        except Exception:
            pass


    # One alert per stock/action combination; prefer quality first.
    unique = {}
    for alert in alerts:
        key = (alert["Stock"], alert["Trade"])
        old = unique.get(key)
        if old is None or (
            alert["Quality"],
            alert["PoP"],
            alert["Alignment"],
            alert["Volume"],
        ) > (
            old["Quality"],
            old["PoP"],
            old["Alignment"],
            old["Volume"],
        ):
            unique[key] = alert

    alerts = list(unique.values())
    alerts.sort(
        key=lambda x: (
            -x["Quality"],
            -x["PoP"],
            -x["Alignment"],
            -x["Volume"],
        )
    )

    return alerts[:top_alerts], len(universe), scanned, failed, len(shortlist)


# ============================================================
# BACKGROUND SCANNER MANAGER
# The F&O scan NEVER runs in the Streamlit request/rerun path.
# It runs in a persistent background worker and the UI only reads
# the last completed result. This keeps the main dashboard responsive.
# ============================================================

SCANNER_REFRESH_SECONDS = 300  # backend refresh: every 5 minutes


class _FNOScannerManager:
    def __init__(self):
        self.lock = threading.RLock()
        self.running = False
        self.results = []
        self.info = None
        self.scan_time = None
        self.error = None
        self.profile = None
        self.next_allowed = 0.0
        self.started_at = 0.0
        self.finished_at = 0.0

    def start_if_needed(self, risk_profile, force=False):
        now = time.time()
        with self.lock:
            if self.running:
                return
            if self.profile != risk_profile:
                # A profile change should trigger a fresh scan, but only after
                # the current worker has finished. Do not start duplicate workers.
                self.profile = risk_profile
                self.next_allowed = 0.0
            if not force and now < self.next_allowed and self.results:
                return
            self.running = True
            self.error = None
            self.started_at = now

        worker = threading.Thread(
            target=self._worker,
            args=(risk_profile,),
            daemon=True,
            name="fno-background-scanner",
        )
        worker.start()

    def _worker(self, risk_profile):
        try:
            results, total, scanned, failed, stage2_count = scan_fno_trade_alerts(
                risk_profile, top_alerts=5
            )
            # Legacy scanner currently scores single legs, not paired vertical spreads.
            # Do not publish those as executable trades until its results are spread-priced.
            results = []
            now = time.time()
            with self.lock:
                self.results = results
                self.info = (total, scanned, failed, stage2_count)
                self.scan_time = datetime.now(
                    ZoneInfo("Asia/Kolkata")
                ).strftime("%H:%M:%S")
                self.error = None
                self.running = False
                self.finished_at = now
                self.next_allowed = now + SCANNER_REFRESH_SECONDS
        except UpstoxRateLimitError as exc:
            with self.lock:
                self.error = (
                    f"Upstox rate limit reached. Background scanner will retry after "
                    f"about {exc.retry_after} seconds."
                )
                self.running = False
                self.finished_at = time.time()
                self.next_allowed = time.time() + max(60, int(exc.retry_after or 60))
        except Exception as exc:
            with self.lock:
                self.error = f"Background F&O scanner unavailable: {exc}"
                self.running = False
                self.finished_at = time.time()
                self.next_allowed = time.time() + 120

    def snapshot(self):
        with self.lock:
            return (
                list(self.results),
                self.info,
                self.scan_time,
                self.error,
                self.running,
                self.started_at,
                self.finished_at,
            )


@st.cache_resource(show_spinner=False)
def get_fno_scanner_manager():
    return _FNOScannerManager()


# ============================================================
# SCANNER STYLING — ALERTS ONLY
# ============================================================
st.markdown("""
<style>
.scanner-wrap{margin:4px 0 14px;}
.scanner-title{font-size:18px;font-weight:900;color:#182230;margin-bottom:3px;}
.scanner-sub{font-size:12px;color:#667085;line-height:1.45;margin-bottom:10px;}
.scanner-alert{border:1px solid #dfe5eb;border-radius:12px;padding:10px 11px;margin:8px 0;background:#fff;box-shadow:0 2px 7px rgba(16,42,67,.04);}
.scanner-alert-call{border-left:5px solid #16a34a;background:linear-gradient(180deg,#f0fdf4,#fff);}
.scanner-alert-put{border-left:5px solid #dc2626;background:linear-gradient(180deg,#fff1f2,#fff);}
.scanner-alert-sell{border-left:5px solid #7c3aed;}
.scanner-rank{font-size:11px;font-weight:900;color:#98a2b3;letter-spacing:.7px;}
.scanner-main{display:flex;justify-content:space-between;gap:8px;align-items:center;margin-top:3px;}
.scanner-main b{font-size:15px;color:#182230;}
.scanner-action{font-size:11px;font-weight:900;padding:4px 7px;border-radius:9px;}
.scanner-call-action{background:#dcfce7;color:#087f3e;}
.scanner-put-action{background:#ffe4e6;color:#c81e3a;}
.scanner-sell-action{background:#ede9fe;color:#6d28d9;}
.scanner-stats{display:grid;grid-template-columns:1fr 1fr 1fr;gap:5px;margin-top:8px;}
.scanner-stat{background:#f8fafc;border-radius:7px;padding:6px;text-align:center;}
.scanner-stat span{display:block;font-size:9px;color:#98a2b3;font-weight:900;}
.scanner-stat b{display:block;font-size:12px;color:#182230;margin-top:2px;}
.scanner-note{font-size:10px;color:#667085;line-height:1.35;margin-top:7px;}
.scanner-off{background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:10px;color:#667085;font-size:12px;}
.scanner-status{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:9px 10px;border-radius:10px;margin:5px 0 10px;font-size:11px;font-weight:800;}
.scanner-status-active{background:#ecfdf3;border:1px solid #b7ebca;color:#087f3e;}
.scanner-status-running{background:#eff8ff;border:1px solid #b9ddf7;color:#175cd3;}
.scanner-status-closed{background:#f8fafc;border:1px solid #e2e8f0;color:#667085;}
.scanner-status-error{background:#fff7ed;border:1px solid #fed7aa;color:#c2410c;}
.scanner-status-main{display:flex;align-items:center;gap:6px;}
.scanner-dot{font-size:13px;line-height:1;}
.scanner-updated{font-weight:700;opacity:.8;}
</style>
""", unsafe_allow_html=True)


# ============================================================
# SIDEBAR
# ============================================================

def _render_fno_scanner_panel():
    """Render the manual Top-5 trade scanner in the left sidebar.

    The scan is launched only when the user presses Scan Trades. The actual
    full-market scan runs in the existing background worker, so the Streamlit
    request thread is not blocked and the right-side analyzer remains untouched.
    """
    with st.sidebar:
        risk_for_scanner = st.session_state.get("risk_profile", "Balanced")
        scanner_manager = get_fno_scanner_manager()

        st.markdown("### 🔥 TOP 5 POSSIBLE TRADES")
        st.caption(
            "Scans the NSE equity F&O universe using the same trade engine, "
            "quality gates and risk profile as the main analyzer."
        )

        scan_trades = st.button(
            "🔎 Scan Trades",
            key="scan_trades_button",
            use_container_width=True,
            type="primary",
        )

        if scan_trades:
            scanner_manager.start_if_needed(risk_for_scanner, force=True)
            st.session_state["scanner_manual_scan_requested"] = True
            st.rerun()

        snapshot = scanner_manager.snapshot()
        if isinstance(snapshot, (tuple, list)) and len(snapshot) >= 7:
            (
                alert_results,
                alert_info,
                alert_time,
                alert_error,
                alert_running,
                started_at,
                finished_at,
            ) = snapshot[:7]
        elif isinstance(snapshot, (tuple, list)) and len(snapshot) == 5:
            (
                alert_results,
                alert_info,
                alert_time,
                alert_error,
                alert_running,
            ) = snapshot
            started_at = 0.0
            finished_at = 0.0
        else:
            raise ValueError(
                f"Unexpected scanner manager snapshot format: {type(snapshot).__name__}"
            )

        alert_results = alert_results[:5]

        if alert_running and st_autorefresh is not None:
            st_autorefresh(interval=1500, key="fno_manual_scan_poll")

        if alert_running:
            elapsed = int(max(0, time.time() - started_at)) if started_at else 0
            st.markdown(
                f'''<div class="scanner-status scanner-status-running">
                    <div class="scanner-status-main">
                        <span class="scanner-dot">●</span>
                        <span>SCANNING F&O MARKET</span>
                    </div>
                    <span class="scanner-updated">{elapsed}s</span>
                </div>''',
                unsafe_allow_html=True,
            )
            st.caption(
                "Backend scan is running. The Top 5 results will appear here when complete."
            )

        elif alert_error:
            st.markdown(
                f'''<div class="scanner-status scanner-status-error">
                    <div class="scanner-status-main">
                        <span class="scanner-dot">●</span>
                        <span>SCAN ERROR</span>
                    </div>
                </div>''',
                unsafe_allow_html=True,
            )
            st.caption(alert_error)

        elif alert_results:
            st.markdown(
                f'''<div class="scanner-status scanner-status-active">
                    <div class="scanner-status-main">
                        <span class="scanner-dot">●</span>
                        <span>TOP {len(alert_results)} TRADES FOUND</span>
                    </div>
                    <span class="scanner-updated">{alert_time or ''} IST</span>
                </div>''',
                unsafe_allow_html=True,
            )

            if alert_info:
                total, scanned, failed, stage2_count = alert_info
                st.caption(
                    f"Scanned {scanned}/{total} F&O stocks • "
                    f"{failed} unavailable • {stage2_count} shortlisted"
                )

            for rank, alert in enumerate(alert_results, start=1):
                action = alert["Trade"]
                is_call = "CALL" in action
                action_class = (
                    "scanner-call-action" if is_call else "scanner-put-action"
                )
                if "SELL" in action:
                    action_class = "scanner-sell-action"

                card_class = (
                    "scanner-alert-call" if is_call else "scanner-alert-put"
                )
                if "SELL" in action:
                    card_class += " scanner-alert-sell"

                st.markdown(
                    f"""
                    <div class="scanner-alert {card_class}">
                      <div class="scanner-rank">#{rank} · {alert['Stock']}</div>
                      <div class="scanner-main">
                        <b>{alert['Trade']} · {alert['Strike']:.0f}</b>
                        <span class="scanner-action {action_class}">{action}</span>
                      </div>
                      <div class="scanner-stats">
                        <div class="scanner-stat"><span>PoP</span><b>{alert['PoP']:.1f}%</b></div>
                        <div class="scanner-stat"><span>QUALITY</span><b>{alert['Quality']:.0f}/100</b></div>
                        <div class="scanner-stat"><span>ALIGN</span><b>{alert['Alignment']}/3</b></div>
                      </div>
                      <div class="scanner-note">
                        Entry {fmt_price(alert['Entry'])} · SL {fmt_price(alert['SL'])} ·
                        T1 {fmt_price(alert['Target1'])}
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                if st.button(
                    f"Analyze {alert['Stock']}",
                    key=f"scanner_analyze_{rank}_{alert['Stock']}_{alert['Trade']}",
                    use_container_width=True,
                ):
                    st.session_state["symbol"] = alias_symbol(alert["Stock"])
                    st.rerun()

        else:
            st.markdown(
                '''<div class="scanner-status scanner-status-closed">
                    <div class="scanner-status-main">
                        <span class="scanner-dot">●</span>
                        <span>READY TO SCAN</span>
                    </div>
                    <span class="scanner-updated">Backend</span>
                </div>''',
                unsafe_allow_html=True,
            )
            st.caption(
                "Press Scan Trades to search the full F&O universe. No automatic scan is performed."
            )

# Create this first so the completed CE/PE shortlist appears at the TOP of
# the left sidebar, even though its live values are calculated later in the run.
strike_selector_placeholder = st.sidebar.container()

# Manual F&O scanner lives entirely in the left sidebar.
# The main analyzer below remains unchanged and continues to use live Upstox data.
_render_fno_scanner_panel()

analyze = False
refresh = False

with st.sidebar:
    st.divider()
    st.markdown("## 🔎 Analyze Instrument")

    if "analyzer_search_value" not in st.session_state:
        st.session_state["analyzer_search_value"] = ""

    symbol_input = st.text_input(
        "Stock / Index",
        placeholder="NIFTY / BANKNIFTY / HDFCBANK",
        key="analyzer_search_value",
    )

    risk_profile = st.selectbox(
        "Risk Profile",
        ["Conservative", "Balanced", "Aggressive"],
        index=1,
        key="risk_profile",
    )

    beginner_mode = st.checkbox(
        "🛡️ Beginner Safety + Explainability",
        value=True,
        key="beginner_mode",
        help="Adds stricter entry filters, blocks option-selling strategies from being selected, and shows a plain-English trade checklist. It does not guarantee profit or remove market risk.",
    )

    if beginner_mode:
        st.caption("🛡️ Beginner Safety ON · BUY setups only · stronger confirmation required")

    def _analyze_live_market_callback():
        entered = str(st.session_state.get("analyzer_search_value", "")).strip()
        if entered:
            st.session_state["symbol"] = alias_symbol(entered)
        st.session_state["analyzer_search_value"] = ""

    analyze = st.button(
        "Analyze Live Market",
        type="primary",
        use_container_width=True,
        on_click=_analyze_live_market_callback,
    )

    refresh = st.button(
        "↻ Refresh Live Data",
        use_container_width=True,
    )

    # Full-app timed refresh is intentionally disabled. Only the paper-trade table
    # uses a 60-second fragment refresh.

    st.divider()
    st.caption("LIVE DATA • Powered by Upstox")
    st.caption("No simulated prices are used.")

# The top-of-sidebar strike-selector placeholder is populated after live analysis.

if analyze:
    st.session_state["scroll_to_top"] = True
    st.rerun()

if refresh:
    st.cache_data.clear()
    st.rerun()

scroll_to_top_after_render = st.session_state.pop("scroll_to_top", False)

# ============================================================
# LIVE ANALYSIS
# ============================================================

symbol = alias_symbol(st.session_state.get("symbol", symbol_input or "KOTAKBANK"))

try:
    with st.spinner(f"Analyzing live {symbol} data..."):
        underlying = search_underlying(symbol)
        underlying_key = underlying["instrument_key"]
        contracts = get_contracts(underlying_key)
        expiries = available_expiries(contracts)
        if not expiries:
            raise UpstoxError("No upcoming F&O expiry was returned by Upstox.")
        selected_expiry = expiries[0]
        # Upstox provides lot_size at the option-contract level. Use the
        # selected nearest expiry so the displayed lot size always matches
        # the contracts being analyzed.
        expiry_contracts = [
            c for c in contracts
            if str(c.get("expiry", "")) == selected_expiry
            and str(c.get("instrument_type", "")).upper() in {"CE", "PE"}
        ]
        lot_sizes = [
            safe_float(c.get("lot_size"))
            for c in expiry_contracts
            if np.isfinite(safe_float(c.get("lot_size"))) and safe_float(c.get("lot_size")) > 0
        ]
        lot_size = int(round(lot_sizes[0])) if lot_sizes else np.nan
        raw_chain = get_option_chain(underlying_key, selected_expiry)
        chain = normalize_chain(raw_chain)
        quote_data = get_quote(underlying_key)
        spot = safe_float(quote_data.get("last_price"))
        previous_close = safe_float(quote_data.get("prev_close_price"), spot)
        net_change = safe_float(quote_data.get("net_change"), spot - previous_close)
        change_pct = net_change / previous_close * 100 if previous_close else 0
        candles = get_daily_candles(underlying_key)
        candles_30m = get_30m_candles(underlying_key)
        candles_5m = get_intraday_candles(underlying_key, 5)
        daily_tech = technicals(candles, spot)
        tf30 = technicals(candles_30m, spot)
        tf5 = technicals(candles_5m, spot)
except UpstoxRateLimitError as exc:
    st.error(f"⏳ Upstox rate limit reached. Please wait about {exc.retry_after} seconds before refreshing.")
    st.stop()
except UpstoxError as exc:
    st.error(str(exc))
    st.stop()
except Exception as exc:
    st.error(f"Unexpected error while loading live data: {exc}")
    st.stop()

support, resistance, pcr, oi_wall_info = oi_levels(chain, spot)
regime = market_regime(tf5, tf30, daily_tech, spot)
atm_index = (chain["Strike"] - spot).abs().idxmin()

# For each strategy we select a strike that is close enough to the underlying
# to remain liquid, then score the strategy itself rather than a generic BUY score.
band = chain.iloc[max(0, atm_index - 8):min(len(chain), atm_index + 9)].copy()


def buy_candidate(side):
    candidates = []
    for _, row in band.iterrows():
        scored = score_option(row, side, spot, pcr, tf5, tf30, daily_tech, chain,
                              support=support, resistance=resistance, oi_wall_info=oi_wall_info, regime=regime)
        prefix = "CE" if side == "CE" else "PE"
        pop = safe_float(row[f"{prefix} PoP"])
        volume = safe_float(row[f"{prefix} Volume"], 0)
        spread = scored.get("spread_pct", 999)
        delta = abs(safe_float(row[f"{prefix} Delta"]))
        if np.isfinite(pop) and np.isfinite(row[f"{prefix} LTP"]) and row[f"{prefix} LTP"] > 0:
            candidates.append((scored["score"], pop, volume, -spread, -abs(delta - .55), row))
    if not candidates:
        return None
    row = max(candidates, key=lambda x: x[:-1])[-1]
    return build_plan(row, side, spot, support, resistance, pcr, tf5, tf30, daily_tech,
                      risk_profile, chain, oi_wall_info, regime)


def sell_candidate(side):
    candidates = []
    for _, row in chain.iterrows():
        prefix = "CE" if side == "CE" else "PE"
        strike = safe_float(row["Strike"])
        if not np.isfinite(strike):
            continue
        # Prefer slightly OTM options for selling rather than ATM options.
        if side == "CE" and strike < spot * 1.005:
            continue
        if side == "PE" and strike > spot * 0.995:
            continue
        plan = build_sell_plan(row, side, spot, support, resistance, pcr, tf5, tf30,
                               daily_tech, risk_profile, chain, oi_wall_info, regime)
        if plan is None:
            continue
        candidates.append((plan["score"], plan["pop"], plan["volume"], -plan["spread_pct"], -abs(abs(plan["delta"]) - .30), plan))
    if not candidates:
        return None
    return max(candidates, key=lambda x: x[:-1])[-1]


call_buy = buy_candidate("CE")
put_buy = buy_candidate("PE")
call_sell = sell_candidate("CE")
put_sell = sell_candidate("PE")

# Preserve the best single-leg CE/PE candidates before the existing engine
# converts its main candidates into defined-risk vertical spreads.
raw_call_option_candidate = dict(call_buy) if call_buy else None
raw_put_option_candidate = dict(put_buy) if put_buy else None


def _normal_cdf(value):
    """Standard normal cumulative distribution, using only the standard library."""
    return 0.5 * (1.0 + math.erf(float(value) / math.sqrt(2.0)))


def _spread_expiry_pop(side, is_credit, spot, breakeven, iv_value, expiry_value):
    """Model expiry probability of profit for the COMPLETE vertical spread.

    This lognormal estimate uses the spread breakeven, expiry and IV; it is not
    a measured win rate or a guarantee. Missing/invalid IV or expiry fails closed.
    """
    try:
        sigma = safe_float(iv_value)
        if not np.isfinite(sigma) or sigma <= 0:
            return np.nan
        # Upstox IV is usually expressed as percent (e.g. 18.5); accept decimals too.
        if sigma > 3.0:
            sigma /= 100.0
        if not 0.01 <= sigma <= 3.0:
            return np.nan
        expiry_date = datetime.strptime(str(expiry_value)[:10], "%Y-%m-%d").date()
        tz = ZoneInfo("Asia/Kolkata")
        now = datetime.now(tz)
        expiry_dt = datetime.combine(expiry_date, datetime.strptime("15:30", "%H:%M").time()).replace(tzinfo=tz)
        # An expired contract has no forward expiry probability; fail closed.
        if expiry_dt <= now:
            return np.nan
        years = (expiry_dt - now).total_seconds() / (365.0 * 24.0 * 60.0 * 60.0)
        spot = float(spot)
        breakeven = float(breakeven)
        if spot <= 0 or breakeven <= 0:
            return np.nan
        vol_time = sigma * math.sqrt(years)
        if vol_time <= 0:
            return np.nan
        # Risk-neutral lognormal probability that expiry spot is above breakeven.
        d2 = (math.log(spot / breakeven) + (0.065 - 0.5 * sigma * sigma) * years) / vol_time
        p_above = _normal_cdf(d2)
        if side == "CE":
            p_profit = (1.0 - p_above) if is_credit else p_above
        else:  # PE
            p_profit = p_above if is_credit else (1.0 - p_above)
        return float(np.clip(p_profit * 100.0, 0.0, 100.0))
    except Exception:
        return np.nan


def build_defined_risk_spread(plan, action, option_chain, spot_price, expiry_value=None):
    """Build a defined-risk vertical only from valid live bid/ask prices.

    LTP is not an executable substitute for a missing bid/ask. The probability
    displayed for a spread is calculated from its own breakeven, not copied from
    the candidate single option.
    """
    if not plan or option_chain is None or option_chain.empty:
        return None
    side = plan.get("side")
    if side not in {"CE", "PE"}:
        return None
    is_credit = action in {"CALL SELL", "PUT SELL"}
    prefix = side
    short_strike = safe_float(plan.get("strike"))
    if not np.isfinite(short_strike) or not np.isfinite(spot_price) or spot_price <= 0:
        return None

    # Aim for a practical spread width around 1% of spot, but use actual listed
    # strikes from the live chain. No synthetic strikes or simulated quotes.
    strikes = sorted(float(x) for x in option_chain["Strike"].dropna().unique())
    if len(strikes) < 2:
        return None
    target_width = max(spot_price * 0.01, min(np.diff(strikes)) if len(strikes) > 1 else 0)
    if side == "CE":
        possible = [x for x in strikes if x > short_strike]
    else:
        possible = [x for x in strikes if x < short_strike]
    if not possible:
        return None
    protective_strike = min(possible, key=lambda x: abs(abs(x-short_strike)-target_width))
    width = abs(protective_strike - short_strike)
    if width <= 0:
        return None

    short_row = nearest_row(option_chain, short_strike)
    long_row = nearest_row(option_chain, protective_strike)
    if short_row is None or long_row is None:
        return None

    # For debit spreads, buy the candidate and sell the farther OTM option.
    # For credit spreads, sell the candidate and buy the farther OTM protection.
    long_leg_row = short_row if not is_credit else long_row
    short_leg_row = long_row if not is_credit else short_row
    # Conservative executable-side pricing: buy at ask, sell at bid.
    # Never substitute LTP, which can be stale or unavailable at that price.
    long_bid = safe_float(long_leg_row.get(f"{prefix} Bid"))
    long_entry = safe_float(long_leg_row.get(f"{prefix} Ask"))
    short_entry = safe_float(short_leg_row.get(f"{prefix} Bid"))
    short_ask = safe_float(short_leg_row.get(f"{prefix} Ask"))
    for bid_px, ask_px in ((long_bid, long_entry), (short_entry, short_ask)):
        if (not np.isfinite(bid_px) or not np.isfinite(ask_px)
                or bid_px <= 0 or ask_px <= 0 or ask_px < bid_px):
            return None

    # Skip wide markets: a theoretically profitable spread may be unexecutable.
    def _leg_spread_pct(bid_px, ask_px):
        mid_px = (bid_px + ask_px) / 2.0
        return (ask_px - bid_px) / max(mid_px, 0.01) * 100.0

    if _leg_spread_pct(long_bid, long_entry) > 4.0:
        return None
    if _leg_spread_pct(short_entry, short_ask) > 4.0:
        return None

    net = (short_entry - long_entry) if is_credit else (long_entry - short_entry)
    if not np.isfinite(net) or net <= 0 or net >= width:
        return None
    max_profit = net if is_credit else width - net
    max_loss = width - net if is_credit else net
    if max_profit <= 0 or max_loss <= 0:
        return None

    if is_credit:
        # Tighter risk control: close the spread if its buyback value reaches
        # 1.25x the entry credit. That caps the PLANNED premium loss at about
        # 25% of the credit received (before costs/slippage), versus the much
        # larger theoretical maximum loss. This is an advisory level only;
        # paper trades are never auto-closed and real fills can slip past it.
        sl = min(max(round(net * 1.25, 2), round(net + 0.01, 2)), round(width, 2))
        targets = [round(net * f, 2) for f in (0.70, 0.50, 0.30, 0.10)]
        targets = [max(0.01, x) for x in targets]
        risk_per_unit = max(sl-net, 0.01)
        rr1 = (net-targets[0])/risk_per_unit
        strategy_name = "BEAR CALL CREDIT SPREAD" if side == "CE" else "BULL PUT CREDIT SPREAD"
    else:
        # Debit spreads: stop after a 30% loss of the debit paid (instead of
        # allowing the spread to lose 50% of its entry value).
        sl = round(max(net * 0.70, 0.01), 2)
        targets = [round(net + max_profit*f, 2) for f in (0.35, 0.55, 0.75, 0.95)]
        risk_per_unit = max(net-sl, 0.01)
        rr1 = (targets[0]-net)/risk_per_unit
        strategy_name = "BULL CALL DEBIT SPREAD" if side == "CE" else "BEAR PUT DEBIT SPREAD"

    qty_for_risk = safe_float(lot_size, 1)
    if not np.isfinite(qty_for_risk) or qty_for_risk <= 0:
        qty_for_risk = 1.0
    out = dict(plan)
    # Derive breakeven from the actual spread legs and net premium.
    if side == "CE":
        breakeven = float(short_leg_row["Strike"]) + net if is_credit else float(long_leg_row["Strike"]) + net
    else:
        breakeven = float(short_leg_row["Strike"]) - net if is_credit else float(long_leg_row["Strike"]) - net
    iv_long = safe_float(long_leg_row.get(f"{prefix} IV"))
    iv_short = safe_float(short_leg_row.get(f"{prefix} IV"))
    valid_ivs = [x for x in (iv_long, iv_short) if np.isfinite(x) and x > 0]
    spread_iv = float(np.mean(valid_ivs)) if len(valid_ivs) == 2 else np.nan
    spread_pop = _spread_expiry_pop(side, is_credit, spot_price, breakeven, spread_iv, expiry_value)
    out["pop"] = spread_pop
    out["spread_breakeven"] = float(breakeven)
    out["pop_method"] = "lognormal spread breakeven model" if np.isfinite(spread_pop) else "unavailable"
    if not np.isfinite(spread_pop):
        out["fail_reasons"] = list(plan.get("fail_reasons") or []) + ["spread PoP unavailable: valid IV/expiry required"]
    out.update({
        "action": strategy_name, "strategy_type": "CREDIT SPREAD" if is_credit else "DEBIT SPREAD",
        "entry": round(net, 2), "sl": sl,
        "sl_loss_per_unit": round(max(sl-net, 0.0) if is_credit else max(net-sl, 0.0), 2),
        "sl_loss_lot": round(max(sl-net, 0.0) * qty_for_risk if is_credit else max(net-sl, 0.0) * qty_for_risk, 2),
        "target1": targets[0], "target2": targets[1], "target3": targets[2], "target4": targets[3],
        "rr1": float(rr1), "rr2": float((net-targets[1])/risk_per_unit if is_credit else (targets[1]-net)/risk_per_unit),
        "rr3": float((net-targets[2])/risk_per_unit if is_credit else (targets[2]-net)/risk_per_unit),
        "rr4": float((net-targets[3])/risk_per_unit if is_credit else (targets[3]-net)/risk_per_unit),
        "long_strike": float(long_leg_row["Strike"]), "short_strike": float(short_leg_row["Strike"]),
        "long_entry": round(long_entry, 2), "short_entry": round(short_entry, 2),
        "spread_width": float(width), "max_profit_per_unit": round(max_profit, 2),
        "max_loss_per_unit": round(max_loss, 2), "max_profit_lot": round(max_profit*qty_for_risk, 2),
        "max_loss_lot": round(max_loss*qty_for_risk, 2), "is_credit_spread": bool(is_credit),
        "fail_reasons": list(out.get("fail_reasons", plan.get("fail_reasons") or [])),
        "exit": (f"Defined-risk {strategy_name}: close both legs together. At the displayed stop, estimated loss is about ₹{max(sl-net,0.0)*safe_float(lot_size,1):,.0f} per lot before costs/slippage; theoretical maximum loss remains about ₹{max_loss*safe_float(lot_size,1):,.0f} per lot. Exit if spread value reaches {fmt_price(sl)} or the underlying invalidates the setup."
                 if is_credit else f"Defined-risk {strategy_name}: close both legs together. At the displayed stop, estimated loss is about ₹{max(net-sl,0.0)*safe_float(lot_size,1):,.0f} per lot before costs/slippage; theoretical maximum loss remains about ₹{net*safe_float(lot_size,1):,.0f} per lot. Exit if spread value falls to {fmt_price(sl)} or the underlying invalidates the setup."),
        "trigger": str(plan.get("trigger", "")) + " Use both legs as one spread; never enter the short leg alone.",
    })
    # Revalidate both legs and fail closed on missing/crossed quotes.
    for legrow in (long_leg_row, short_leg_row):
        bid_px = safe_float(legrow.get(f"{prefix} Bid"))
        ask_px = safe_float(legrow.get(f"{prefix} Ask"))
        if (not np.isfinite(bid_px) or not np.isfinite(ask_px)
                or bid_px <= 0 or ask_px <= 0 or ask_px < bid_px):
            out["fail_reasons"].append("missing or invalid live bid/ask on a spread leg")
            break
    if out["fail_reasons"]:
        out["readiness"] = "NO TRADE"
    return out


# Convert every main-engine candidate before it can be selected or displayed.
# If a valid two-leg spread cannot be priced from live chain quotes, it is not a trade.
call_buy = build_defined_risk_spread(call_buy, "CALL BUY", chain, spot, selected_expiry)
call_sell = build_defined_risk_spread(call_sell, "CALL SELL", chain, spot, selected_expiry)
put_buy = build_defined_risk_spread(put_buy, "PUT BUY", chain, spot, selected_expiry)
put_sell = build_defined_risk_spread(put_sell, "PUT SELL", chain, spot, selected_expiry)

# ============================================================
# FINAL 5-WAY DECISION — deliberately limited to the original four candidates.
# Supplemental neutral strategies are evaluated separately below and cannot
# override this primary decision without a future explicit, validated change.
# ============================================================
MIN_SCORE = 65
MIN_POP = 55
MIN_ALIGNMENT = 2

strategy_plans = {
    "CALL BUY": call_buy,
    "CALL SELL": call_sell,
    "PUT BUY": put_buy,
    "PUT SELL": put_sell,
}

eligible = []
for action, plan in strategy_plans.items():
    if not plan:
        continue
    hard_fail = plan.get("fail_reasons") or []
    pop = safe_float(plan.get("pop"))
    score = safe_float(plan.get("score"), 0)
    alignment = int(plan.get("alignment", 0) or 0)
    if action in {"CALL BUY", "PUT BUY"}:
        # BUYs need actual trigger + confirmation, alignment and enough quality.
        ready = (
            score >= MIN_SCORE and pop >= MIN_POP and alignment >= MIN_ALIGNMENT and
            not hard_fail and plan.get("readiness") == "READY" and
            plan.get("candle_confirmed") and plan.get("volume_confirmed")
        )
    else:
        # SELLs need stronger structure and are never selected during a breakout regime.
        ready = (
            score >= MIN_SCORE and pop >= MIN_POP and alignment >= 2 and
            not hard_fail and plan.get("readiness") == "READY" and
            safe_float(plan.get("rr1"), 0) >= 0.75
        )
    if ready:
        # Small tie-breaker for score, then PoP, then option liquidity.
        eligible.append((score + pop * 0.20 + min(safe_float(plan.get("volume"), 0) / 100000, 3), action, plan))

if eligible:
    _, decision, best_plan = max(eligible, key=lambda x: x[0])
else:
    decision = "NO TRADE"
    # Show the best reference candidate internally for diagnostics, but do not
    # label it as a recommendation.
    available = [(safe_float(p.get("score"), 0), action, p) for action, p in strategy_plans.items() if p]
    best_plan = max(available, key=lambda x: x[0])[2] if available else None

# ============================================================
# SUPPLEMENTAL NEUTRAL STRATEGIES
# Iron Condor can join the main selection only in a confirmed RANGE regime.
# Iron Butterfly is retained for visibility/testing but is not recommended yet.
# ============================================================
def _build_neutral_four_leg_strategy(strategy_name, option_chain, spot_price, expiry_value, regime_value):
    """Build a live-quote-only Iron Condor or Iron Butterfly; never alters primary selection."""
    if option_chain is None or option_chain.empty or not np.isfinite(safe_float(spot_price)) or spot_price <= 0:
        return None
    try:
        strikes = sorted(float(x) for x in option_chain["Strike"].dropna().unique() if np.isfinite(safe_float(x)))
        if len(strikes) < 5:
            return None
        gaps = [b-a for a,b in zip(strikes, strikes[1:]) if b>a]
        if not gaps:
            return None
        min_gap = min(gaps)
        width_goal = max(float(spot_price) * (0.03 if strategy_name == "IRON BUTTERFLY" else 0.01), min_gap)
        # Place condor shorts relative to the option-implied expected move, not a
        # fixed 1% offset that would often create an unrealistically narrow range.
        _expiry_dt_for_strikes = datetime.combine(datetime.strptime(str(expiry_value)[:10], "%Y-%m-%d").date(), datetime.strptime("15:30", "%H:%M").time()).replace(tzinfo=ZoneInfo("Asia/Kolkata"))
        _now_dt_for_strikes = datetime.now(ZoneInfo("Asia/Kolkata"))
        _years_for_strikes = max((_expiry_dt_for_strikes-_now_dt_for_strikes).total_seconds()/(365.0*24*60*60), 0.0)
        _chain_ivs = [safe_float(v, np.nan) for col in ("CE IV", "PE IV") if col in option_chain.columns for v in option_chain[col].tolist()]
        _chain_ivs = [v for v in _chain_ivs if np.isfinite(v) and v > 0]
        _iv_for_strikes = float(np.mean(_chain_ivs)) if _chain_ivs else np.nan
        if np.isfinite(_iv_for_strikes) and _iv_for_strikes > 3.0:
            _iv_for_strikes /= 100.0
        legs = []
        if strategy_name == "IRON CONDOR":
            if _expiry_dt_for_strikes <= _now_dt_for_strikes or not np.isfinite(_iv_for_strikes):
                return None
            offset = max(float(spot_price) * 0.02, float(spot_price) * _iv_for_strikes * math.sqrt(max(_years_for_strikes, 0.0)) * 0.85, min_gap)
            put_candidates = [x for x in strikes if x < spot_price]
            call_candidates = [x for x in strikes if x > spot_price]
            if not put_candidates or not call_candidates:
                return None
            short_put = min(put_candidates, key=lambda x: abs((spot_price-x)-offset))
            short_call = min(call_candidates, key=lambda x: abs((x-spot_price)-offset))
            long_put_candidates = [x for x in strikes if x < short_put and (short_put-x) >= width_goal*0.75]
            long_call_candidates = [x for x in strikes if x > short_call and (x-short_call) >= width_goal*0.75]
            if not long_put_candidates or not long_call_candidates:
                return None
            long_put = min(long_put_candidates, key=lambda x: abs((short_put-x)-width_goal))
            long_call = min(long_call_candidates, key=lambda x: abs((x-short_call)-width_goal))
            legs = [
                {"action":"BUY", "side":"PE", "strike":long_put},
                {"action":"SELL", "side":"PE", "strike":short_put},
                {"action":"SELL", "side":"CE", "strike":short_call},
                {"action":"BUY", "side":"CE", "strike":long_call},
            ]
            short_low, short_high = short_put, short_call
        elif strategy_name == "IRON BUTTERFLY":
            center = min(strikes, key=lambda x: abs(x-float(spot_price)))
            put_wings = [x for x in strikes if x < center and (center-x) >= width_goal*0.75]
            call_wings = [x for x in strikes if x > center and (x-center) >= width_goal*0.75]
            if not put_wings or not call_wings:
                return None
            long_put = min(put_wings, key=lambda x: abs((center-x)-width_goal))
            long_call = min(call_wings, key=lambda x: abs((x-center)-width_goal))
            legs = [
                {"action":"BUY", "side":"PE", "strike":long_put},
                {"action":"SELL", "side":"PE", "strike":center},
                {"action":"SELL", "side":"CE", "strike":center},
                {"action":"BUY", "side":"CE", "strike":long_call},
            ]
            short_low, short_high = center, center
        else:
            return None

        net_credit = 0.0
        ivs = []
        leg_rows = []
        for leg in legs:
            row = nearest_row(option_chain, leg["strike"])
            if row is None:
                return None
            side = leg["side"]
            bid = safe_float(row.get(f"{side} Bid"), np.nan)
            ask = safe_float(row.get(f"{side} Ask"), np.nan)
            if not np.isfinite(bid) or not np.isfinite(ask) or bid <= 0 or ask <= 0 or ask < bid:
                return None
            mid = (bid+ask)/2.0
            if mid <= 0 or (ask-bid)/mid*100.0 > 4.0:
                return None
            leg["entry_price"] = round(bid if leg["action"] == "SELL" else ask, 2)
            net_credit += bid if leg["action"] == "SELL" else -ask
            iv = safe_float(row.get(f"{side} IV"), np.nan)
            if np.isfinite(iv) and iv > 0:
                ivs.append(iv)
            leg_rows.append(row)
        if not np.isfinite(net_credit) or net_credit <= 0:
            return None
        put_width = abs(float(legs[1]["strike"])-float(legs[0]["strike"]))
        call_width = abs(float(legs[3]["strike"])-float(legs[2]["strike"]))
        max_width = max(put_width, call_width)
        max_profit = net_credit
        max_loss = max_width-net_credit
        if max_loss <= 0:
            return None
        if len(ivs) != 4:
            iv_value = np.nan
        else:
            iv_value = float(np.mean(ivs))
            if iv_value > 3.0:
                iv_value /= 100.0
        expiry_dt = datetime.combine(datetime.strptime(str(expiry_value)[:10], "%Y-%m-%d").date(), datetime.strptime("15:30", "%H:%M").time()).replace(tzinfo=ZoneInfo("Asia/Kolkata"))
        now_dt = datetime.now(ZoneInfo("Asia/Kolkata"))
        if expiry_dt <= now_dt or not np.isfinite(iv_value) or iv_value <= 0:
            pop = np.nan
        else:
            years = (expiry_dt-now_dt).total_seconds()/(365.0*24*60*60)
            vol_time = iv_value*math.sqrt(years)
            drift = 0.065-0.5*iv_value*iv_value
            def _prob_below(level):
                if level <= 0 or vol_time <= 0:
                    return 0.0
                z=(math.log(float(level)/float(spot_price))-drift*years)/vol_time
                return _normal_cdf(z)
            if strategy_name == "IRON CONDOR":
                lower_be = float(short_low)-net_credit
                upper_be = float(short_high)+net_credit
            else:
                center=float(short_low)
                lower_be=center-net_credit
                upper_be=center+net_credit
            pop=float(np.clip((_prob_below(upper_be)-_prob_below(lower_be))*100.0,0.0,100.0))
        regime_norm = str(regime_value or "MIXED").upper()
        regime_score = {"RANGE":78, "MIXED":68, "HIGH VOLATILITY":48, "TRENDING UP":45, "TRENDING DOWN":45, "BREAKOUT":35, "BREAKDOWN":35}.get(regime_norm, 55)
        if strategy_name == "IRON BUTTERFLY" and regime_norm != "RANGE":
            regime_score = min(regime_score, 58)
        if not np.isfinite(pop):
            score = 0.0
            fails = ["model PoP unavailable: valid live IV and future expiry required"]
        else:
            score = float(np.clip(regime_score*0.65 + min(pop,100)*0.35, 0, 100))
            fails = []
        if strategy_name == "IRON CONDOR" and regime_norm != "RANGE":
            fails.append(f"Iron Condor requires a RANGE market; current regime is {regime_norm}")
        elif strategy_name == "IRON BUTTERFLY":
            fails.append("Testing only: Iron Butterfly is not enabled for recommendation until its live-paper results are validated")
        _strategy_min_pop = 55 if strategy_name == "IRON CONDOR" else 40
        if np.isfinite(pop) and pop < _strategy_min_pop:
            fails.append(f"model PoP {pop:.1f}% is below this strategy's {_strategy_min_pop:.0f}% minimum")
        if score < MIN_SCORE:
            fails.append(f"quality score {score:.0f}/100 is below {MIN_SCORE} minimum")
        # Tighter stop for both four-leg credit strategies: buy back all four
        # legs when the total close value reaches 1.25x the credit collected.
        # Planned premium loss is about 25% of the credit before costs/slippage.
        # This is advisory only; actual exits can slip/gap past the level.
        stop_loss = min(max(round(net_credit * 1.25, 2), round(net_credit + 0.01, 2)), round(max_width, 2))
        stop_loss_loss_per_unit = max(stop_loss-net_credit, 0.0)
        targets = [round(max(0.01, net_credit*f), 2) for f in (0.70,0.50,0.30,0.10)]
        qty = safe_float(lot_size,1)
        if not np.isfinite(qty) or qty<=0: qty=1.0
        first_ce_long = next((l for l in legs if l["side"]=="CE" and l["action"]=="BUY"), legs[-1])
        first_ce_short = next((l for l in legs if l["side"]=="CE" and l["action"]=="SELL"), legs[2])
        return {
            "action":strategy_name, "strategy_type":"FOUR-LEG CREDIT STRATEGY", "strategy_kind":strategy_name,
            "side":"CE", "strike":float(spot_price), "long_strike":float(first_ce_long["strike"]),
            "short_strike":float(first_ce_short["strike"]), "entry":round(net_credit,2), "sl":stop_loss,
            "target1":targets[0], "target2":targets[1], "target3":targets[2], "target4":targets[3],
            "pop":pop, "minimum_pop":_strategy_min_pop, "score":score, "alignment":2 if regime_norm=="RANGE" else 1,
            "readiness":"READY" if not fails else "NO TRADE", "fail_reasons":fails,
            "is_credit_spread":True, "legs":legs, "spread_width":max_width,
            "sl_loss_per_unit":round(stop_loss_loss_per_unit,2), "sl_loss_lot":round(stop_loss_loss_per_unit*qty,2),
            "max_profit_per_unit":round(max_profit,2), "max_loss_per_unit":round(max_loss,2),
            "max_profit_lot":round(max_profit*qty,2), "max_loss_lot":round(max_loss*qty,2),
            "rr1":(net_credit-targets[0])/max(stop_loss-net_credit,0.01),
            "trigger":"Neutral/range setup only. Enter all four legs as one defined-risk strategy; never enter a naked short leg.",
            "exit":f"Defined-risk {strategy_name}; close all four legs together. At the displayed stop, estimated loss is about ₹{stop_loss_loss_per_unit*qty:,.0f} per lot before costs/slippage; theoretical maximum loss remains about ₹{max_loss*qty:,.0f} per lot. The stop is advisory and does not auto-close the trade.",
            "volume":min([safe_float(r.get("CE Volume" if l["side"]=="CE" else "PE Volume"),0) for l,r in zip(legs,leg_rows)] or [0]),
            "delta":0.0, "iv":iv_value*100.0 if np.isfinite(iv_value) else np.nan,
            "long_entry":safe_float(first_ce_long.get("entry_price"),0), "short_entry":safe_float(first_ce_short.get("entry_price"),0),
        }
    except Exception:
        return None

supplemental_strategy_plans = {
    "IRON CONDOR": _build_neutral_four_leg_strategy("IRON CONDOR", chain, spot, selected_expiry, regime),
    "IRON BUTTERFLY": _build_neutral_four_leg_strategy("IRON BUTTERFLY", chain, spot, selected_expiry, regime),
}
all_strategy_plans = {**strategy_plans, **supplemental_strategy_plans}

# ============================================================
# LEFT SIDEBAR — MOST ELIGIBLE CALL AND PUT STRIKE
# ============================================================
def _render_single_option_shortlist(label, side, candidate):
    """Show the highest-scoring live CE/PE candidate and its actual gate status.

    A candidate can be displayed as WATCH ONLY when it is the best available
    contract but does not pass all execution checks. This prevents the UI from
    presenting a merely highest-ranked option as an actionable trade.
    """
    prefix = "CE" if side == "CE" else "PE"
    color = "#15803d" if side == "CE" else "#b91c1c"
    st.markdown(
        f"<div style='border-left:4px solid {color};padding:7px 9px;margin:8px 0 5px;background:#f8fafc;border-radius:7px;font-weight:800;'>"
        f"{label}</div>",
        unsafe_allow_html=True,
    )
    if not candidate:
        st.caption("No valid live candidate returned for this option type.")
        return

    strike = safe_float(candidate.get("strike"))
    row = nearest_row(chain, strike)
    if row is None or not np.isfinite(strike):
        st.caption("Candidate strike is unavailable in the current option chain.")
        return

    bid = safe_float(row.get(f"{prefix} Bid"))
    ask = safe_float(row.get(f"{prefix} Ask"))
    ltp = safe_float(row.get(f"{prefix} LTP"))
    delta = abs(safe_float(candidate.get("delta")))
    iv = safe_float(candidate.get("iv"))
    pop = safe_float(candidate.get("pop"))
    score = safe_float(candidate.get("score"), 0)
    alignment = int(candidate.get("alignment", 0) or 0)
    volume = safe_float(candidate.get("volume"), 0)
    oi = safe_float(candidate.get("oi"), 0)
    spread_pct = safe_float(candidate.get("spread_pct"), 999)
    quote_ok = (
        np.isfinite(bid) and np.isfinite(ask) and bid > 0 and ask > 0
        and ask >= bid
    )
    quote_spread = ((ask - bid) / max((ask + bid) / 2, 0.01) * 100) if quote_ok else 999

    # Match the main engine's quality/PoP/alignment/readiness requirements,
    # then add executable quote and tighter liquidity checks for the sidebar.
    required_score = 70 if bool(st.session_state.get("beginner_mode", True)) else 65
    required_pop = 60 if bool(st.session_state.get("beginner_mode", True)) else 55
    fails = list(candidate.get("fail_reasons") or [])
    if score < required_score:
        fails.append(f"Quality {score:.0f}/100 below {required_score}")
    if not np.isfinite(pop) or pop < required_pop:
        fails.append(f"Model PoP below {required_pop}% or unavailable")
    if alignment < 2:
        fails.append("Fewer than 2 of 3 timeframes aligned")
    if candidate.get("readiness") != "READY":
        fails.append(str(candidate.get("readiness") or "Entry not confirmed"))
    if not candidate.get("candle_confirmed"):
        fails.append("5-minute candle confirmation missing")
    if not candidate.get("volume_confirmed"):
        fails.append("Underlying volume confirmation missing")
    if not quote_ok:
        fails.append("Live executable bid/ask unavailable")
    if quote_spread > 2.0:
        fails.append(f"Bid-ask spread too wide ({quote_spread:.1f}%)")
    if not np.isfinite(delta) or not 0.35 <= delta <= 0.70:
        fails.append("Delta outside preferred 0.35–0.70 range")
    if volume < 1000 or oi <= 0:
        fails.append("Insufficient option volume or OI")
    if not np.isfinite(iv) or iv <= 0:
        fails.append("Valid IV unavailable")

    # Keep the explanation concise and avoid repeating the same failure.
    fails = list(dict.fromkeys(str(x) for x in fails if str(x).strip()))
    eligible_now = len(fails) == 0
    status_text = "ELIGIBLE — ENTRY RULES PASSED" if eligible_now else "WATCH ONLY — NOT TRADEABLE NOW"
    status_bg = "#dcfce7" if eligible_now else "#fff7ed"
    status_fg = "#166534" if eligible_now else "#9a3412"

    st.markdown(
        f"<div style='border:1px solid #e2e8f0;border-radius:9px;padding:10px;margin-bottom:5px;'>"
        f"<div style='font-size:20px;font-weight:900;color:{color};'>BUY {side} · {strike:,.0f}</div>"
        f"<div style='font-size:12px;color:#475467;margin:3px 0 8px;'>"
        f"Expiry {selected_expiry} · Spot {fmt_price(spot)}</div>"
        f"<div style='display:grid;grid-template-columns:1fr 1fr;gap:6px;font-size:12px;'>"
        f"<div>Entry ask<br><b>{fmt_price(ask) if quote_ok else 'Unavailable'}</b></div>"
        f"<div>LTP<br><b>{fmt_price(ltp)}</b></div>"
        f"<div>Delta<br><b>{delta:.2f}</b></div>"
        f"<div>IV<br><b>{iv:.1f}%</b></div>"
        f"<div>Quality<br><b>{score:.0f}/100</b></div>"
        f"<div>Model PoP<br><b>{pop:.1f}%</b></div>"
        f"<div>Volume / OI<br><b>{volume:,.0f} / {oi:,.0f}</b></div>"
        f"<div>Bid-ask width<br><b>{quote_spread:.1f}%</b></div>"
        f"</div><div style='margin-top:9px;padding:7px;border-radius:6px;background:{status_bg};"
        f"color:{status_fg};font-size:11px;font-weight:900;text-align:center;'>{status_text}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    if quote_ok:
        st.caption(
            f"Suggested premium entry reference: ask {fmt_price(ask)} · "
            f"SL {fmt_price(candidate.get('sl'))} · T1 {fmt_price(candidate.get('target1'))}"
        )
    st.caption(str(candidate.get("trigger") or "Wait for a valid price/volume trigger."))
    if fails:
        with st.expander(f"Why this {side} is not eligible ({len(fails)} checks)"):
            for reason in fails[:8]:
                st.write(f"• {reason}")
    else:
        st.success("All sidebar strike-selection checks passed. Confirm the live quote and risk before entry.")

with strike_selector_placeholder:
    st.divider()
    st.markdown("### 🎯 MOST ELIGIBLE STRIKES")
    st.caption(
        "Top live CE and PE candidates for the analysed stock, ranked by the existing "
        "multi-factor engine. A candidate marked WATCH ONLY is not an entry recommendation."
    )
    _render_single_option_shortlist("📈 CALL OPTION — CE", "CE", raw_call_option_candidate)
    _render_single_option_shortlist("📉 PUT OPTION — PE", "PE", raw_put_option_candidate)
    st.caption(
        "Checks: 5m/30m/daily trend, RSI/momentum, VWAP, OI walls and OI change, "
        "delta, IV, volume, OI, bid-ask liquidity, model PoP and entry confirmation. "
        "Model PoP is an estimate, not a guaranteed win rate."
    )

# Premium-first selection: favor protected credit spreads modestly, without
# allowing a lower-quality setup to bypass the normal quality/PoP/readiness gates.
# A live-quote Iron Condor may compete only when its strategy-specific checks pass.
_selection_candidates = []
for _base_score, _action_name, _candidate in eligible:
    _pop_value = safe_float(_candidate.get("pop"), 0)
    _quality_value = safe_float(_candidate.get("score"), 0)
    _volume_value = safe_float(_candidate.get("volume"), 0)
    _premium_preference = 8.0 if _action_name in {"CALL SELL", "PUT SELL"} else 0.0
    _selection_score = _quality_value + _pop_value * 0.20 + min(_volume_value / 100000, 3) + _premium_preference
    _selection_candidates.append((_selection_score, _action_name, _candidate))

_iron_condor = supplemental_strategy_plans.get("IRON CONDOR")
if _iron_condor:
    _ic_pop = safe_float(_iron_condor.get("pop"), np.nan)
    _ic_ready = (
        not (_iron_condor.get("fail_reasons") or [])
        and _iron_condor.get("readiness") == "READY"
        and safe_float(_iron_condor.get("score"), 0) >= MIN_SCORE
        and np.isfinite(_ic_pop) and _ic_pop >= safe_float(_iron_condor.get("minimum_pop"), 55)
        and str(regime or "").upper() == "RANGE"
    )
    if _ic_ready:
        _ic_score = safe_float(_iron_condor.get("score"), 0) + _ic_pop * 0.20 + min(safe_float(_iron_condor.get("volume"), 0) / 100000, 3)
        _selection_candidates.append((_ic_score, "IRON CONDOR", _iron_condor))

if _selection_candidates:
    _, decision, best_plan = max(_selection_candidates, key=lambda item: item[0])
else:
    decision = "NO TRADE"
    # Keep the best reference candidate only for diagnostics; it is not a recommendation.
    _reference_candidates = [(safe_float(plan.get("score"), 0), action, plan)
                             for action, plan in strategy_plans.items() if plan]
    best_plan = max(_reference_candidates, key=lambda item: item[0])[2] if _reference_candidates else None

# ============================================================
# BEGINNER SAFETY + EXPLAINABILITY LAYER
# ============================================================
# This layer sits above the existing engine. It does not alter the underlying
# indicators, option-chain calculations or Upstox data. When enabled, it adds
# stricter execution gates intended to make the primary output easier to use
# responsibly as a beginner decision-support tool.
beginner_mode = bool(st.session_state.get("beginner_mode", True))
beginner_safety_reasons = []
beginner_checks = []

def _add_beginner_check(name, status, detail):
    beginner_checks.append({"name": name, "status": status, "detail": detail})

if beginner_mode and decision in {"CALL BUY", "PUT BUY"}:
    # Debit spreads retain the additional beginner confirmation checks. Credit spreads
    # are allowed only after the defined-risk spread conversion and base engine gates. Option selling can
    # involve materially different margin and tail-risk characteristics and is
    # therefore kept visible in the engine result but cannot become the primary
    # beginner execution decision.
    candidate = strategy_plans.get(decision) if decision in {"CALL BUY", "PUT BUY"} else None
    if candidate:
        score = safe_float(candidate.get("score"), 0)
        pop = safe_float(candidate.get("pop"), np.nan)
        alignment = int(candidate.get("alignment", 0) or 0)
        rr1 = safe_float(candidate.get("rr1"), 0)
        delta = abs(safe_float(candidate.get("delta"), np.nan))
        spread_pct = safe_float(candidate.get("spread_pct"), 999)
        volume = safe_float(candidate.get("volume"), 0)
        hard_fail = candidate.get("fail_reasons") or []
        trigger_hit = bool(candidate.get("trigger_hit"))
        candle_confirmed = bool(candidate.get("candle_confirmed"))
        volume_confirmed = bool(candidate.get("volume_confirmed"))

        _add_beginner_check("Quality score", "pass" if score >= 70 else "fail", f"{score:.0f}/100 · beginner threshold 70")
        _add_beginner_check("Model PoP", "pass" if np.isfinite(pop) and pop >= 60 else "fail", f"{pop:.1f}% · beginner threshold 60%" if np.isfinite(pop) else "Unavailable")
        _add_beginner_check("Timeframe alignment", "pass" if alignment >= 2 else "fail", f"{alignment}/3 timeframes aligned")
        _add_beginner_check("Entry confirmation", "pass" if trigger_hit and candle_confirmed and volume_confirmed else "wait", "Breakout + candle + volume confirmation required")
        _add_beginner_check("Risk / reward", "pass" if rr1 >= 1.0 else "fail", f"T1 R:R {rr1:.2f} · minimum 1.00")
        _add_beginner_check("Option liquidity", "pass" if spread_pct <= 2 and volume >= 1000 else "fail", f"Spread {spread_pct:.1f}% · Volume {volume:,.0f}")
        _add_beginner_check("Delta", "pass" if np.isfinite(delta) and 0.35 <= delta <= 0.70 else "fail", f"|Delta| {delta:.2f} · preferred 0.35–0.70" if np.isfinite(delta) else "Unavailable")
        _add_beginner_check("Existing engine gates", "pass" if not hard_fail else "fail", "All hard checks passed" if not hard_fail else "; ".join(hard_fail))

        safety_fail = (
            score < 70 or not np.isfinite(pop) or pop < 60 or alignment < 2 or
            not (trigger_hit and candle_confirmed and volume_confirmed) or
            rr1 < 1.0 or spread_pct > 2 or volume < 1000 or
            not np.isfinite(delta) or delta < 0.35 or delta > 0.70 or
            bool(hard_fail)
        )
        if safety_fail:
            beginner_safety_reasons.append("One or more beginner safety checks did not pass")
            decision = "NO TRADE"
            best_plan = None

    # If no BUY candidate survived, make the reason explicit rather than
    # presenting the best SELL candidate as a beginner trade.
    if decision == "NO TRADE" and not beginner_checks:
        _add_beginner_check("Trade candidate", "fail", "No BUY setup passed the existing engine gates")

# The decision remains binary at the primary UI level: an executable setup or
# NO TRADE. Beginner Safety adds an additional layer; it never guarantees a
# winning trade.

# Forward-test logging is intentionally backend-only. It does not change the UI.
if decision != "NO TRADE" and best_plan:
    log_signal(symbol, selected_expiry, decision, best_plan, spot, pcr, support, resistance, tf5, tf30, daily_tech, regime)


# ENGINE RESULT: strategy cards in a fixed 2-column grid.
st.markdown("""<style>
.fo-engine-grid{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;width:100%;align-items:stretch;}
.fo-engine-grid .fo-engine-card{min-width:0!important;width:100%!important;margin:0!important;height:100%;box-sizing:border-box;}
@media (max-width:760px){.fo-engine-grid{grid-template-columns:1fr;}}
</style>""",unsafe_allow_html=True)

# ============================================================
# VISUAL DASHBOARD — UI ONLY
# ============================================================
# The trading engine above is intentionally untouched. Everything below this
# point is presentation-only: hierarchy, cards, spacing, typography and
# responsive layout.
st.markdown("""
<style>
/* Premium dashboard layer */
.fo-shell {max-width:1500px;margin:0 auto;}
.fo-hero{background:linear-gradient(135deg,#0b1f33 0%,#123b5d 55%,#155e75 100%);border-radius:20px;padding:24px 28px;color:#fff;box-shadow:0 10px 30px rgba(15,45,70,.14);margin:2px 0 18px;position:relative;overflow:hidden;}
.fo-hero:after{content:"";position:absolute;right:-90px;top:-120px;width:300px;height:300px;border-radius:50%;background:rgba(255,255,255,.055);}
.fo-hero-top{display:flex;align-items:center;justify-content:space-between;gap:18px;position:relative;z-index:1;}
.fo-brand{font-size:32px;font-weight:900;letter-spacing:-.6px;line-height:1.1;}
.fo-tagline{font-size:15px;color:rgba(255,255,255,.72);margin-top:6px;letter-spacing:.15px;}
.fo-live{padding:10px 14px;border-radius:12px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.15);text-align:right;min-width:150px;}
.fo-live b{display:block;font-size:15px;letter-spacing:.4px;}.fo-live small{display:block;margin-top:4px;font-size:13px;color:rgba(255,255,255,.68);}
.fo-section{font-size:15px;font-weight:900;letter-spacing:1px;color:#667085;margin:22px 2px 9px;display:flex;align-items:center;gap:9px;}
.fo-section:after{content:"";height:1px;background:#e7ebf0;flex:1;}
.fo-instrument{display:flex;align-items:end;justify-content:space-between;gap:14px;background:#fff;border:1px solid #e7ebf0;border-radius:15px;padding:15px 18px;margin-bottom:14px;box-shadow:0 3px 12px rgba(16,42,67,.035);}
.fo-symbol{font-size:27px;font-weight:900;color:#182230;letter-spacing:-.3px;}.fo-symbol-note{font-size:14px;color:#98a2b3;margin-top:3px;}
.fo-regime{font-size:14px;font-weight:850;color:#475467;background:#f3f5f7;border:1px solid #e5e7eb;padding:7px 10px;border-radius:20px;}
.fo-metrics{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:10px;}
.fo-metric{background:#fff;border:1px solid #e7ebf0;border-radius:14px;padding:14px 13px;min-height:94px;box-shadow:0 3px 12px rgba(16,42,67,.03);}
.fo-metric-label{font-size:12px;font-weight:900;color:#98a2b3;letter-spacing:.8px;}.fo-metric-value{font-size:22px;font-weight:900;color:#182230;margin-top:8px;line-height:1.1;white-space:nowrap;}.fo-metric-note{font-size:12px;color:#98a2b3;margin-top:7px;}
.fo-metric.spot{background:linear-gradient(180deg,#f7fbff,#fff);border-color:#d9e8f2;}.fo-metric.spot .fo-metric-value{font-size:25px;}
.fo-metric.support{border-left:4px solid #16a34a;}.fo-metric.support .fo-metric-value{color:#147a3d;}.fo-metric.resistance{border-left:4px solid #dc2626;}.fo-metric.resistance .fo-metric-value{color:#b4232f;}
.fo-decision{border-radius:19px;padding:22px;border:1px solid #e3e7eb;box-shadow:0 7px 22px rgba(16,42,67,.055);background:#fff;}
.fo-decision.call{background:linear-gradient(135deg,#f3fcf6,#fff);border-color:#bfe4c9;}.fo-decision.put{background:linear-gradient(135deg,#fff5f5,#fff);border-color:#f0c5c8;}.fo-decision.neutral{background:linear-gradient(135deg,#f7f8fa,#fff);}
.fo-decision-row{display:flex;justify-content:space-between;align-items:center;gap:15px;}.fo-decision-label{font-size:13px;font-weight:900;color:#98a2b3;letter-spacing:1px;}.fo-decision-title{font-size:37px;font-weight:950;letter-spacing:-1px;margin-top:4px;}.fo-decision.call .fo-decision-title{color:#147a3d}.fo-decision.put .fo-decision-title{color:#b4232f}.fo-decision.neutral .fo-decision-title{color:#475467;}
.fo-decision-note{font-size:14px;color:#667085;margin-top:6px;}.fo-score-ring{min-width:100px;text-align:center;border-radius:15px;background:rgba(255,255,255,.72);border:1px solid rgba(0,0,0,.06);padding:11px 13px;}.fo-score-ring b{display:block;font-size:28px;color:#182230;line-height:1;}.fo-score-ring span{font-size:12px;color:#98a2b3;font-weight:800;letter-spacing:.6px;}
.fo-decision-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:9px;margin-top:17px;}.fo-decision-cell{background:rgba(255,255,255,.72);border:1px solid rgba(16,42,67,.07);border-radius:11px;padding:11px;text-align:center;}.fo-decision-cell span{display:block;font-size:12px;font-weight:900;color:#98a2b3;letter-spacing:.7px;}.fo-decision-cell b{display:block;font-size:18px;color:#182230;margin-top:5px;}
.fo-engine{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;}.fo-engine-card{background:#fff;border:1px solid #e7ebf0;border-radius:14px;padding:14px;box-shadow:0 3px 12px rgba(16,42,67,.03);position:relative;overflow:hidden;}.fo-engine-card.selected{border-color:#8fcfa1;box-shadow:0 5px 18px rgba(20,122,61,.09);}.fo-engine-card.rejected{opacity:.82;}.fo-engine-top{display:flex;justify-content:space-between;gap:8px;align-items:center;}.fo-engine-action{font-size:15px;font-weight:900;color:#182230;}.fo-engine-status{font-size:11px;font-weight:900;padding:5px 7px;border-radius:10px;letter-spacing:.5px;background:#f2f4f7;color:#667085;}.fo-engine-card.selected{background:#eaf8ef;border-color:#8fcfa1;box-shadow:0 5px 18px rgba(20,122,61,.12);}.fo-engine-card.selected .fo-engine-status{background:#16a34a;color:#fff;}.fo-engine-card:not(.rejected):not(.selected) .fo-engine-status{background:#16a34a;color:#fff;}.fo-engine-card.rejected{background:#fff0f1;border-color:#f2c5c8;opacity:1;}.fo-engine-card.rejected .fo-engine-status{background:#dc2626;color:#fff;}.fo-engine-contract{font-size:25px;font-weight:900;margin:10px 0 12px;color:#182230;}.fo-engine-stats{display:grid;grid-template-columns:1fr 1fr;gap:7px;}.fo-engine-stats div{background:#f8fafc;border-radius:9px;padding:8px;}.fo-engine-stats span{display:block;font-size:11px;color:#98a2b3;font-weight:900;}.fo-engine-stats b{display:block;font-size:16px;margin-top:3px;color:#182230;}.fo-engine-reason{font-size:12px;color:#98a2b3;line-height:1.45;margin-top:10px;min-height:26px;}
.fo-plan-head{display:flex;align-items:center;justify-content:space-between;gap:14px;background:#fff;border:1px solid #e7ebf0;border-radius:16px 16px 0 0;padding:17px 19px;}.fo-plan-action{font-size:13px;font-weight:900;color:#98a2b3;letter-spacing:.8px;}.fo-plan-contract{font-size:25px;font-weight:900;color:#182230;margin-top:3px;}.fo-plan-pop{font-size:24px;font-weight:900;color:#147a3d;white-space:nowrap;}.fo-levels{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:7px;margin-top:9px;}.fo-level{background:#fff;border:1px solid #e7ebf0;border-radius:13px;padding:11px 9px;min-height:94px;min-width:0;box-sizing:border-box;overflow:hidden;}.fo-level span{display:block;font-size:11px;color:#98a2b3;font-weight:900;letter-spacing:.45px;white-space:nowrap;}.fo-level b{display:block;font-size:18px;color:#182230;margin-top:7px;white-space:nowrap;}.fo-level small{display:block;font-size:11px;color:#98a2b3;margin-top:4px;line-height:1.25;}.fo-level.entry{border-top:3px solid #3b82f6;}.fo-level.sl{border-top:3px solid #dc2626;}.fo-level.t1{border-top:3px solid #16a34a;}.fo-level.t2{border-top:3px solid #0f766e;}.fo-level.t3{border-top:3px solid #059669;}.fo-level.t4{border-top:3px solid #047857;}.fo-level.greeks{border-top:3px solid #7c3aed;}.fo-level-pct{font-weight:800!important;font-size:13px!important;}.fo-level-lot{font-weight:900!important;font-size:13px!important;margin-top:2px!important;}.fo-level.entry .fo-level-pct,.fo-level.entry .fo-level-lot{color:#475467;}.fo-level.sl .fo-level-pct,.fo-level.sl .fo-level-lot{color:#b4232f;}.fo-level.t1 .fo-level-pct,.fo-level.t1 .fo-level-lot,.fo-level.t2 .fo-level-pct,.fo-level.t2 .fo-level-lot,.fo-level.t3 .fo-level-pct,.fo-level.t3 .fo-level-lot,.fo-level.t4 .fo-level-pct,.fo-level.t4 .fo-level-lot{color:#147a3d;}
.fo-exit{background:#fff;border:1px solid #e7ebf0;border-radius:13px;padding:13px 16px;margin-top:9px;display:flex;gap:12px;align-items:flex-start;}.fo-exit-icon{font-size:21px;}.fo-exit span{display:block;font-size:12px;color:#98a2b3;font-weight:900;letter-spacing:.6px;}.fo-exit b{display:block;font-size:14px;color:#344054;line-height:1.5;margin-top:3px;}
.fo-sr{display:grid;grid-template-columns:1fr 1.2fr 1fr;border:1px solid #e7ebf0;border-radius:16px;overflow:hidden;background:#fff;box-shadow:0 3px 12px rgba(16,42,67,.03);}.fo-sr-side{padding:20px;text-align:center;display:flex;flex-direction:column;justify-content:center;}.fo-sr-side.support{background:#f4fbf6;}.fo-sr-side.resistance{background:#fff6f6;}.fo-sr-side span{font-size:12px;font-weight:900;letter-spacing:.7px;}.fo-sr-side.support span{color:#147a3d;}.fo-sr-side.resistance span{color:#b4232f;}.fo-sr-side b{font-size:28px;margin-top:7px;color:#182230;}.fo-sr-side small{font-size:13px;color:#98a2b3;margin-top:4px;}.fo-sr-mid{display:flex;align-items:center;justify-content:center;flex-direction:column;gap:8px;border-left:1px dashed #dfe3e8;border-right:1px dashed #dfe3e8;padding:15px;}.fo-sr-mid span{font-size:12px;color:#98a2b3;font-weight:800;}.fo-current{font-size:21px;font-weight:900;background:#f5f7f9;border:1px solid #e5e7eb;border-radius:22px;padding:8px 15px;color:#182230;}
.fo-why{background:#fff;border:1px solid #e7ebf0;border-radius:15px;padding:6px 17px;box-shadow:0 3px 12px rgba(16,42,67,.03);}.fo-why-line{padding:10px 2px;border-bottom:1px solid #eef0f2;font-size:14px;color:#344054;line-height:1.5;}.fo-why-line:last-child{border-bottom:0;}
.fo-footer{margin-top:22px;padding:13px 15px;border-radius:12px;background:#f3f5f7;color:#98a2b3;font-size:12px;line-height:1.6;text-align:center;}
.fo-safety-banner{display:flex;align-items:center;justify-content:space-between;gap:14px;background:linear-gradient(135deg,#eff6ff,#f8fbff);border:1px solid #93c5fd;border-left:6px solid #2563eb;border-radius:14px;padding:14px 16px;margin:12px 0 16px;}
.fo-safety-banner b{font-size:16px;color:#12395b;}.fo-safety-banner span{font-size:13px;color:#52657a;display:block;margin-top:3px;line-height:1.45;}.fo-safety-badge{background:#dbeafe;color:#1d4ed8;border:1px solid #93c5fd;padding:7px 10px;border-radius:20px;font-size:12px;font-weight:900;white-space:nowrap;}
.fo-explain-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;}
.fo-explain-card{background:#fff;border:1px solid #e7ebf0;border-radius:12px;padding:11px 12px;}.fo-explain-card.pass{border-left:4px solid #16a34a;background:#f6fcf7;}.fo-explain-card.wait{border-left:4px solid #f59e0b;background:#fffbeb;}.fo-explain-card.fail{border-left:4px solid #dc2626;background:#fff7f7;}.fo-explain-top{display:flex;justify-content:space-between;gap:10px;align-items:center;}.fo-explain-name{font-size:13px;font-weight:900;color:#182230;}.fo-explain-status{font-size:11px;font-weight:900;padding:4px 7px;border-radius:8px;}.fo-explain-card.pass .fo-explain-status{background:#dcfce7;color:#166534;}.fo-explain-card.wait .fo-explain-status{background:#fef3c7;color:#92400e;}.fo-explain-card.fail .fo-explain-status{background:#fee2e2;color:#991b1b;}.fo-explain-detail{font-size:12px;color:#667085;line-height:1.45;margin-top:6px;}
.fo-risk-box{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;background:#fff;border:1px solid #e7ebf0;border-radius:14px;padding:13px;margin-top:12px;}.fo-risk-cell{background:#f8fafc;border-radius:10px;padding:10px;text-align:center;}.fo-risk-cell span{display:block;font-size:11px;font-weight:900;color:#98a2b3;letter-spacing:.6px;}.fo-risk-cell b{display:block;font-size:18px;color:#182230;margin-top:4px;}
.fo-beginner-note{background:#fffbeb;border:1px solid #fbbf24;border-radius:12px;padding:12px 14px;color:#92400e;font-size:13px;line-height:1.5;margin-top:10px;}

/* Hide Streamlit's dataframe chrome when we no longer use it for the engine panel. */
.fo-hide{display:none;}
@media(max-width:1100px){.fo-metrics{grid-template-columns:repeat(4,1fr)}.fo-engine{grid-template-columns:repeat(2,1fr)}.fo-levels{grid-template-columns:repeat(4,minmax(0,1fr))}}
@media(max-width:720px){.fo-hero-top,.fo-instrument,.fo-decision-row{align-items:flex-start;flex-direction:column}.fo-live{width:100%;text-align:left}.fo-metrics{grid-template-columns:repeat(2,1fr)}.fo-engine{grid-template-columns:1fr}.fo-decision-grid{grid-template-columns:repeat(2,1fr)}.fo-levels{grid-template-columns:repeat(2,minmax(0,1fr))}.fo-sr{grid-template-columns:1fr}.fo-sr-mid{border-left:0;border-right:0;border-top:1px dashed #dfe3e8;border-bottom:1px dashed #dfe3e8}.fo-brand{font-size:27px}}
</style>
""", unsafe_allow_html=True)

now_ist = datetime.now(ZoneInfo("Asia/Kolkata"))
market_open = now_ist.weekday() < 5 and (now_ist.hour, now_ist.minute) >= (9, 15) and (now_ist.hour, now_ist.minute) <= (15, 30)
status_text = "● LIVE DATA" if market_open else "● MARKET CLOSED"
status_bg = "#16a34a" if market_open else "#dc2626"

st.markdown(f"""
<div class="fo-hero">
  <div class="fo-hero-top">
    <div>
      <div class="fo-brand">📊 FO PRO Trader Assistant</div>
      <div class="fo-tagline">Live Upstox data · Premium-first defined-risk F&O engine · Quality-focused trade selection</div>
    </div>
    <div class="fo-live" style="background:{status_bg};border-color:transparent;">
      <b>{status_text}</b>
      <small>{now_ist.strftime('%d %b %Y · %H:%M:%S IST')}</small>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="fo-instrument">
  <div><div class="fo-symbol">{symbol}</div><div class="fo-symbol-note">NSE F&O · Nearest expiry {selected_expiry}</div></div>
  <div class="fo-regime">MARKET REGIME · {regime}</div>
</div>
<div class="fo-section">MARKET SNAPSHOT</div>
""", unsafe_allow_html=True)

spot_note = f"{net_change:+.2f} ({change_pct:+.2f}%)"
metric_html = [
    ("SPOT", fmt_price(spot), spot_note, "spot"),
    ("EXPIRY", selected_expiry, "Nearest F&O expiry", ""),
    ("PCR", f"{pcr:.2f}" if np.isfinite(pcr) else "—", "Put / Call OI", ""),
    ("SUPPORT", fmt_price(support), "Put OI zone", "support"),
    ("RESISTANCE", fmt_price(resistance), "Call OI zone", "resistance"),
    ("VWAP", fmt_price(tf5.get("vwap")), "5m VWAP", ""),
    ("LOT SIZE", fmt_num(lot_size), "1 F&O lot", ""),
]
metrics = "<div class='fo-metrics'>"
for title, value, note, cls in metric_html:
    metrics += f"<div class='fo-metric {cls}'><div class='fo-metric-label'>{title}</div><div class='fo-metric-value'>{value}</div><div class='fo-metric-note'>{note}</div></div>"
metrics += "</div>"
st.markdown(metrics, unsafe_allow_html=True)

if beginner_mode:
    st.markdown("""
    <div class="fo-safety-banner">
      <div><b>🛡️ BEGINNER SAFETY + EXPLAINABILITY IS ON</b><span>The app requires a priced two-leg defined-risk spread, live quotes for both legs, quality checks and plain-English risk details. This is decision support — not a guarantee of profit.</span></div>
      <div class="fo-safety-badge">SAFETY ON</div>
    </div>
    """, unsafe_allow_html=True)

# Display-only strategy names. Internal action keys and decision logic remain unchanged.
_DISPLAY_STRATEGY_NAMES = {
    "PUT SELL": "Bull Put Spread",
    "CALL BUY": "Bull Call Spread",
    "CALL SELL": "Bear Call Spread",
    "PUT BUY": "Bear Put Spread",
    "IRON CONDOR": "Iron Condor",
    "IRON BUTTERFLY": "Iron Butterfly",
    "NO TRADE": "NO TRADE",
}

def _display_strategy_name(action_name):
    return _DISPLAY_STRATEGY_NAMES.get(str(action_name or ""), str(action_name or "NO TRADE").title())

st.markdown("<div class='fo-section'>TRADE DECISION</div>", unsafe_allow_html=True)
trend_name = overall_trend(tf5, tf30, daily_tech)[0].upper()
decision_class = "call" if "CALL" in decision else "put" if "PUT" in decision else "neutral"
if decision != "NO TRADE" and best_plan:
    action_pop = safe_float(best_plan.get("pop")); action_score = safe_float(best_plan.get("score"), 0)
    contract = f"BUY {best_plan.get('long_strike', best_plan['strike']):.0f} / SELL {best_plan.get('short_strike', best_plan['strike']):.0f} {'CE' if best_plan['side']=='CE' else 'PE'}"
else:
    action_pop = np.nan; action_score = max([safe_float(p.get("score"),0) for p in strategy_plans.values() if p] or [0]); contract = "No executable setup"

decision_note = {
    "CALL BUY":"Bull call debit spread — defined-risk bullish setup using a long call and a higher-strike short call.",
    "CALL SELL":"Bear call credit spread — short call protected by a higher-strike long call; defined risk.",
    "PUT BUY":"Bear put debit spread — defined-risk bearish setup using a long put and a lower-strike short put.",
    "PUT SELL":"Bull put credit spread — short put protected by a lower-strike long put; defined risk.",
    "NO TRADE":"No strategy currently meets the minimum quality, alignment, liquidity and PoP gates."
}[decision]

st.markdown(f"""
<div class="fo-decision {decision_class}">
  <div class="fo-decision-row">
    <div><div class="fo-decision-label">ENGINE OUTPUT</div><div class="fo-decision-title">{_display_strategy_name(decision)}</div><div class="fo-decision-note">{decision_note}</div></div>
    <div class="fo-score-ring"><b>{action_score:.0f}</b><span>QUALITY / 100</span></div>
  </div>
  <div class="fo-decision-grid">
    <div class="fo-decision-cell"><span>OPTION</span><b>{contract}</b></div>
    <div class="fo-decision-cell"><span>PoP</span><b>{f'{action_pop:.1f}%' if np.isfinite(action_pop) else '—'}</b></div>
    <div class="fo-decision-cell"><span>MARKET</span><b>{trend_name}</b></div>
    <div class="fo-decision-cell"><span>RISK PROFILE</span><b>{risk_profile.upper()}</b></div>
  </div>
</div>
""", unsafe_allow_html=True)


# ============================================================
# BEGINNER EXPLAINABILITY / TRADE CHECK
# ============================================================
if beginner_mode:
    st.markdown("<div class='fo-section'>BEGINNER TRADE CHECK</div>", unsafe_allow_html=True)
    checks_html = "<div class='fo-explain-grid'>"
    for item in beginner_checks:
        label = {"pass":"PASS","wait":"WAIT","fail":"STOP"}.get(item["status"], item["status"].upper())
        checks_html += f"<div class='fo-explain-card {item['status']}'><div class='fo-explain-top'><div class='fo-explain-name'>{item['name']}</div><div class='fo-explain-status'>{label}</div></div><div class='fo-explain-detail'>{item['detail']}</div></div>"
    checks_html += "</div>"
    st.markdown(checks_html, unsafe_allow_html=True)

    if decision != "NO TRADE" and best_plan:
        entry_v = safe_float(best_plan.get("entry"), 0)
        sl_v = safe_float(best_plan.get("sl"), 0)
        t1_v = safe_float(best_plan.get("target1"), 0)
        t2_v = safe_float(best_plan.get("target2"), 0)
        qty = safe_float(lot_size, 0)
        max_loss = max(entry_v - sl_v, 0) * qty
        reward_t1 = max(t1_v - entry_v, 0) * qty
        reward_t2 = max(t2_v - entry_v, 0) * qty
        t3_v = safe_float(best_plan.get("target3"), 0)
        t4_v = safe_float(best_plan.get("target4"), 0)
        reward_t3 = max(t3_v - entry_v, 0) * qty
        reward_t4 = max(t4_v - entry_v, 0) * qty
        st.markdown(f"""<div class='fo-risk-box'>
          <div class='fo-risk-cell'><span>PLANNED MAX LOSS · 1 LOT</span><b>₹{max_loss:,.0f}</b></div>
          <div class='fo-risk-cell'><span>TARGET 1 · 1 LOT</span><b>₹{reward_t1:,.0f}</b></div>
          <div class='fo-risk-cell'><span>TARGET 2 · 1 LOT</span><b>₹{reward_t2:,.0f}</b></div>
          <div class='fo-risk-cell'><span>TARGET 3 · 1 LOT</span><b>₹{reward_t3:,.0f}</b></div>
          <div class='fo-risk-cell'><span>TARGET 4 · 1 LOT</span><b>₹{reward_t4:,.0f}</b></div>
        </div>""", unsafe_allow_html=True)
        st.markdown("<div class='fo-beginner-note'>⚠️ Planned loss is based on the displayed entry and stop-loss for one lot. Real execution can differ because of slippage, spread, taxes, brokerage and fast market movement. Never treat the model PoP as a guarantee.</div>", unsafe_allow_html=True)
    else:
        st.markdown("<div class='fo-beginner-note'>⛔ No trade is displayed because the setup did not satisfy the beginner safety requirements. Waiting is a valid outcome.</div>", unsafe_allow_html=True)

st.markdown("<div class='fo-section'>ENGINE RESULT · ALL 4 STRATEGIES</div>", unsafe_allow_html=True)

st.markdown("""<style>
/* ENGINE RESULT: each strategy card fills the same full column width as View Details */
.fo-engine.fo-engine-grid{display:block!important;grid-template-columns:minmax(0,1fr)!important;grid-auto-rows:auto!important;gap:0!important;width:100%!important;max-width:100%!important;min-width:0!important;align-items:stretch!important;box-sizing:border-box!important;}
.fo-engine.fo-engine-grid .fo-engine-card{display:flex!important;flex-direction:column!important;min-width:0!important;width:100%!important;max-width:100%!important;height:100%!important;margin:0!important;box-sizing:border-box!important;}
/* Streamlit's rendered HTML wrapper must not shrink the strategy card. */
div[data-testid="stMarkdown"]:has(.fo-engine.fo-engine-grid){width:100%!important;max-width:100%!important;min-width:0!important;}


/* ============================================================
   FULL COLOR SEMANTIC UI — VISUAL ONLY
   No trading logic, API logic, calculations or layout structure changed.
   ============================================================ */
.stApp { background:linear-gradient(180deg,#eef6ff 0%,#f7f9fc 42%,#eef8f4 100%); }
.block-container { max-width:1520px; }

/* Main Streamlit controls */
.stButton > button {
    border:1px solid #93c5fd !important;
    border-radius:10px !important;
    font-weight:800 !important;
    background:linear-gradient(180deg,#eff6ff,#dbeafe) !important;
    color:#174ea6 !important;
    box-shadow:0 3px 10px rgba(37,99,235,.10) !important;
}
.stButton > button:hover { border-color:#2563eb !important; background:#dbeafe !important; color:#1d4ed8 !important; }
.stButton > button[kind="primary"] { background:linear-gradient(135deg,#2563eb,#1d4ed8) !important; color:#fff !important; border-color:#1d4ed8 !important; }
.stButton > button[kind="primary"]:hover { background:linear-gradient(135deg,#1d4ed8,#1e40af) !important; }
.stTextInput input { border:2px solid #bfdbfe !important; border-radius:10px !important; background:#f8fbff !important; font-weight:700 !important; }
.stTextInput input:focus { border-color:#2563eb !important; box-shadow:0 0 0 2px rgba(37,99,235,.12) !important; }
[data-baseweb="select"] > div { border:2px solid #c4b5fd !important; border-radius:10px !important; background:#faf8ff !important; }
.stCheckbox label { font-weight:700 !important; color:#334155 !important; }

/* Sidebar becomes a clear control/status area */
section[data-testid="stSidebar"] { background:linear-gradient(180deg,#f0f7ff 0%,#f8fbff 48%,#f2fbf6 100%); border-right:1px solid #cbdcf2; }
section[data-testid="stSidebar"] h2 { color:#12395b !important; }
section[data-testid="stSidebar"] hr { border-color:#cbdcf2 !important; }
section[data-testid="stSidebar"] .stCaption { color:#64748b !important; }

/* Instrument header */
.fo-instrument { background:linear-gradient(100deg,#ffffff 0%,#f0f7ff 55%,#effcf5 100%); border:2px solid #c9dff4; }
.fo-symbol { color:#0f3b63; }
.fo-symbol-note { color:#64748b; }
.fo-regime { background:#ede9fe; border-color:#c4b5fd; color:#6d28d9; }

/* Section titles use a strong semantic accent */
.fo-section { color:#0f4c81; }
.fo-section:before { content:""; width:7px; height:22px; border-radius:5px; background:linear-gradient(180deg,#2563eb,#06b6d4); display:inline-block; }
.fo-section:after { background:linear-gradient(90deg,#bfdbfe,#e2e8f0,transparent); }
.section-heading { color:#0f4c81; }

/* Market metrics: each category gets a visual meaning */
.fo-metric { border:1px solid #d7e2ee; background:#fff; box-shadow:0 5px 15px rgba(15,23,42,.055); }
.fo-metric.spot { background:linear-gradient(145deg,#e0f2fe,#ffffff); border-color:#7dd3fc; }
.fo-metric.spot .fo-metric-label { color:#0369a1; }
.fo-metric.spot .fo-metric-value { color:#075985; }
.fo-metric.support { background:linear-gradient(145deg,#ecfdf5,#ffffff); border-left:6px solid #16a34a; }
.fo-metric.support .fo-metric-label,.fo-metric.support .fo-metric-value { color:#15803d; }
.fo-metric.resistance { background:linear-gradient(145deg,#fff1f2,#ffffff); border-left:6px solid #dc2626; }
.fo-metric.resistance .fo-metric-label,.fo-metric.resistance .fo-metric-value { color:#b91c1c; }
.fo-metric:nth-child(4) { background:linear-gradient(145deg,#faf5ff,#ffffff); border-top:4px solid #8b5cf6; }
.fo-metric:nth-child(5) { background:linear-gradient(145deg,#fff7ed,#ffffff); border-top:4px solid #f97316; }
.fo-metric:nth-child(6) { background:linear-gradient(145deg,#ecfeff,#ffffff); border-top:4px solid #0891b2; }
.fo-metric:nth-child(7) { background:linear-gradient(145deg,#fefce8,#ffffff); border-top:4px solid #eab308; }
.fo-metric-label { color:#64748b; }
.fo-metric-value { color:#172b4d; }

/* Decision card: green = call/buy, red = put, amber/grey = no trade */
.fo-decision.call { background:linear-gradient(135deg,#dcfce7 0%,#f0fdf4 45%,#ffffff 100%); border:2px solid #4ade80; box-shadow:0 10px 26px rgba(22,163,74,.12); }
.fo-decision.put { background:linear-gradient(135deg,#ffe4e6 0%,#fff1f2 45%,#ffffff 100%); border:2px solid #fb7185; box-shadow:0 10px 26px rgba(220,38,38,.10); }
.fo-decision.neutral { background:linear-gradient(135deg,#fef3c7 0%,#fffbeb 45%,#ffffff 100%); border:2px solid #fbbf24; box-shadow:0 10px 26px rgba(245,158,11,.10); }
.fo-decision.call .fo-decision-main { color:#087f3e; }
.fo-decision.put .fo-decision-main { color:#c81e3a; }
.fo-decision.neutral .fo-decision-main { color:#92400e; }
.fo-decision .fo-decision-pop { border-radius:999px; padding:7px 12px; }
.fo-decision.call .fo-decision-pop { background:#bbf7d0; color:#166534; }
.fo-decision.put .fo-decision-pop { background:#fecdd3; color:#9f1239; }
.fo-decision.neutral .fo-decision-pop { background:#fde68a; color:#92400e; }

/* Selected trade plan */
.fo-plan-head { border:2px solid #c7d7ea; background:linear-gradient(100deg,#ffffff,#eff6ff); }
.fo-plan-action { color:#2563eb; }
.fo-plan-contract { color:#0f3b63; }
.fo-plan-pop { background:#dcfce7; border:1px solid #86efac; border-radius:999px; padding:7px 12px; color:#087f3e !important; }
.fo-level { border:1px solid #d7e2ee; box-shadow:0 4px 12px rgba(15,23,42,.045); }
.fo-level.entry { background:linear-gradient(180deg,#eff6ff,#fff); border-top:5px solid #2563eb; }
.fo-level.entry span,.fo-level.entry b { color:#1d4ed8; }
.fo-level.sl { background:linear-gradient(180deg,#fff1f2,#fff); border-top:5px solid #dc2626; }
.fo-level.sl span,.fo-level.sl b,.fo-level.sl .fo-level-pct,.fo-level.sl .fo-level-lot { color:#b91c1c !important; }
.fo-level.t1 { background:linear-gradient(180deg,#ecfdf5,#fff); border-top:5px solid #16a34a; }
.fo-level.t1 span,.fo-level.t1 b,.fo-level.t1 .fo-level-pct,.fo-level.t1 .fo-level-lot { color:#15803d !important; }
.fo-level.t2 { background:linear-gradient(180deg,#ecfeff,#fff); border-top:5px solid #0f766e; }
.fo-level.t2 span,.fo-level.t2 b,.fo-level.t2 .fo-level-pct,.fo-level.t2 .fo-level-lot { color:#0f766e !important; }
.fo-level.t3 { background:linear-gradient(180deg,#ecfdf5,#fff); border-top:5px solid #059669; }
.fo-level.t3 span,.fo-level.t3 b,.fo-level.t3 .fo-level-pct,.fo-level.t3 .fo-level-lot { color:#047857 !important; }
.fo-level.t4 { background:linear-gradient(180deg,#d1fae5,#fff); border-top:5px solid #047857; }
.fo-level.t4 span,.fo-level.t4 b,.fo-level.t4 .fo-level-pct,.fo-level.t4 .fo-level-lot { color:#065f46 !important; }
.fo-level.greeks { background:linear-gradient(180deg,#f5f3ff,#fff); border-top:5px solid #7c3aed; }
.fo-level.greeks span,.fo-level.greeks b { color:#6d28d9; }
.fo-level-pct { font-size:15px !important; }
.fo-level-lot { font-size:15px !important; }

/* Support / resistance map */
.fo-sr { border:2px solid #d7e2ee; box-shadow:0 7px 20px rgba(15,23,42,.06); }
.fo-sr-side.support { background:linear-gradient(180deg,#bbf7d0,#ecfdf5); }
.fo-sr-side.support span,.fo-sr-side.support b { color:#15803d; }
.fo-sr-side.resistance { background:linear-gradient(180deg,#fecdd3,#fff1f2); }
.fo-sr-side.resistance span,.fo-sr-side.resistance b { color:#b91c1c; }
.fo-sr-mid { background:linear-gradient(180deg,#e0f2fe,#f8fafc); }
.fo-current { background:#0369a1; border-color:#075985; color:#fff; box-shadow:0 5px 14px rgba(3,105,161,.22); }
.fo-current span { color:#dbeafe; }

/* Option cards: calls green, puts red, sell actions purple */
.option-card { border:1px solid #d7e2ee; box-shadow:0 5px 15px rgba(15,23,42,.055); }
.option-call { background:linear-gradient(180deg,#dcfce7,#ffffff); border-top:6px solid #16a34a; }
.option-put { background:linear-gradient(180deg,#ffe4e6,#ffffff); border-top:6px solid #dc2626; }
.option-selected { box-shadow:0 10px 25px rgba(15,23,42,.12); }
.selected-tag { background:#16a34a; color:#fff; border-color:#15803d; }
.option-readiness.status-green { background:#bbf7d0; color:#166534; border-color:#4ade80; }
.option-readiness.status-yellow { background:#fde68a; color:#92400e; border-color:#f59e0b; }
.option-readiness.status-red { background:#fecdd3; color:#9f1239; border-color:#fb7185; }
.option-readiness.status-grey { background:#e2e8f0; color:#475569; border-color:#94a3b8; }

/* Checks: instantly readable pass / wait / fail */
.check-card { border:2px solid #d7e2ee; background:linear-gradient(180deg,#fff,#f8fafc); }
.check-row { border-bottom-color:#e2e8f0; }
.check-pass { background:#ecfdf5; border-radius:7px; padding:4px 7px; color:#15803d !important; }
.check-wait { background:#fffbeb; border-radius:7px; padding:4px 7px; color:#b45309 !important; }
.check-fail { background:#fff1f2; border-radius:7px; padding:4px 7px; color:#be123c !important; }

/* Exit / why sections */
.fo-exit { background:linear-gradient(100deg,#eff6ff,#ecfeff); border:2px solid #93c5fd; }
.fo-exit-icon { background:#2563eb; color:#fff; border-radius:50%; padding:4px 7px; }
.fo-why { border:2px solid #d7e2ee; }
.fo-why-line { border-bottom-color:#e2e8f0; }
.fo-why-line:before { content:"✓"; display:inline-flex; align-items:center; justify-content:center; width:20px; height:20px; margin-right:7px; border-radius:50%; background:#dcfce7; color:#15803d; font-weight:900; }
.fo-footer { background:linear-gradient(90deg,#e0f2fe,#ecfdf5); border:1px solid #bfdbfe; color:#475569; }

/* Scanner */
.scanner-status-active { background:#dcfce7 !important; border-color:#4ade80 !important; color:#166534 !important; }
.scanner-status-running { background:#dbeafe !important; border-color:#60a5fa !important; color:#1d4ed8 !important; }
.scanner-status-closed { background:#e2e8f0 !important; border-color:#94a3b8 !important; color:#475569 !important; }
.scanner-status-error { background:#ffedd5 !important; border-color:#fb923c !important; color:#c2410c !important; }
.scanner-call-action { background:#bbf7d0 !important; color:#166534 !important; }
.scanner-put-action { background:#fecdd3 !important; color:#9f1239 !important; }
.scanner-sell-action { background:#ddd6fe !important; color:#6d28d9 !important; }
.scanner-stat { background:#fff !important; border:1px solid #dbe5ef; box-shadow:0 2px 8px rgba(15,23,42,.04); }

/* Positive / warning / negative generic alert blocks */
.status-green { background:linear-gradient(135deg,#dcfce7,#f0fdf4) !important; border-color:#4ade80 !important; }
.status-yellow { background:linear-gradient(135deg,#fef3c7,#fffbeb) !important; border-color:#fbbf24 !important; }
.status-red { background:linear-gradient(135deg,#ffe4e6,#fff1f2) !important; border-color:#fb7185 !important; }
.status-grey { background:linear-gradient(135deg,#e2e8f0,#f8fafc) !important; border-color:#94a3b8 !important; }
.tab-positive { background:#dcfce7 !important; border-color:#4ade80 !important; color:#166534 !important; }
.tab-danger { background:#ffe4e6 !important; border-color:#fb7185 !important; color:#9f1239 !important; }
</style>""", unsafe_allow_html=True)

# Render each strategy card and its action directly together. This keeps the
# View Details button immediately below the corresponding PASS/SELECTED trade.
_engine_order = ["CALL BUY", "PUT SELL", "CALL SELL", "PUT BUY", "IRON CONDOR", "IRON BUTTERFLY"]  # Display order: Bull Call, Bull Put; Bear Call, Bear Put; Iron Condor, Iron Butterfly
_engine_rows = [st.columns(2) for _ in range((len(_engine_order) + 1) // 2)]

def _engine_status(action_name, candidate_plan):
    if not candidate_plan:
        return "NO DATA"
    if action_name in strategy_plans:
        if action_name == decision:
            return "SELECTED"
        # Preserve the existing PASS calculation for the original four strategies.
        if (not candidate_plan.get("fail_reasons") and
            safe_float(candidate_plan.get("score"), 0) >= MIN_SCORE and
            safe_float(candidate_plan.get("pop"), 0) >= MIN_POP):
            return "PASS"
        return "REJECTED"
    # Supplemental strategies use their own explicit strategy-specific PoP floor.
    if (not candidate_plan.get("fail_reasons") and
        safe_float(candidate_plan.get("score"), 0) >= MIN_SCORE and
        safe_float(candidate_plan.get("pop"), 0) >= safe_float(candidate_plan.get("minimum_pop"), MIN_POP) and
        candidate_plan.get("readiness") == "READY"):
        return "PASS"
    return "REJECTED"

for _idx, _action in enumerate(_engine_order):
    _plan = all_strategy_plans.get(_action)
    _status = _engine_status(_action, _plan)
    _col = _engine_rows[_idx // 2][_idx % 2]
    with _col:
        if not _plan:
            st.markdown("<div class='fo-engine-card rejected'><div class='fo-engine-top'><div class='fo-engine-action'>" + _display_strategy_name(_action) + "</div><div class='fo-engine-status'>NO DATA</div></div><div class='fo-engine-contract'>—</div><div class='fo-engine-reason'>No valid candidate was produced.</div></div>", unsafe_allow_html=True)
            continue
        _fails = ", ".join(_plan.get("fail_reasons") or []) or "All hard checks passed"
        _selected = _action == decision
        _status_class = "selected" if _selected else ("" if _status == "PASS" else "rejected")
        _card_html = f"""
        <div class='fo-engine fo-engine-grid' style='display:block!important;grid-template-columns:minmax(0,1fr)!important;width:100%!important;max-width:100%!important;min-width:0!important;box-sizing:border-box!important;'>
          <div class='fo-engine-card {_status_class}'>
            <div class='fo-engine-top'><div class='fo-engine-action'>{_display_strategy_name(_action)}</div><div class='fo-engine-status'>{_status}</div></div>
            <div class='fo-engine-contract'>{_display_strategy_name(_action)}<br>{_plan.get('long_strike', _plan['strike']):.0f} / {_plan.get('short_strike', _plan['strike']):.0f}</div>
            <div class='fo-engine-stats'><div><span>PoP</span><b>{safe_float(_plan.get('pop')):.1f}%</b></div><div><span>QUALITY</span><b>{safe_float(_plan.get('score'),0):.0f}/100</b></div></div>
            <div class='fo-engine-reason'>{_fails}</div>
          </div>
        </div>"""
        st.markdown(_card_html, unsafe_allow_html=True)
        # The button belongs directly beneath the relevant card. The selected
        # strategy must also have this button (not only non-selected PASS cards).
        if _status in {"PASS", "SELECTED"}:
            _btn_label = f"View Details · {_display_strategy_name(_action)}"
            if st.button(
                _btn_label,
                key=f"view_pass_details_{_action.replace(' ', '_')}",
                use_container_width=True,
                type="primary",
            ):
                st.session_state["fo_pass_details_action"] = _action
        # Rejected / NO DATA strategies intentionally have no details button.

_details_action = st.session_state.get("fo_pass_details_action")
_details_plan = all_strategy_plans.get(_details_action) if _details_action else None
if _details_plan and _engine_status(_details_action, _details_plan) in {"PASS", "SELECTED"}:
    _details_status = _engine_status(_details_action, _details_plan)
    st.markdown(
        f"<div class='fo-section'>{'SELECTED' if _details_status == 'SELECTED' else 'PASS'} STRATEGY · TRADE DETAILS</div>",
        unsafe_allow_html=True,
    )
    _is_credit = bool(_details_plan.get("is_credit_spread", False))
    _unit_entry = safe_float(_details_plan.get("entry"), 0)
    _lot_qty = safe_float(lot_size, 0)
    _max_profit_lot = safe_float(_details_plan.get("max_profit_lot"), 0)
    _max_loss_lot = safe_float(_details_plan.get("max_loss_lot"), 0)
    # Capital estimate is the spread's defined-risk exposure, not a live broker margin quote.
    _estimated_margin = (_max_loss_lot if _is_credit else _unit_entry * _lot_qty)
    _opt_side = "CE" if _details_plan.get("side") == "CE" else "PE"
    _expiry_text = str(selected_expiry)
    st.markdown(f"""
    <div class='fo-plan-head'>
      <div><div class='fo-plan-action'>{_display_strategy_name(_details_action)}</div>
      <div class='fo-plan-contract'>{'SELL' if _is_credit else 'BUY'} {_details_plan.get('short_strike', _details_plan.get('strike', 0)):.0f} {_opt_side} / {'BUY' if _is_credit else 'SELL'} {_details_plan.get('long_strike', _details_plan.get('strike', 0)):.0f} {_opt_side}</div>
      <div style='font-size:13px;color:#475569;margin-top:5px;'>Expiry {_expiry_text} · {int(_lot_qty) if _lot_qty > 0 else '—'} units per lot · {safe_float(_details_plan.get('pop'), 0):.1f}% model PoP · Quality {safe_float(_details_plan.get('score'), 0):.0f}/100</div></div>
      <div class='fo-plan-pop'>ENTRY ₹{_unit_entry:,.2f}</div>
    </div>
    """, unsafe_allow_html=True)
    _extra_legs = _details_plan.get("legs") or []
    if _extra_legs:
        _legs_html = "".join(
            f"<div class='fo-level entry'><span>LEG {i+1} · {html.escape(str(leg.get('action','')))}</span><b>{safe_float(leg.get('strike'),0):.0f} {html.escape(str(leg.get('side','')))}</b><small>Quoted premium ₹{safe_float(leg.get('entry_price'),0):,.2f}</small></div>"
            for i, leg in enumerate(_extra_legs)
        )
        _contract_text = " · ".join(f"{leg.get('action')} {safe_float(leg.get('strike'),0):.0f} {leg.get('side')}" for leg in _extra_legs)
    else:
        _leg1_action = "SELL" if _is_credit else "BUY"
        _leg2_action = "BUY" if _is_credit else "SELL"
        _leg1_strike = safe_float(_details_plan.get("short_strike"), 0) if _is_credit else safe_float(_details_plan.get("long_strike"), 0)
        _leg2_strike = safe_float(_details_plan.get("long_strike"), 0) if _is_credit else safe_float(_details_plan.get("short_strike"), 0)
        _leg1_price = safe_float(_details_plan.get("short_entry"), 0) if _is_credit else safe_float(_details_plan.get("long_entry"), 0)
        _leg2_price = safe_float(_details_plan.get("long_entry"), 0) if _is_credit else safe_float(_details_plan.get("short_entry"), 0)
        _legs_html = f"<div class='fo-level entry'><span>LEG 1 · {_leg1_action}</span><b>{_leg1_strike:.0f} {_opt_side}</b><small>Quoted premium ₹{_leg1_price:,.2f}</small></div><div class='fo-level entry'><span>LEG 2 · {_leg2_action}</span><b>{_leg2_strike:.0f} {_opt_side}</b><small>Quoted premium ₹{_leg2_price:,.2f}</small></div>"
        _contract_text = f"{_leg1_action} {_leg1_strike:.0f} {_opt_side} / {_leg2_action} {_leg2_strike:.0f} {_opt_side}"
    st.markdown(f"""
    <div class='fo-plan-head'>
      <div><div class='fo-plan-action'>{html.escape(_display_strategy_name(_details_action))}</div>
      <div class='fo-plan-contract'>{html.escape(_contract_text)}</div>
      <div style='font-size:13px;color:#475569;margin-top:5px;'>Expiry {_expiry_text} · {int(_lot_qty) if _lot_qty > 0 else '—'} units per lot · {safe_float(_details_plan.get('pop'), 0):.1f}% model PoP · Quality {safe_float(_details_plan.get('score'), 0):.0f}/100</div></div>
      <div class='fo-plan-pop'>ENTRY ₹{_unit_entry:,.2f}</div>
    </div>
    <div class='fo-levels'>{_legs_html}
      <div class='fo-level'><span>{'DEFINED-RISK EXPOSURE' if _is_credit else 'NET DEBIT REQUIRED'}</span><b>₹{_estimated_margin:,.0f}</b><small>{'Maximum theoretical loss proxy' if _is_credit else 'Premium paid for the spread'} · 1 lot</small></div>
      <div class='fo-level'><span>MAX PROFIT · 1 LOT</span><b>₹{_max_profit_lot:,.0f}</b><small>Before costs</small></div>
      <div class='fo-level'><span>MAX LOSS · 1 LOT</span><b>₹{_max_loss_lot:,.0f}</b><small>Theoretical defined risk before costs</small></div>
    </div>
    """, unsafe_allow_html=True)

    # Estimate where the spread is NOW using the latest option-chain quotes.
    # Prefer executable closing-side bid/ask prices; use LTP only as a clearly
    # labelled fallback when one of the bid/ask quotes is unavailable.
    _current_value = np.nan
    _current_source = "Live bid/ask estimate"
    try:
        if _extra_legs:
            _current_value = 0.0
            for _leg in _extra_legs:
                _leg_row = nearest_row(chain, safe_float(_leg.get("strike"), np.nan))
                _leg_quote = safe_float(_leg_row.get(f"{_leg.get('side')} {'Ask' if _leg.get('action') == 'SELL' else 'Bid'}"), np.nan) if _leg_row is not None else np.nan
                if not np.isfinite(_leg_quote) or _leg_quote <= 0:
                    _current_value = np.nan
                    break
                _current_value += _leg_quote if _leg.get("action") == "SELL" else -_leg_quote
            if np.isfinite(_current_value):
                _current_value = max(_current_value, 0.0)
        else:
            _side_prefix = "CE" if _details_plan.get("side") == "CE" else "PE"
            _current_short_row = nearest_row(chain, safe_float(_details_plan.get("short_strike"), np.nan))
            _current_long_row = nearest_row(chain, safe_float(_details_plan.get("long_strike"), np.nan))
            if _current_short_row is not None and _current_long_row is not None:
                if _is_credit:
                    _close_short = safe_float(_current_short_row.get(f"{_side_prefix} Ask"), np.nan)
                    _close_long = safe_float(_current_long_row.get(f"{_side_prefix} Bid"), np.nan)
                    if np.isfinite(_close_short) and _close_short > 0 and np.isfinite(_close_long) and _close_long > 0:
                        _current_value = max(_close_short - _close_long, 0.0)
                else:
                    _close_long = safe_float(_current_long_row.get(f"{_side_prefix} Bid"), np.nan)
                    _close_short = safe_float(_current_short_row.get(f"{_side_prefix} Ask"), np.nan)
                    if np.isfinite(_close_long) and _close_long > 0 and np.isfinite(_close_short) and _close_short > 0:
                        _current_value = max(_close_long - _close_short, 0.0)
    except Exception:
        _current_value = np.nan
        _current_source = "Live value unavailable"

    _current_pnl_unit = ((_unit_entry - _current_value) if _is_credit else (_current_value - _unit_entry)) if np.isfinite(_current_value) and _unit_entry > 0 else np.nan
    _current_pnl_lot = _current_pnl_unit * _lot_qty if np.isfinite(_current_pnl_unit) and _lot_qty > 0 else np.nan
    _current_pnl_pct = (_current_pnl_unit / abs(_unit_entry) * 100) if np.isfinite(_current_pnl_unit) and _unit_entry > 0 else np.nan
    if np.isfinite(_current_value) and np.isfinite(_current_pnl_lot):
        _current_state = "IN PROFIT" if _current_pnl_lot > 0 else ("IN LOSS" if _current_pnl_lot < 0 else "AROUND ENTRY")
        _state_color = "#15803d" if _current_pnl_lot > 0 else ("#b42318" if _current_pnl_lot < 0 else "#475467")
        _current_pnl_label = f"₹{_current_pnl_lot:+,.0f} for 1 lot · {_current_pnl_pct:+.1f}% of entry premium"
        _current_value_label = fmt_price(_current_value)
    else:
        _current_state = "LIVE VALUE UNAVAILABLE"
        _state_color = "#475467"
        _current_pnl_label = "Refresh live data to estimate current profit/loss."
        _current_value_label = "—"
    st.markdown(f"""
    <div style="margin:12px 0;padding:14px 16px;border:2px solid {_state_color};border-radius:12px;background:#fff;">
      <div style="font-size:12px;font-weight:900;color:#667085;letter-spacing:.5px;">CURRENT SPREAD CHECK · ESTIMATED P/L</div>
      <div style="font-size:12px;color:#667085;margin-top:3px;">Assumes you entered at the entry value shown. If you have not placed the trade, the P/L below is hypothetical.</div>
      <div style="display:flex;flex-wrap:wrap;gap:20px;align-items:center;margin-top:7px;">
        <div><div style="font-size:12px;color:#667085;">Entry spread value</div><div style="font-size:21px;font-weight:900;color:#182230;">₹{_unit_entry:,.2f}</div></div>
        <div><div style="font-size:12px;color:#667085;">Current estimated close value</div><div style="font-size:21px;font-weight:900;color:#182230;">{_current_value_label}</div></div>
        <div><div style="font-size:12px;color:#667085;">Estimated status · 1 lot</div><div style="font-size:18px;font-weight:900;color:{_state_color};">{_current_state}</div><div style="font-size:13px;font-weight:800;color:{_state_color};">{_current_pnl_label}</div></div>
      </div>
      <div style="font-size:11px;color:#667085;margin-top:7px;">{_current_source}. Estimate before brokerage, taxes and slippage; refresh to update.</div>
    </div>
    """, unsafe_allow_html=True)

    _detail_rows = []
    for _label, _key, _meaning in [
        ("STOP LOSS", "sl", "Exit here to limit loss"),
        ("TARGET 1", "target1", "First profit-taking level"),
        ("TARGET 2", "target2", "Second profit-taking level"),
        ("TARGET 3", "target3", "Third profit-taking level"),
    ]:
        _level = safe_float(_details_plan.get(_key), np.nan)
        if np.isfinite(_level) and _unit_entry > 0:
            _pnl_unit = (_unit_entry - _level) if _is_credit else (_level - _unit_entry)
            _pnl_lot = _pnl_unit * _lot_qty if _lot_qty > 0 else np.nan
            _pnl_pct = _pnl_unit / abs(_unit_entry) * 100
            _result = f"₹{_pnl_lot:+,.0f}" if np.isfinite(_pnl_lot) else "—"
            _pct_label = f"({_pnl_pct:+.1f}% of entry premium)"
            _color = "#15803d" if _pnl_unit > 0 else ("#b42318" if _pnl_unit < 0 else "#475467")
            _result_html = f"<b style='color:{_color};'>{_result}</b><br><small style='color:{_color};'>{_pct_label}</small>"
        else:
            _result_html = "—"
        _detail_rows.append((_label, fmt_price(_level), _result_html, _meaning))
    _detail_table = "<table><thead><tr><th>WHEN THE SPREAD VALUE REACHES</th><th>SPREAD VALUE</th><th>ESTIMATED RESULT · 1 LOT</th><th>WHAT IT MEANS</th></tr></thead><tbody>"
    for _label, _level_label, _result_html, _meaning in _detail_rows:
        _detail_table += f"<tr><td><b>{_label}</b></td><td>{_level_label}</td><td>{_result_html}</td><td>{_meaning}</td></tr>"
    _detail_table += "</tbody></table>"
    st.markdown(_detail_table, unsafe_allow_html=True)
    st.caption("Stop-loss approach: credit spreads and four-leg credit strategies plan to exit around 1.5x the entry credit; debit spreads plan to exit after a 30% decline in entry debit. These are advisory price levels, not guaranteed fills or automatic exits. For a CREDIT spread, a lower spread value is usually better; for a DEBIT spread, a higher spread value is usually better. P/L excludes costs and slippage.")
    st.warning("Margin shown is an estimate from the spread's theoretical risk/debit, not a live Upstox/broker margin quote. Actual funds blocked can differ by broker, exchange rules, charges and execution prices. Confirm margin in the order preview and place both legs as one defined-risk spread; do not place the short leg alone.")
    st.info(_details_plan.get("exit", "Close both legs together if the stop-loss or invalidation condition is reached."))

# Optional visual support/resistance map. It uses the same values already calculated;
# it does not create or alter a trading signal.
st.markdown("<div class='fo-section'>OI SUPPORT / RESISTANCE MAP</div>", unsafe_allow_html=True)
st.markdown(f"""
<div class="fo-sr">
  <div class="fo-sr-side resistance"><span>RESISTANCE</span><b>{fmt_price(resistance)}</b><small>Call OI wall · {oi_wall_info.get('resistance_strength',0):.0f}% relative strength</small></div>
  <div class="fo-sr-mid"><span>CURRENT SPOT</span><div class="fo-current">{fmt_price(spot)}</div><span>VWAP {fmt_price(tf5.get('vwap'))}</span></div>
  <div class="fo-sr-side support"><span>SUPPORT</span><b>{fmt_price(support)}</b><small>Put OI wall · {oi_wall_info.get('support_strength',0):.0f}% relative strength</small></div>
</div>
""", unsafe_allow_html=True)

if decision != "NO TRADE" and best_plan:
    st.markdown("<div class='fo-section'>SELECTED TRADE PLAN</div>", unsafe_allow_html=True)
    selected_contract = f"BUY {best_plan.get('long_strike', best_plan['strike']):.0f} / SELL {best_plan.get('short_strike', best_plan['strike']):.0f} {'CE' if best_plan['side']=='CE' else 'PE'}"
    st.markdown(f"""
    <div class="fo-plan-head">
      <div><div class="fo-plan-action">SELECTED STRATEGY</div><div class="fo-plan-contract">{_display_strategy_name(decision)} · {selected_contract}</div></div>
      <div class="fo-plan-pop">PoP {safe_float(best_plan.get('pop')):.1f}%</div>
    </div>
    """, unsafe_allow_html=True)
    entry_value = safe_float(best_plan.get("entry"))

    is_sell = bool(best_plan.get("is_credit_spread", False))
    lot_qty = safe_float(lot_size)

    def change_from_entry(level_value):
        level_value = safe_float(level_value)
        if not np.isfinite(entry_value) or entry_value == 0 or not np.isfinite(level_value):
            return "—"
        # Show the trade P&L per option unit, so BUY and SELL strategies
        # are both represented from the trader's perspective.
        change_inr = entry_value - level_value if is_sell else level_value - entry_value
        change_pct = (change_inr / abs(entry_value)) * 100
        return f"₹{change_inr:+.2f} · {change_pct:+.2f}% from entry"

    def lot_pnl_from_entry(level_value):
        level_value = safe_float(level_value)
        if not np.isfinite(entry_value) or entry_value == 0 or not np.isfinite(level_value) or not np.isfinite(lot_qty) or lot_qty <= 0:
            return "—"
        change_inr_per_unit = entry_value - level_value if is_sell else level_value - entry_value
        lot_pnl = change_inr_per_unit * lot_qty
        return f"₹{lot_pnl:+,.0f} for 1 lot"

    level_items = [
        ("NET ENTRY", fmt_price(best_plan.get("entry")), "Net spread debit / credit", "entry", change_from_entry(best_plan.get("entry")), ""),
        ("STOP LOSS", fmt_price(best_plan.get("sl")), "Defined risk level", "sl", change_from_entry(best_plan.get("sl")), lot_pnl_from_entry(best_plan.get("sl"))),
        ("TARGET 1", fmt_price(best_plan.get("target1")), "First profit level", "t1", change_from_entry(best_plan.get("target1")), lot_pnl_from_entry(best_plan.get("target1"))),
        ("TARGET 2", fmt_price(best_plan.get("target2")), "Second profit level", "t2", change_from_entry(best_plan.get("target2")), lot_pnl_from_entry(best_plan.get("target2"))),
        ("TARGET 3", fmt_price(best_plan.get("target3")), "Third profit level", "t3", change_from_entry(best_plan.get("target3")), lot_pnl_from_entry(best_plan.get("target3"))),
        ("TARGET 4", fmt_price(best_plan.get("target4")), "Fourth profit level", "t4", change_from_entry(best_plan.get("target4")), lot_pnl_from_entry(best_plan.get("target4"))),
        ("DELTA / IV", f"{safe_float(best_plan.get('delta')):.2f} / {safe_float(best_plan.get('iv')):.1f}%", "Option characteristics", "greeks", "", ""),
    ]
    level_html = "<div class='fo-levels'>"
    for title, value, note, cls, pct_note, lot_note in level_items:
        pct_html = f"<small class='fo-level-pct'>{pct_note}</small>" if pct_note else ""
        lot_html = f"<small class='fo-level-lot'>{lot_note}</small>" if lot_note else ""
        level_html += f"<div class='fo-level {cls}'><span>{title}</span><b>{value}</b><small>{note}</small>{pct_html}{lot_html}</div>"
    level_html += "</div>"
    st.markdown(level_html, unsafe_allow_html=True)
    _sl_loss_unit = safe_float(best_plan.get("sl_loss_per_unit"), max(safe_float(best_plan.get("sl"))-entry_value, 0.0) if is_sell else max(entry_value-safe_float(best_plan.get("sl")), 0.0))
    _sl_loss_lot = safe_float(best_plan.get("sl_loss_lot"), _sl_loss_unit*lot_qty if lot_qty > 0 else np.nan)
    st.info(f"Defined-risk strategy · Width {fmt_price(best_plan.get('spread_width'))} · Estimated loss if SL is reached: {fmt_price(_sl_loss_unit)} per unit / {fmt_price(_sl_loss_lot)} per lot · Theoretical maximum loss if held to worst case: {fmt_price(best_plan.get('max_loss_per_unit'))} per unit / {fmt_price(best_plan.get('max_loss_lot'))} per lot · Maximum profit {fmt_price(best_plan.get('max_profit_per_unit'))} per unit / {fmt_price(best_plan.get('max_profit_lot'))} per lot. Actual loss can exceed the stop estimate due to gaps, slippage and charges; stops do not automatically close trades.")
    st.caption("Margin note: the amount above is a risk/debit estimate, NOT a live Upstox margin quote. Actual exchange/broker margin can differ materially; check Upstox margin calculator before any real order.")
    st.markdown(f"<div class='fo-exit'><div class='fo-exit-icon'>🚪</div><div><span>EXIT RULE</span><b>{best_plan.get('exit','Follow stop-loss and targets.')}</b></div></div>", unsafe_allow_html=True)
else:
    st.markdown("<div class='fo-exit' style='margin-top:10px;'><div class='fo-exit-icon'>⛔</div><div><span>NO TRADE</span><b>No defined-risk two-leg spread passed live-quote, quality, liquidity and risk gates. No executable entry, SL or target is displayed.</b></div></div>", unsafe_allow_html=True)

with st.expander("Why this decision?", expanded=False):
    why_lines=[]
    if decision != "NO TRADE" and best_plan:
        why_lines += [
            f"Selected {best_plan.get('action', decision)} with strategy PoP {best_plan['pop']:.1f}% and quality score {best_plan['score']:.0f}/100.",
            f"Timeframes: 5m {tf5['trend']} · 30m {tf30['trend']} · Daily {daily_tech['trend']}.",
            f"Market structure: Support {fmt_price(support)} · Resistance {fmt_price(resistance)} · VWAP {fmt_price(tf5.get('vwap'))} · Regime {regime}.",
        ]
    else:
        for action in ["CALL BUY","CALL SELL","PUT BUY","PUT SELL"]:
            plan=strategy_plans[action]
            if plan:
                reason=", ".join(plan.get("fail_reasons") or []) or "quality/confirmation gate not met"
                why_lines.append(f"{action}: {reason} · PoP {safe_float(plan.get('pop')):.1f}% · Score {safe_float(plan.get('score'),0):.0f}/100.")
    st.markdown("<div class='fo-why'>"+"".join(f"<div class='fo-why-line'>{x}</div>" for x in why_lines)+"</div>",unsafe_allow_html=True)

st.markdown("<div class='fo-section'>OPTION DETAILS</div>", unsafe_allow_html=True)
if decision != "NO TRADE" and best_plan:
    st.markdown(f"""
    <div class="fo-why"><div class="fo-why-line"><b>{best_plan.get('action', decision)}</b> · BUY {best_plan.get('long_strike', best_plan['strike']):.0f} / SELL {best_plan.get('short_strike', best_plan['strike']):.0f} {'CE' if best_plan['side']=='CE' else 'PE'} · PoP {best_plan['pop']:.1f}% · Delta {safe_float(best_plan['delta']):.2f} · IV {safe_float(best_plan['iv']):.1f}% · OI {fmt_num(best_plan['oi'])} · Volume {fmt_num(best_plan['volume'])}</div></div>
    """,unsafe_allow_html=True)
else:
    st.markdown("<div class='fo-why'><div class='fo-why-line' style='color:#98a2b3;text-align:center;'>No option is currently selected for execution.</div></div>",unsafe_allow_html=True)

st.markdown(f"""
<div class="fo-footer">Live Upstox snapshot · Expiry {selected_expiry} · Updated {now_ist.strftime('%d-%b-%Y %H:%M:%S IST')}<br>PoP is a model estimate from spread breakeven, option IV and expiry; it is not a guaranteed win probability or a measured win rate. Option selling can carry substantial risk.</div>
""",unsafe_allow_html=True)


# ============================================================
# PAPER TRADING — FORWARD TESTING WITH LIVE UPSTOX OPTION QUOTES
# ============================================================
st.markdown("<div class='fo-section'>PAPER TRADING & LIVE STRATEGY TRACKER</div>", unsafe_allow_html=True)
st.caption("Virtual trades only — no broker orders are placed. Open trades refresh automatically about every 60 seconds from Upstox bid/ask quotes for both spread legs. Trades remain open until you manually close them; historical option prices are not reconstructed.")

_paper_now = datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(timespec="seconds")
try:
    _paper_df = _load_paper_ledger()
    _paper_df, _paper_stops_tightened = _tighten_existing_open_credit_stops(_paper_df)
    if _paper_stops_tightened:
        # Persist tighter stop levels for existing open paper trades across restarts.
        _save_paper_ledger(_paper_df)
except Exception as _paper_load_error:
    st.error(f"Paper-trade ledger could not be loaded safely: {_paper_load_error}")
    st.warning("The app has not replaced your ledger with an empty list. Repair the local recovery file or storage configuration before continuing.")
    _paper_df = pd.DataFrame(columns=PAPER_COLUMNS)
    _paper_stops_tightened = False

_paper_storage_notice = st.session_state.get("_paper_storage_warning", "")
if _paper_storage_notice:
    st.warning("PAPER-TRADE STORAGE NOTICE: " + str(_paper_storage_notice))

if _paper_stops_tightened:
    st.warning("Risk update applied to existing open credit-spread paper trades: stop-loss levels were tightened to target about 25% of entry credit at the planned stop. Check the latest price against each updated stop. These are advisory levels; the app does not close trades automatically.")

if not _paper_supabase_config():
    st.warning("PERSISTENT STORAGE NOT CONFIGURED: paper trades are saved to a local recovery CSV only. On Streamlit Cloud, that file can disappear after a restart/redeploy. Configure Supabase for durable storage.")

# Live paper-trade quote refresh is isolated in the table fragment below.

# A card-level PASS can still fail the stricter final decision gates. Allow it to
# be forward-tested separately, clearly labelled experimental, without changing
# the actual live-trade decision or relaxing any execution gates.
_paper_pass_candidates = [
    (action, plan) for action, plan in all_strategy_plans.items()
    if plan and _engine_status(action, plan) == "PASS"
]
_paper_plan = None
_paper_experimental = False

_paper_has_supplemental_pass = any(action in supplemental_strategy_plans for action, _plan in _paper_pass_candidates)
if decision != "NO TRADE" and best_plan:
    if _paper_has_supplemental_pass:
        _paper_candidate_labels = {
            f"MAIN ENGINE · {best_plan.get('action', decision)} · PoP {safe_float(best_plan.get('pop'), 0):.1f}%": (decision, best_plan, False)
        }
        for _action, _plan in _paper_pass_candidates:
            _label = f"ADDITIONAL · {_plan.get('action', _action)} · PoP {safe_float(_plan.get('pop'), 0):.1f}% · Quality {safe_float(_plan.get('score'), 0):.0f}/100"
            _paper_candidate_labels[_label] = (_action, _plan, True)
        _paper_selected_label = st.selectbox("Choose a strategy to paper-test", options=list(_paper_candidate_labels.keys()), key="paper_pass_candidate_choice", help="The main engine's selection remains unchanged. Additional strategies are optional paper tests only.")
        _paper_selected_action, _paper_plan, _paper_experimental = _paper_candidate_labels[_paper_selected_label]
        if _paper_experimental:
            st.warning("ADDITIONAL STRATEGY PAPER TEST ONLY: selecting this strategy does not change the main engine's recommendation or make it an approved live trade.")
    else:
        _paper_plan = best_plan
    st.markdown(f"**Selected setup for paper trading:** {symbol} · {_paper_plan.get('action', decision)} · {selected_expiry} · Entry {fmt_price(_paper_plan.get('entry'))} · SL {fmt_price(_paper_plan.get('sl'))} · Target 1 {fmt_price(_paper_plan.get('target1'))}")
elif _paper_pass_candidates:
    _paper_candidate_labels = {
        f"{plan.get('action', action)} · PoP {safe_float(plan.get('pop'), 0):.1f}% · Quality {safe_float(plan.get('score'), 0):.0f}/100": (action, plan)
        for action, plan in _paper_pass_candidates
    }
    _paper_selected_label = st.selectbox(
        "Choose a PASS strategy to paper-test",
        options=list(_paper_candidate_labels.keys()),
        key="paper_pass_candidate_choice",
        help="These strategies pass the displayed strategy-specific checks, but are additional paper tests rather than the main engine's recommendation.",
    )
    _paper_selected_action, _paper_plan = _paper_candidate_labels[_paper_selected_label]
    _paper_experimental = True
    st.warning("ADDITIONAL STRATEGY PAPER TEST ONLY: the main engine's final decision is NO TRADE. Recording this strategy does not make it an approved live trade and does not change any live-trading safeguards.")
    st.markdown(f"**Selected test setup:** {symbol} · {_paper_plan.get('action', _paper_selected_action)} · {selected_expiry} · Entry {fmt_price(_paper_plan.get('entry'))} · SL {fmt_price(_paper_plan.get('sl'))} · Target 1 {fmt_price(_paper_plan.get('target1'))}")

if _paper_plan:
    with st.form("paper_trade_entry_form", clear_on_submit=False):
        _pc1, _pc2, _pc3 = st.columns(3)
        with _pc1:
            _paper_lots = st.number_input("Virtual lots", min_value=1, max_value=100, value=1, step=1, key="paper_lots_input")
        with _pc2:
            _paper_cost_per_lot = st.number_input("Estimated total costs per lot (₹)", min_value=0.0, max_value=10000.0, value=100.0, step=25.0, key="paper_cost_input", help="Enter your estimated round-trip brokerage, taxes and slippage per lot. Set to 0 to exclude costs.")
        with _pc3:
            st.markdown("**Virtual order**")
            st.caption("Uses the displayed spread levels and current live option-chain quotes. No real order is placed.")
        _paper_submit = st.form_submit_button("＋ Record as Paper Trade", type="primary", use_container_width=True)
    if _paper_submit:
        _entry = safe_float(_paper_plan.get("entry"))
        _sl = safe_float(_paper_plan.get("sl"))
        _t1 = safe_float(_paper_plan.get("target1"))
        _long_strike = safe_float(_paper_plan.get("long_strike"))
        _short_strike = safe_float(_paper_plan.get("short_strike"))
        _qty_per_lot = safe_float(lot_size)
        _valid_plan = all(np.isfinite(x) for x in (_entry, _sl, _t1, _long_strike, _short_strike, _qty_per_lot)) and _entry > 0 and _qty_per_lot > 0
        _duplicate = False
        if not _paper_df.empty:
            _duplicate = bool((
                (_paper_df["status"].astype(str) == "OPEN") &
                (_paper_df["symbol"].astype(str) == str(symbol)) &
                (_paper_df["expiry"].astype(str) == str(selected_expiry)) &
                (_paper_df["action"].astype(str) == str(_paper_plan.get("action"))) &
                (pd.to_numeric(_paper_df["long_strike"], errors="coerce") == _long_strike) &
                (pd.to_numeric(_paper_df["short_strike"], errors="coerce") == _short_strike)
            ).any())
        if not _valid_plan:
            st.error("This plan is missing valid spread values, so it cannot be paper-traded.")
        elif _duplicate:
            st.warning("An open paper trade already exists for this same spread. Review the open-trades table instead of recording a duplicate.")
        else:
            _is_credit = bool(_paper_plan.get("is_credit_spread", False))
            _new_trade = {
                "trade_id": uuid.uuid4().hex[:10].upper(), "opened_at": _paper_now,
                "symbol": str(symbol), "expiry": str(selected_expiry), "action": str(_paper_plan.get("action", decision)),
                "side": str(_paper_plan.get("side", "CE")), "is_credit_spread": _is_credit,
                "strategy_kind": str(_paper_plan.get("strategy_kind", _paper_plan.get("action", "VERTICAL SPREAD"))),
                "legs_json": json.dumps(_paper_plan.get("legs") or [], separators=(",", ":")),
                "long_strike": _long_strike, "short_strike": _short_strike,
                "entry_value": _entry, "stop_loss": _sl,
                "target1": _t1, "target2": safe_float(_paper_plan.get("target2")),
                "target3": safe_float(_paper_plan.get("target3")), "target4": safe_float(_paper_plan.get("target4")),
                "lot_size": int(_qty_per_lot), "lots": int(_paper_lots),
                "quantity": int(_qty_per_lot * int(_paper_lots)), "cost_per_lot": float(_paper_cost_per_lot),
                "status": "OPEN", "last_mark": _entry, "last_updated": _paper_now,
                "exit_price": np.nan, "exit_reason": "", "closed_at": "",
                "gross_pnl": 0.0, "net_pnl": -float(_paper_cost_per_lot) * int(_paper_lots),
                "model_pop": safe_float(_paper_plan.get("pop")), "quality_score": safe_float(_paper_plan.get("score")),
            }
            _paper_df = pd.concat([_paper_df, pd.DataFrame([_new_trade])], ignore_index=True)
            try:
                _save_mode = _save_paper_ledger(_paper_df)
                if _save_mode == "SUPABASE":
                    st.success(f"Paper trade {_new_trade['trade_id']} recorded and synced to persistent storage. No real order was placed.")
                else:
                    st.warning(f"Paper trade {_new_trade['trade_id']} was saved to the local recovery copy. Supabase sync is pending; this copy may not survive a Cloud restart/redeploy.")
                if _paper_experimental:
                    st.caption("This paper trade is marked EXPERIMENTAL because the final engine decision is NO TRADE.")
                st.rerun()
            except Exception as _paper_save_error:
                st.error(f"Could not save the paper trade: {_paper_save_error}")
elif not _paper_pass_candidates:
    st.info("No card-level PASS strategy is available to record right now. Analyze a live instrument and check the Engine Result again.")

# Refresh the ledger after a possible new trade or manual close. Do not hide
# storage errors as an empty ledger: doing so could mislead the user into thinking
# saved trades disappeared.
try:
    _paper_df = _load_paper_ledger()
except Exception as _paper_reload_error:
    st.error(f"Could not refresh the local recovery ledger: {_paper_reload_error}")
    st.info("The paper-trading table is temporarily unavailable; the app has not cleared or overwritten saved trades.")
    _paper_df = pd.DataFrame(columns=PAPER_COLUMNS)
_paper_storage_notice = st.session_state.get("_paper_storage_warning", "")
if _paper_storage_notice:
    st.warning("PAPER-TRADE STORAGE NOTICE: " + str(_paper_storage_notice))

if _paper_df.empty:
    st.info("No paper trades recorded yet. Analyze a live instrument and record an eligible setup to begin forward testing.")
else:
    _open_df = _paper_df[_paper_df["status"].astype(str) == "OPEN"].copy()
    _closed_df = _paper_df[_paper_df["status"].astype(str) == "CLOSED"].copy()
    _closed_net = pd.to_numeric(_closed_df.get("net_pnl", pd.Series(dtype=float)), errors="coerce").fillna(0).sum()
    _open_net = pd.to_numeric(_open_df.get("net_pnl", pd.Series(dtype=float)), errors="coerce").fillna(0).sum()
    _wins = int((pd.to_numeric(_closed_df.get("net_pnl", pd.Series(dtype=float)), errors="coerce") > 0).sum())
    _losses = int((pd.to_numeric(_closed_df.get("net_pnl", pd.Series(dtype=float)), errors="coerce") <= 0).sum())
    _m1, _m2, _m3, _m4 = st.columns(4)
    _m1.metric("OPEN PAPER TRADES", f"{len(_open_df)}")
    _m2.metric("CLOSED TRADES", f"{len(_closed_df)}")
    _m3.metric("CLOSED NET P/L", f"₹{_closed_net:,.0f}")
    _m4.metric("CLOSED WIN RATE", f"{(100*_wins/len(_closed_df)):.1f}%" if len(_closed_df) else "—", help="Based on closed paper trades after the estimated costs you entered; small samples are not statistically reliable.")
    if len(_open_df):
        @st.fragment(run_every=60)
        def _render_live_open_paper_trade_table():
            """Refresh only this fragment every 60 seconds, not the full app."""
            try:
                _live_paper_df = _load_paper_ledger()
            except Exception as _live_load_error:
                st.error(f"Could not refresh open paper trades from storage: {_live_load_error}")
                return

            _live_open_df = _live_paper_df[_live_paper_df["status"].astype(str) == "OPEN"].copy()
            _live_refresh_errors = []
            if len(_live_open_df):
                _live_now = datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(timespec="seconds")
                _live_paper_df, _live_updated, _live_refresh_errors = _refresh_all_open_paper_trades(
                    _live_paper_df, _live_now,
                    preferred_symbol=symbol,
                    preferred_expiry=selected_expiry,
                    preferred_chain=chain,
                )
                if _live_updated:
                    try:
                        _save_paper_ledger(_live_paper_df)
                    except Exception as _live_save_error:
                        st.warning(f"Prices were refreshed in this view but could not be saved to Supabase: {_live_save_error}")
                _live_open_df = _live_paper_df[_live_paper_df["status"].astype(str) == "OPEN"].copy()

            if not _live_open_df.empty:
                _breached_stop_rows = []
                for _, _risk_row in _live_open_df.iterrows():
                    _entry_risk = safe_float(_risk_row.get("entry_value"), np.nan)
                    _mark_risk = safe_float(_risk_row.get("last_mark"), np.nan)
                    _stop_risk = safe_float(_risk_row.get("stop_loss"), np.nan)
                    _is_credit_risk = str(_risk_row.get("is_credit_spread", "False")).lower() in ("true", "1", "yes")
                    if all(np.isfinite(x) for x in (_entry_risk, _mark_risk, _stop_risk)) and _entry_risk > 0:
                        if (_is_credit_risk and _mark_risk >= _stop_risk) or (not _is_credit_risk and _mark_risk <= _stop_risk):
                            _breached_stop_rows.append(f"{_risk_row.get('symbol', 'Trade')} · {_risk_row.get('action', 'Spread')}")
                if _breached_stop_rows:
                    st.warning("One or more open trades are already at/past their displayed stop based on the latest saved quote: " + "; ".join(_breached_stop_rows) + ". Review promptly and manually close if appropriate. This tracker does not automatically close trades.")

            st.markdown("**Open trades — simple view**")
            st.caption("Read each row from left to right: what you recorded → latest estimated value → estimated profit/loss → exit levels.")
            if _live_open_df.empty:
                st.info("There are currently no open paper trades.")
                return

            _simple_open = pd.DataFrame(index=_live_open_df.index)
            _simple_open["Trade"] = _live_open_df["symbol"].astype(str) + " · " + _live_open_df["action"].astype(str)
            _simple_open["Expiry"] = _live_open_df["expiry"].astype(str)
            _simple_open["Lots"] = pd.to_numeric(_live_open_df["lots"], errors="coerce").fillna(0).map(lambda x: f"{x:g}")
            _simple_open["Entry price"] = pd.to_numeric(_live_open_df["entry_value"], errors="coerce").map(lambda x: f"₹{x:.2f}" if pd.notna(x) else "—")
            _simple_open["Current price*"] = pd.to_numeric(_live_open_df["last_mark"], errors="coerce").map(lambda x: f"₹{x:.2f}" if pd.notna(x) else "—")
            _simple_open["Estimated P/L"] = pd.to_numeric(_live_open_df["net_pnl"], errors="coerce").map(lambda x: ("PROFIT · " if x > 0 else "LOSS · " if x < 0 else "BREAK-EVEN · ") + f"₹{abs(x):,.2f}" if pd.notna(x) else "—")
            _simple_open["Stop-loss price"] = pd.to_numeric(_live_open_df["stop_loss"], errors="coerce").map(lambda x: f"₹{x:.2f}" if pd.notna(x) else "—")
            _simple_open["Target 1 price"] = pd.to_numeric(_live_open_df["target1"], errors="coerce").map(lambda x: f"₹{x:.2f}" if pd.notna(x) else "—")
            _simple_open["Last updated"] = _live_open_df["last_updated"].astype(str).str.replace(r"[+-]\d{2}:\d{2}$", "", regex=True).str.replace("T", " ", regex=False).str.slice(0, 16)

            def _paper_pl_text_color(value):
                text = str(value).strip().upper()
                if text.startswith("PROFIT"):
                    return "color: #16803C; font-weight: 700;"
                if text.startswith("LOSS"):
                    return "color: #D92D20; font-weight: 700;"
                if text.startswith("BREAK-EVEN"):
                    return "color: #667085; font-weight: 700;"
                return "color: inherit;"

            # Each trade name behaves like a hyperlink, but selects only that trade's details.
            # Streamlit cannot send Python state changes from a plain HTML anchor, so use
            # link-styled buttons inside the table. The selected ID persists across reruns.
            _headers = ["Trade (click to view details)", "Expiry", "Lots", "Entry price", "Current price*", "Estimated P/L", "Stop-loss price", "Target 1 price", "Last updated"]
            _widths = [2.6, 1.0, 0.55, 0.9, 0.95, 1.25, 0.95, 0.9, 1.2]
            _head_cols = st.columns(_widths, gap="small")
            for _hc, _heading in zip(_head_cols, _headers):
                _hc.markdown(f"**{_heading}**")
            st.markdown("<hr style='margin:0.2rem 0 0.4rem 0;border-color:#98a2b3'>", unsafe_allow_html=True)
            st.markdown("""<style>
            div[data-testid="stButton"] button[kind="tertiary"] {
                color:#2563eb; text-decoration:underline; font-weight:700;
                padding:0; min-height:0; justify-content:flex-start;
                border:0; background:transparent;
            }
            div[data-testid="stButton"] button[kind="tertiary"] p {text-align:left;}
            </style>""", unsafe_allow_html=True)
            for _trade_idx, _trade_row in _live_open_df.iterrows():
                _tid = str(_trade_row.get("trade_id", ""))
                _trade_label = f"{_trade_row.get('symbol', '')} · {str(_trade_row.get('action', '')).replace('_', ' ')}"
                _pl = safe_float(_trade_row.get("net_pnl"), np.nan)
                if np.isfinite(_pl):
                    _pl_label = ("PROFIT · " if _pl > 0 else "LOSS · " if _pl < 0 else "BREAK-EVEN · ") + f"₹{abs(_pl):,.2f}"
                    _pl_color = "#16803C" if _pl > 0 else "#D92D20" if _pl < 0 else "#667085"
                else:
                    _pl_label, _pl_color = "—", "#667085"
                _row_cols = st.columns(_widths, gap="small")
                if _row_cols[0].button(_trade_label, key=f"paper_trade_select_{_tid}", type="tertiary", help="Click to show only this trade's details"):
                    st.session_state["selected_paper_trade_id"] = _tid
                _row_cols[1].markdown(str(_trade_row.get("expiry", "")))
                _row_cols[2].markdown(f"{safe_float(_trade_row.get('lots'), 0):g}")
                _entry_val = safe_float(_trade_row.get("entry_value"), np.nan)
                _mark_val = safe_float(_trade_row.get("last_mark"), np.nan)
                _sl_val = safe_float(_trade_row.get("stop_loss"), np.nan)
                _target_val = safe_float(_trade_row.get("target1"), np.nan)
                _row_cols[3].markdown(f"₹{_entry_val:.2f}" if np.isfinite(_entry_val) else "—")
                _row_cols[4].markdown(f"₹{_mark_val:.2f}" if np.isfinite(_mark_val) else "—")
                _row_cols[5].markdown(f"<span style='color:{_pl_color};font-weight:700'>{html.escape(_pl_label)}</span>", unsafe_allow_html=True)
                _row_cols[6].markdown(f"₹{_sl_val:.2f}" if np.isfinite(_sl_val) else "—")
                _row_cols[7].markdown(f"₹{_target_val:.2f}" if np.isfinite(_target_val) else "—")
                _row_cols[8].markdown(str(_trade_row.get("last_updated", "")).replace("T", " ")[:16])
                st.markdown("<hr style='margin:0.1rem 0;border-color:#e5e7eb'>", unsafe_allow_html=True)

            _selected_trade_id = str(st.session_state.get("selected_paper_trade_id", ""))
            _selected_matches = _live_open_df[_live_open_df["trade_id"].astype(str) == _selected_trade_id]
            if not _selected_matches.empty:
                _trade_row = _selected_matches.iloc[0]
                _tid = str(_trade_row.get("trade_id", ""))
                _symbol = html.escape(str(_trade_row.get("symbol", "")))
                _action = html.escape(str(_trade_row.get("action", "")).replace("_", " "))
                _side = html.escape(str(_trade_row.get("side", "CE")))
                _expiry = html.escape(str(_trade_row.get("expiry", "")))
                _long = safe_float(_trade_row.get("long_strike"), np.nan)
                _short = safe_float(_trade_row.get("short_strike"), np.nan)
                _is_credit = str(_trade_row.get("is_credit_spread", "False")).lower() in ("true", "1", "yes")
                _spread_kind = "CREDIT strategy (premium received at entry)" if _is_credit else "DEBIT strategy (premium paid at entry)"
                try:
                    _saved_legs_raw = str(_trade_row.get("legs_json", "") or "").strip()
                    _saved_legs = json.loads(_saved_legs_raw) if _saved_legs_raw and _saved_legs_raw not in ("nan", "None") else []
                    if not isinstance(_saved_legs, list): _saved_legs = []
                except Exception:
                    _saved_legs = []
                _entry = safe_float(_trade_row.get("entry_value"), np.nan)
                _mark = safe_float(_trade_row.get("last_mark"), np.nan)
                _pnl = safe_float(_trade_row.get("net_pnl"), np.nan)
                _pnl_color = "#16803C" if _pnl > 0 else "#D92D20" if _pnl < 0 else "#667085"
                _opened = html.escape(str(_trade_row.get("opened_at", "")).replace("T", " "))
                _updated = html.escape(str(_trade_row.get("last_updated", "")).replace("T", " "))
                _status = html.escape(str(_trade_row.get("status", "OPEN")))
                _pop = safe_float(_trade_row.get("model_pop"), np.nan)
                _quality = safe_float(_trade_row.get("quality_score"), np.nan)
                _lots = safe_float(_trade_row.get("lots"), 0)
                _lot_size = safe_float(_trade_row.get("lot_size"), 0)
                _qty = safe_float(_trade_row.get("quantity"), 0)
                _costs = safe_float(_trade_row.get("cost_per_lot"), 0) * _lots
                st.markdown("**Selected trade details**")
                _details = [
                    "<div style='padding:14px;margin:8px 0;border:1px solid #98a2b3;border-radius:10px'>",
                    f"<h4 style='margin:0 0 8px 0'>{_symbol} · {_action}</h4>",
                    f"<p><b>Trade ID:</b> {html.escape(_tid)} · <b>Status:</b> {_status} · <b>Expiry:</b> {_expiry}</p>",
                    f"<p><b>Strategy type:</b> {_spread_kind} · <b>Option type:</b> {_side}</p>",
                    "<p><b>Exact strategy legs</b></p><ul>",
                    ("".join(f"<li><b>{html.escape(str(leg.get('action','')))}</b> {html.escape(str(leg.get('side','')))} strike {safe_float(leg.get('strike'),0):g} — quoted entry ₹{safe_float(leg.get('entry_price'),0):.2f}</li>" for leg in _saved_legs) if _saved_legs else (f"<li><b>BUY</b> {_side} strike {_long:g} — long leg</li>" if np.isfinite(_long) else f"<li><b>BUY</b> {_side} long leg — strike unavailable in saved record</li>") + (f"<li><b>SELL</b> {_side} strike {_short:g} — short leg</li>" if np.isfinite(_short) else f"<li><b>SELL</b> {_side} short leg — strike unavailable in saved record</li>")),
                    "</ul>",
                    f"<p><b>Position size:</b> {_lots:g} lot(s) × {_lot_size:g} quantity per lot = {_qty:g} total quantity.</p>",
                    f"<p><b>Entry spread value:</b> {('₹'+format(_entry, '.2f')) if np.isfinite(_entry) else '—'} · <b>Latest estimated close value:</b> {('₹'+format(_mark, '.2f')) if np.isfinite(_mark) else '—'}</p>",
                    f"<p><b>Estimated net P/L:</b> <span style='color:{_pnl_color};font-weight:700'>{(('PROFIT · ' if _pnl > 0 else 'LOSS · ' if _pnl < 0 else 'BREAK-EVEN · ') + '₹' + format(abs(_pnl), ',.2f')) if np.isfinite(_pnl) else '—'}</span> · <b>Estimated costs entered:</b> ₹{_costs:,.2f}</p>",
                    f"<p><b>Stop-loss spread value:</b> {('₹'+format(safe_float(_trade_row.get('stop_loss'), np.nan), '.2f')) if np.isfinite(safe_float(_trade_row.get('stop_loss'), np.nan)) else '—'} · <b>Target 1:</b> {('₹'+format(safe_float(_trade_row.get('target1'), np.nan), '.2f')) if np.isfinite(safe_float(_trade_row.get('target1'), np.nan)) else '—'} · <b>Target 2:</b> {('₹'+format(safe_float(_trade_row.get('target2'), np.nan), '.2f')) if np.isfinite(safe_float(_trade_row.get('target2'), np.nan)) else '—'}</p>",
                    f"<p><b>Model-estimated PoP:</b> {_pop:.1f}%" if np.isfinite(_pop) else "<p><b>Model-estimated PoP:</b> —",
                    f" · <b>Quality score:</b> {_quality:.0f}/100</p>" if np.isfinite(_quality) else " · <b>Quality score:</b> —</p>",
                    f"<p><b>Recorded at:</b> {_opened} · <b>Last quote update:</b> {_updated}</p>",
                    "<p style='margin-bottom:0;color:#667085'>These are virtual paper-trade details only. Quotes and P/L are estimates; no broker order is placed, and stop-loss/target levels do not automatically close this trade.</p>",
                    "</div>",
                ]
                st.markdown("".join(_details), unsafe_allow_html=True)
            else:
                st.info("Click a trade name in the table above to view its details. Only the selected trade's details will appear here.")
            st.caption("*Current price is the latest recorded estimated cost to close the spread, not a guaranteed execution price. For credit spreads, lower is usually better; for debit spreads, higher is usually better. P/L is estimated after the costs entered in the app.")
            st.caption("This table alone refreshes about every 60 seconds while the app tab is open. Other app sections do not refresh on this timer. Quotes may be delayed or unavailable; a failed refresh keeps the last valid mark. Stop-loss/target touches between updates can be missed, and the app never closes a trade automatically.")
            for _live_refresh_error in _live_refresh_errors:
                st.caption(f"Refresh note: {_live_refresh_error}")

        _render_live_open_paper_trade_table()
        _closable = _open_df.copy()
        _close_options = {f"{r['trade_id']} · {r['symbol']} · {r['action']} · {r['expiry']}": str(r['trade_id']) for _, r in _closable.iterrows()}
        with st.form("paper_trade_manual_close_form"):
            _close_choice = st.selectbox("Manually close a paper trade", options=list(_close_options.keys()), key="paper_close_choice")
            _manual_close = st.form_submit_button("Close selected trade at its latest recorded mark")
        if _manual_close and _close_choice:
            _close_id = _close_options[_close_choice]
            _mask = (_paper_df["trade_id"].astype(str) == _close_id) & (_paper_df["status"].astype(str) == "OPEN")
            if _mask.any():
                _ix = _paper_df.index[_mask][0]
                _exit_mark = safe_float(_paper_df.at[_ix, "last_mark"])
                _entry_mark = safe_float(_paper_df.at[_ix, "entry_value"])
                _credit_flag = str(_paper_df.at[_ix, "is_credit_spread"]).lower() in ("true", "1", "yes")
                _qty = safe_float(_paper_df.at[_ix, "quantity"], 0)
                _costs = safe_float(_paper_df.at[_ix, "cost_per_lot"], 0) * safe_float(_paper_df.at[_ix, "lots"], 1)
                if np.isfinite(_exit_mark) and np.isfinite(_entry_mark):
                    _gross = ((_entry_mark-_exit_mark) if _credit_flag else (_exit_mark-_entry_mark)) * _qty
                    _paper_df.at[_ix, "status"] = "CLOSED"
                    _paper_df.at[_ix, "exit_price"] = _exit_mark
                    _paper_df.at[_ix, "exit_reason"] = "MANUAL CLOSE"
                    _paper_df.at[_ix, "closed_at"] = _paper_now
                    _paper_df.at[_ix, "gross_pnl"] = round(_gross, 2)
                    _paper_df.at[_ix, "net_pnl"] = round(_gross-_costs, 2)
                    _paper_df.at[_ix, "last_updated"] = _paper_now
                    try:
                        _save_paper_ledger(_paper_df)
                    except Exception as _paper_close_save_error:
                        st.error(f"The trade could not be saved as closed: {_paper_close_save_error}. It may still be OPEN in persistent storage; please retry after fixing storage.")
                    else:
                        st.success(f"Paper trade {_close_id} closed at its latest recorded mark. No real order was placed.")
                        st.rerun()
    if len(_closed_df):
        st.markdown("**Closed trade history**")
        _closed_cols = ["trade_id", "opened_at", "symbol", "expiry", "action", "lots", "entry_value", "exit_price", "exit_reason", "gross_pnl", "net_pnl", "closed_at"]
        _closed_display = _closed_df[_closed_cols].rename(columns={"trade_id":"ID", "opened_at":"Opened (IST)", "symbol":"Symbol", "expiry":"Expiry", "action":"Strategy", "lots":"Lots", "entry_value":"Entry spread value", "exit_price":"Exit spread value", "exit_reason":"Exit reason", "gross_pnl":"Gross P/L (₹)", "net_pnl":"Net P/L (₹)", "closed_at":"Closed (IST)"}).copy()
        # Keep closed history on the same non-canvas renderer for consistency.
        st.table(_closed_display)
    st.download_button("Download paper-trading ledger (CSV)", data=_paper_df.to_csv(index=False).encode("utf-8"), file_name="fo_pro_paper_trades.csv", mime="text/csv", use_container_width=True)
    st.warning("Paper-trading results are estimates, not audited returns. Quotes may be delayed/stale and spread fills may not be achievable. Trades stay OPEN until you manually close them. When Supabase is connected, the ledger is synced to persistent storage. During a Supabase outage, the app uses a local recovery copy and retries sync later; that local copy is not guaranteed to survive a Streamlit Cloud restart/redeployment.")

# ============================================================
# RESET RIGHT-SIDE ANALYZER SCROLL AFTER FULL RENDER
# ============================================================
if scroll_to_top_after_render:
    # Streamlit's main page can have more than one scroll surface.  In
    # particular, recent versions expose stMainBlockContainer separately
    # from stMain.  Reset the actual main/right-side scroll surfaces and
    # observe late React/Streamlit layout changes so the old position cannot
    # immediately come back after the rerun.
    scroll_js = r"""
    <script>
    (() => {
        const TOP_SELECTORS = [
            '[data-testid="stMainBlockContainer"]',
            '[data-testid="stMain"]',
            'section[data-testid="stMain"]',
            'section.main',
            'div.main',
            '.main'
        ];

        function getMainSurfaces() {
            const found = [];
            const seen = new Set();
            for (const selector of TOP_SELECTORS) {
                document.querySelectorAll(selector).forEach(el => {
                    if (!seen.has(el)) {
                        seen.add(el);
                        found.push(el);
                    }
                });
            }
            return found;
        }

        function resetElement(el) {
            if (!el) return;
            try {
                el.scrollTop = 0;
                el.scrollLeft = 0;
            } catch (_) {}
        }

        function resetScrollableChildren(root) {
            if (!root) return;
            const all = [root, ...root.querySelectorAll('*')];
            for (const el of all) {
                try {
                    const cs = getComputedStyle(el);
                    const scrollable =
                        el.scrollHeight > el.clientHeight + 1 &&
                        ['auto', 'scroll', 'overlay'].includes(cs.overflowY);
                    if (scrollable) resetElement(el);
                } catch (_) {}
            }
        }

        function resetRightPane() {
            try {
                const hero = document.querySelector('.fo-hero');
                const surfaces = getMainSurfaces();

                // Reset the browser/page scroll as well as Streamlit's main
                // content surfaces.
                resetElement(document.scrollingElement);
                resetElement(document.documentElement);
                resetElement(document.body);
                window.scrollTo(0, 0);

                surfaces.forEach(surface => {
                    resetElement(surface);
                    resetScrollableChildren(surface);
                });

                // Reset every scrollable ancestor of the analyzer hero.
                if (hero) {
                    let el = hero.parentElement;
                    while (el) {
                        try {
                            const cs = getComputedStyle(el);
                            if (el.scrollHeight > el.clientHeight + 1 ||
                                ['auto', 'scroll', 'overlay'].includes(cs.overflowY)) {
                                resetElement(el);
                            }
                        } catch (_) {}
                        el = el.parentElement;
                    }
                    hero.scrollIntoView({behavior: 'auto', block: 'start', inline: 'nearest'});
                }
            } catch (_) {}
        }

        // Run after the rerender and again after layout/paint settles.
        resetRightPane();
        [25, 75, 150, 300, 500, 800, 1200, 1800].forEach(ms => {
            setTimeout(resetRightPane, ms);
        });

        // Streamlit/React can append or resize blocks after the first paint.
        // Watch the main app briefly and re-apply the top position whenever
        // the analyzer DOM changes.
        const main = document.querySelector('[data-testid="stMain"]') ||
                     document.querySelector('section[data-testid="stMain"]') ||
                     document.querySelector('section.main');
        if (main && window.MutationObserver) {
            let last = Date.now();
            const observer = new MutationObserver(() => {
                const now = Date.now();
                if (now - last > 30) {
                    last = now;
                    resetRightPane();
                }
            });
            observer.observe(main, {childList: true, subtree: true, attributes: true});
            setTimeout(() => observer.disconnect(), 2500);
        }
    })();
    </script>
    """

    if hasattr(st, "html"):
        try:
            st.html(scroll_js, unsafe_allow_javascript=True)
        except TypeError:
            # Older Streamlit versions do not expose unsafe_allow_javascript.
            # Keep a harmless marker rather than breaking the application.
            st.markdown('<div id="fo-analysis-scroll-top"></div>', unsafe_allow_html=True)
    else:
        st.markdown('<div id="fo-analysis-scroll-top"></div>', unsafe_allow_html=True)
