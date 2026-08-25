"""
Keyword seed list for judol (judi online) and hoaks detection.

Each keyword / phrase is lowercase. The engine lowercases input before matching.
This list is intentionally synthetic / representative — not exhaustive.
"""

# ── JUDOL keywords ────────────────────────────────────────────────────────────
# Weighted: higher weight = stronger indicator
JUDOL_KEYWORDS: list[dict] = [
    # High-weight — unambiguous gambling terms
    {"keyword": "slot gacor",         "weight": 35, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "togel online",        "weight": 35, "category": "judol", "sub_category": "judol:togel"},
    {"keyword": "bandar togel",        "weight": 35, "category": "judol", "sub_category": "judol:togel"},
    {"keyword": "agen slot",           "weight": 30, "category": "judol", "sub_category": "judol:afiliasi"},
    {"keyword": "daftar slot",         "weight": 30, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "link slot",           "weight": 30, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "situs judi",          "weight": 35, "category": "judol", "sub_category": "judol:domain"},
    {"keyword": "casino online",       "weight": 35, "category": "judol", "sub_category": "judol:kasino"},
    {"keyword": "poker online",        "weight": 30, "category": "judol", "sub_category": "judol:kasino"},
    {"keyword": "taruhan bola",        "weight": 30, "category": "judol", "sub_category": "judol:sportsbook"},
    {"keyword": "judi online",         "weight": 40, "category": "judol", "sub_category": "judol:umum"},
    {"keyword": "deposit minimal",     "weight": 20, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "withdraw cepat",      "weight": 20, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "rtp tinggi",          "weight": 25, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "rtp live",            "weight": 20, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "jackpot besar",       "weight": 25, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "jackpot maxwin",      "weight": 30, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "maxwin slot",         "weight": 30, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "scatter hitam",       "weight": 30, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "pola slot",           "weight": 20, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "bocoran slot",        "weight": 30, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "pragmatic play",      "weight": 15, "category": "judol", "sub_category": "judol:provider"},
    {"keyword": "pg soft",             "weight": 15, "category": "judol", "sub_category": "judol:provider"},
    {"keyword": "bet gratis",          "weight": 20, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "bonus new member",    "weight": 20, "category": "judol", "sub_category": "judol:afiliasi"},
    {"keyword": "referral slot",       "weight": 20, "category": "judol", "sub_category": "judol:afiliasi"},
    {"keyword": "livecasino",          "weight": 30, "category": "judol", "sub_category": "judol:kasino"},
    {"keyword": "sportsbook",          "weight": 20, "category": "judol", "sub_category": "judol:sportsbook"},
    {"keyword": "domino qq",           "weight": 25, "category": "judol", "sub_category": "judol:kasino"},
    {"keyword": "bandarqq",            "weight": 30, "category": "judol", "sub_category": "judol:kasino"},
    {"keyword": "baccarat online",     "weight": 30, "category": "judol", "sub_category": "judol:kasino"},
    {"keyword": "spin gratis",         "weight": 20, "category": "judol", "sub_category": "judol:promosi"},
    {"keyword": "freespin",            "weight": 15, "category": "judol", "sub_category": "judol:promosi"},
]

# ── HOAKS keywords / phrases ──────────────────────────────────────────────────
HOAKS_KEYWORDS: list[dict] = [
    {"keyword": "terbukti secara ilmiah",     "weight": 20, "category": "hoaks", "sub_category": "hoaks:kesehatan"},
    {"keyword": "dokter tidak mau kasih tahu","weight": 25, "category": "hoaks", "sub_category": "hoaks:kesehatan"},
    {"keyword": "segera sebarkan",             "weight": 30, "category": "hoaks", "sub_category": "hoaks:viral"},
    {"keyword": "jangan sampai dihapus",       "weight": 30, "category": "hoaks", "sub_category": "hoaks:viral"},
    {"keyword": "viral jangan diabaikan",      "weight": 25, "category": "hoaks", "sub_category": "hoaks:viral"},
    {"keyword": "pemerintah menyembunyikan",   "weight": 30, "category": "hoaks", "sub_category": "hoaks:politik"},
    {"keyword": "obat mujarab",                "weight": 20, "category": "hoaks", "sub_category": "hoaks:kesehatan"},
    {"keyword": "satu-satunya cara",           "weight": 15, "category": "hoaks", "sub_category": "hoaks:kesehatan"},
    {"keyword": "sembuh dalam waktu",          "weight": 15, "category": "hoaks", "sub_category": "hoaks:kesehatan"},
    {"keyword": "info penting jangan sampai terlewat", "weight": 20, "category": "hoaks", "sub_category": "hoaks:viral"},
    {"keyword": "forward ke semua grup",       "weight": 30, "category": "hoaks", "sub_category": "hoaks:viral"},
    {"keyword": "breaking: ",                  "weight": 15, "category": "hoaks", "sub_category": "hoaks:politik"},
    {"keyword": "kabar mengejutkan",           "weight": 15, "category": "hoaks", "sub_category": "hoaks:politik"},
    {"keyword": "presiden mengundurkan diri",  "weight": 25, "category": "hoaks", "sub_category": "hoaks:politik"},
    {"keyword": "uang gratis pemerintah",      "weight": 35, "category": "hoaks", "sub_category": "hoaks:phishing"},
    {"keyword": "subsidi langsung cair",       "weight": 20, "category": "hoaks", "sub_category": "hoaks:phishing"},
    {"keyword": "klik link ini sebelum dihapus", "weight": 35, "category": "hoaks", "sub_category": "hoaks:phishing"},
    {"keyword": "akun anda akan diblokir",     "weight": 25, "category": "hoaks", "sub_category": "hoaks:phishing"},
    {"keyword": "konfirmasi data anda",        "weight": 20, "category": "hoaks", "sub_category": "hoaks:phishing"},
    {"keyword": "kami butuh informasi anda",   "weight": 20, "category": "hoaks", "sub_category": "hoaks:phishing"},
    {"keyword": "menang undian",               "weight": 30, "category": "hoaks", "sub_category": "hoaks:phishing"},
    {"keyword": "hadiah menunggu anda",        "weight": 25, "category": "hoaks", "sub_category": "hoaks:phishing"},
]
