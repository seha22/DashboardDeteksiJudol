"""
Regex patterns for structural signal detection.

Each pattern is compiled once at module load and carries an explicit weight.
All patterns documented with their rationale.
"""

import re
from typing import NamedTuple


class Pattern(NamedTuple):
    name: str
    regex: re.Pattern
    weight: int
    category: str  # judol | hoaks | structural
    description: str
    sub_category: str = ""  # optional, e.g. "structural:shortener", "hoaks:phishing"


PATTERNS: list[Pattern] = [
    # ── Phone numbers (Indonesia) ──────────────────────────────────────────
    Pattern(
        name="phone_id",
        regex=re.compile(r"(\+62|62|0)[- ]?8[0-9]{2}[- ]?[0-9]{3,4}[- ]?[0-9]{3,4}"),
        weight=15,
        category="structural",
        description="Nomor HP Indonesia — umum digunakan untuk promosi judol/hoaks",
        sub_category="structural:kontak",
    ),
    # ── URL shorteners ─────────────────────────────────────────────────────
    Pattern(
        name="url_shortener",
        regex=re.compile(
            r"https?://(bit\.ly|tinyurl\.com|s\.id|rb\.gy|t\.co|cutt\.ly|shorte\.st)/\S+",
            re.IGNORECASE,
        ),
        weight=20,
        category="structural",
        description="URL shortener — menyembunyikan tujuan sebenarnya",
        sub_category="structural:url_shortener",
    ),
    # ── Gambling domain patterns ───────────────────────────────────────────
    Pattern(
        name="domain_judol",
        regex=re.compile(
            r"https?://\S*(slot|togel|casino|poker|bet|judi|gaming|spin|jackpot)\S*\.(com|net|info|xyz|online|site|live)",
            re.IGNORECASE,
        ),
        weight=40,
        category="judol",
        description="Domain yang mengandung kata kunci judol",
        sub_category="judol:domain",
    ),
    # ── Urgency / fear trigger phrases ────────────────────────────────────
    Pattern(
        name="urgency_phrase",
        regex=re.compile(
            r"(segera|buruan|jangan sampai|terbatas|hari ini saja|expired|kadaluarsa|limited\s+time)",
            re.IGNORECASE,
        ),
        weight=15,
        category="structural",
        description="Frasa urgensi — teknik manipulasi umum",
        sub_category="structural:urgensi",
    ),
    # ── ALL CAPS excessive ─────────────────────────────────────────────────
    Pattern(
        name="excessive_caps",
        regex=re.compile(r"\b[A-Z]{5,}\b"),
        weight=10,
        category="structural",
        description="Teks capslock berlebihan — indikator promosi agresif",
        sub_category="structural:gaya_agresif",
    ),
    # ── Excessive exclamation marks ───────────────────────────────────────
    Pattern(
        name="excessive_exclamation",
        regex=re.compile(r"!{3,}"),
        weight=10,
        category="structural",
        description="Tanda seru berlebihan — indikator promosi agresif",
        sub_category="structural:gaya_agresif",
    ),
    # ── Whatsapp / Telegram group invitation links ─────────────────────────
    Pattern(
        name="wa_group_invite",
        regex=re.compile(r"chat\.whatsapp\.com/[A-Za-z0-9]+", re.IGNORECASE),
        weight=15,
        category="structural",
        description="Link undangan grup WhatsApp — sering digunakan menyebarkan judol/hoaks",
        sub_category="structural:media_sosial",
    ),
    Pattern(
        name="tg_invite",
        regex=re.compile(r"t\.me/[A-Za-z0-9_+]+", re.IGNORECASE),
        weight=10,
        category="structural",
        description="Link Telegram — channel/grup tidak terverifikasi",
        sub_category="structural:media_sosial",
    ),
    # ── Suspicious referral / affiliate links ─────────────────────────────
    Pattern(
        name="referral_link",
        regex=re.compile(r"ref(=|%3D)[A-Za-z0-9_-]+", re.IGNORECASE),
        weight=15,
        category="judol",
        description="Parameter referral — umum pada situs judi afiliasi",
        sub_category="judol:afiliasi",
    ),
    # ── Fake government / bank impersonation ──────────────────────────────
    Pattern(
        name="gov_impersonation",
        regex=re.compile(
            r"(bri|bni|mandiri|bca|kominfo|komdigi|kemenkeu|kemenkes)\s*-\s*(resmi|official|bantuan|subsidi)",
            re.IGNORECASE,
        ),
        weight=30,
        category="hoaks",
        description="Pola impersonasi lembaga pemerintah/bank",
        sub_category="hoaks:phishing",
    ),
]
