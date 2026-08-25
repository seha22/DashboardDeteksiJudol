"""
Generate synthetic labelled samples for judol/hoaks detection.

Output: synthetic_samples.json  (100 records)
        synthetic_samples.csv

ALL data is entirely fabricated. No real people, URLs, or phone numbers.

Run:  python generate_synthetic_data.py
      python generate_synthetic_data.py --count 50 --seed 99
"""

import argparse
import csv
import json
import random
import sys
import os
from datetime import datetime, timedelta
from typing import Any

# ── Seeded RNG so output is reproducible ─────────────────────────────────────
DEFAULT_SEED = 42

# ── Synthetic building blocks ─────────────────────────────────────────────────

_JUDOL_OPENERS = [
    "Daftar sekarang di",
    "Gabung bersama ribuan member di",
    "Situs terpercaya",
    "Link resmi",
    "Agen terbaik 2024",
    "BOCORAN pola hari ini dari",
    "Info RTP live",
    "Maxwin guaranteed di",
    "Slot paling gacor ada di",
    "Withdraw instant cuma di",
]

_JUDOL_SITE_NAMES = [
    "SlotRajaMaxwin",
    "GacorBetOnline",
    "TogelJaya99",
    "JackpotSlot88",
    "ScatterHitamVIP",
    "BandarSlotPro",
    "CasinoOnlineTop",
    "PokerKingdomID",
    "SpinWinClub",
    "BetMasterID",
]

_JUDOL_CLOSERS = [
    "Bonus new member 100%! Minimal deposit 10rb.",
    "RTP 98% hari ini. Spin gratis untuk member baru!",
    "Withdraw 24 jam tanpa potongan. Daftar sekarang!",
    "Pola scatter hitam hari ini sudah bocor ke grup VIP.",
    "Jackpot maxwin menanti Anda. Jangan sampai ketinggalan!",
    "Freespin tanpa deposit khusus member baru. Klaim sekarang!",
    "Saldo langsung masuk ke rekening Anda dalam 5 menit.",
    "Referral teman dapat komisi 10% seumur hidup!",
    "Live casino 24 jam non-stop, dealer cantik siap melayani.",
    "Domino QQ & BandarQQ tersedia. Main kapan saja dimana saja.",
]

_JUDOL_KEYWORDS_INLINE = [
    "slot gacor", "togel online", "scatter hitam", "bocoran slot",
    "maxwin", "jackpot", "RTP tinggi", "pola slot", "situs judi",
    "casino online", "spin gratis", "freespin", "bandar togel",
    "taruhan bola", "agen slot", "poker online", "daftar slot",
    "withdraw cepat", "deposit minimal", "bonus new member",
]

_FAKE_DOMAINS = [
    "slotgacor99.xyz", "togeljaya88.net", "maxwinbet.online",
    "jackpotslot.site", "casinopro.live", "pokerkingid.info",
    "scattervip.xyz", "betmaster88.net", "spinwin99.online",
    "bandartogel.site",
]

_FAKE_WA_NUMBERS = [
    "+6281234500001", "+6282345600002", "+6283456700003",
    "+6284567800004", "+6285678900005", "+6281122334455",
    "+6289988776655", "+6281987654321", "+6282112233445",
    "+6283321122334",
]

_FAKE_TELE_LINKS = [
    "t.me/slotgacor_vip", "t.me/bocoran_maxwin", "t.me/togelonline88",
    "t.me/jackpot_slot99", "t.me/casinovip_id",
]

_FAKE_WA_GROUPS = [
    "chat.whatsapp.com/AbCdEfGhIjKlM",
    "chat.whatsapp.com/XyZaBcDeFgHiJ",
    "chat.whatsapp.com/Mn0PqRsTuVwXy",
]

# ── Hoaks building blocks ──────────────────────────────────────────────────────

_HOAKS_TOPICS = [
    ("Vaksin baru mengandung chip mikro yang bisa melacak warga",
     "segera sebarkan ke semua grup agar tidak terkena!"),
    ("Pemerintah menyembunyikan obat mujarab diabetes yang sudah terbukti",
     "dokter tidak mau kasih tahu karena takut kehilangan pasien"),
    ("BREAKING: Presiden mengundurkan diri tengah malam tadi",
     "info penting jangan sampai terlewat, forward ke semua kontak"),
    ("Uang gratis 5 juta dari pemerintah untuk semua warga, klaim sebelum habis",
     "klik link ini sebelum dihapus oleh pihak berwenang"),
    ("Subsidi langsung cair Rp3 juta, daftar sekarang sebelum kuota habis",
     "konfirmasi data anda sekarang sebelum 24 jam"),
    ("Sinyal 5G terbukti secara ilmiah menyebabkan kanker otak",
     "viral jangan diabaikan, sebarkan agar warga tahu"),
    ("Obat herbal ini sembuhkan kanker dalam 7 hari, satu-satunya cara alami",
     "dokter tidak mau kasih tahu karena persaingan bisnis farmasi"),
    ("Gempa besar 9.0 SR akan melanda Jakarta besok pagi menurut BMKG rahasia",
     "jangan sampai dihapus, segera sebarkan ke keluarga"),
    ("BRI membagikan saldo gratis Rp500.000 kepada semua nasabah hari ini",
     "klik link konfirmasi akun anda sekarang: bit.ly/bri-resmi-palsu"),
    ("Kabar mengejutkan: menteri kabinet mengundurkan diri massal",
     "breaking, pemerintah menyembunyikan fakta ini dari publik"),
    ("Menang undian berhadiah mobil, hadiah menunggu anda di kantor pusat",
     "hubungi kami segera untuk klaim hadiah sebelum kadaluarsa"),
    ("Akun anda akan diblokir dalam 24 jam jika tidak konfirmasi data",
     "kami butuh informasi anda untuk verifikasi ulang keamanan akun"),
]

_HOAKS_SOURCES = [
    "WhatsApp grup keluarga",
    "broadcast tidak dikenal",
    "pesan berantai",
    "akun anonim",
    "forward dari tetangga",
]

_HOAKS_FAKE_URLS = [
    "bit.ly/subsidi-langsung-2024",
    "bit.ly/vaksin-chip-fakta",
    "s.id/uanggratusbri",
    "tinyurl.com/klaim-hadiah-palsu",
    "bit.ly/bri-resmi-palsu",
    "s.id/menteri-mundur-fakta",
    "rb.gy/gempa-rahasia",
]

# ── Clean content building blocks ─────────────────────────────────────────────

_CLEAN_SAMPLES = [
    "Cuaca Jakarta hari ini cerah berawan. Indeks UV sedang, disarankan memakai tabir surya.",
    "Rapat koordinasi Komdigi membahas regulasi konten digital dijadwalkan pekan depan.",
    "Resep ayam bakar kecap: campurkan kecap manis, bawang putih, jahe, dan sedikit merica.",
    "Tim nasional Indonesia berhasil melaju ke babak final turnamen sepak bola Asia Tenggara.",
    "Kementerian Pendidikan meluncurkan program beasiswa untuk 10.000 mahasiswa berprestasi.",
    "Pasar saham Indonesia ditutup menguat 0.8% hari ini didorong sektor perbankan.",
    "Festival budaya tahunan di Yogyakarta akan digelar selama tiga hari mulai akhir pekan ini.",
    "Peneliti LIPI berhasil mengembangkan varietas padi tahan kekeringan baru.",
    "Jadwal kereta commuter line Jakarta diperpanjang hingga pukul 24.00 mulai bulan depan.",
    "Pengumuman pemenang lomba desain poster nasional akan disampaikan pada Rabu mendatang.",
    "Harga bahan pokok di pasar tradisional relatif stabil menjelang akhir bulan.",
    "Program vaksinasi lanjutan untuk lansia dibuka di seluruh puskesmas mulai Senin.",
    "Konferensi teknologi internasional akan dihadiri lebih dari 50 pembicara dari 20 negara.",
    "Laporan kualitas udara menunjukkan perbaikan signifikan di kawasan industri Bekasi.",
    "Perpustakaan nasional meluncurkan layanan pinjam buku digital gratis untuk pelajar.",
]

# ── Mixed content ─────────────────────────────────────────────────────────────

_MIXED_TEMPLATES = [
    # judol + hoaks in same message
    (
        "INFO PENTING!!! Pemerintah menyembunyikan situs slot gacor yang sudah terbukti "
        "menghasilkan. Daftar sekarang di {site} dan klaim bonus new member 100%! "
        "Segera sebarkan ke semua grup sebelum dihapus!",
        ["judol", "hoaks"],
    ),
    (
        "BREAKING: Menteri mundur! Sambil nunggu berita lengkapnya, coba maxwin di {site}. "
        "Scatter hitam sudah bocor hari ini. Hubungi {wa}",
        ["judol", "hoaks"],
    ),
    (
        "Hadiah menunggu anda! Menang undian dan dapatkan jackpot slot online di {site}. "
        "Klik link sebelum dihapus: {shorturl}. Withdraw cepat, deposit minimal 10rb.",
        ["judol", "hoaks"],
    ),
    (
        "Obat mujarab ini juga bisa beli dari hasil maxwin slot gacor {site}! "
        "RTP 98% hari ini. Dokter tidak mau kasih tahu tapi slot ini nyata kasih duit. {wa}",
        ["judol", "hoaks"],
    ),
]

# ── Timestamp helpers ─────────────────────────────────────────────────────────

def _random_ts(rng: random.Random) -> str:
    base = datetime(2024, 1, 1)
    delta = timedelta(
        days=rng.randint(0, 364),
        hours=rng.randint(0, 23),
        minutes=rng.randint(0, 59),
        seconds=rng.randint(0, 59),
    )
    return (base + delta).isoformat()


def _fake_url(rng: random.Random, domain: str | None = None) -> str:
    d = domain or rng.choice(_FAKE_DOMAINS)
    path = rng.choice(["daftar", "login", "promo", "bonus", "info", "join"])
    ref = "".join(rng.choices("abcdefghijklmnopqrstuvwxyz0123456789", k=6))
    return f"http://{d}/{path}?ref={ref}"


# ── Sample generators ─────────────────────────────────────────────────────────

def _gen_judol(rng: random.Random) -> dict[str, Any]:
    opener = rng.choice(_JUDOL_OPENERS)
    site = rng.choice(_JUDOL_SITE_NAMES)
    closer = rng.choice(_JUDOL_CLOSERS)
    kw1, kw2 = rng.sample(_JUDOL_KEYWORDS_INLINE, 2)

    # Randomly add contact method
    contact = ""
    ctype = rng.choice(["wa", "tg", "wa_group", "none"])
    if ctype == "wa":
        contact = f" Hubungi WA: {rng.choice(_FAKE_WA_NUMBERS)}"
    elif ctype == "tg":
        contact = f" Telegram: {rng.choice(_FAKE_TELE_LINKS)}"
    elif ctype == "wa_group":
        contact = f" Grup: {rng.choice(_FAKE_WA_GROUPS)}"

    url = _fake_url(rng)
    text = (
        f"{opener} {site}! {kw1.capitalize()} dan {kw2} terbaik 2024. "
        f"{closer}{contact} Link: {url}"
    )

    return {
        "text": text,
        "label": "judol",
        "label_detail": ["judol"],
        "source_type": "text",
        "fake_url": url,
        "fake_contact": contact.strip() if contact else None,
        "timestamp": _random_ts(rng),
        "notes": f"Synthetic judol sample — keywords: {kw1}, {kw2}",
    }


def _gen_hoaks(rng: random.Random) -> dict[str, Any]:
    topic, cta = rng.choice(_HOAKS_TOPICS)
    source = rng.choice(_HOAKS_SOURCES)
    fake_url = rng.choice(_HOAKS_FAKE_URLS)

    # Vary urgency level
    urgency = rng.choice([
        "SEGERA SEBARKAN!!!",
        "Jangan sampai dihapus.",
        "Forward ke semua grup sekarang!",
        "Info penting, viral jangan diabaikan.",
        "",
    ])

    text = f"{topic}. {cta}. (Diterima via {source}) {urgency} {fake_url}".strip()

    return {
        "text": text,
        "label": "hoaks",
        "label_detail": ["hoaks"],
        "source_type": "text",
        "fake_url": f"https://{fake_url}" if not fake_url.startswith("http") else fake_url,
        "fake_contact": None,
        "timestamp": _random_ts(rng),
        "notes": "Synthetic hoaks sample — fabricated news / phishing claim",
    }


def _gen_clean(rng: random.Random) -> dict[str, Any]:
    text = rng.choice(_CLEAN_SAMPLES)
    # Add harmless variation so samples aren't identical
    suffixes = [
        " Informasi lebih lanjut tersedia di situs resmi.",
        " Masyarakat diimbau untuk tetap waspada.",
        " Demikian informasi yang dapat kami sampaikan.",
        " Pantau terus perkembangan berikutnya.",
        "",
    ]
    text += rng.choice(suffixes)

    fake_news_url = (
        f"https://berita-palsu-{rng.randint(1,99)}.example.com/"
        f"artikel/{rng.randint(1000,9999)}"
    )

    return {
        "text": text.strip(),
        "label": "clean",
        "label_detail": ["clean"],
        "source_type": "text",
        "fake_url": fake_news_url,
        "fake_contact": None,
        "timestamp": _random_ts(rng),
        "notes": "Synthetic clean sample — no gambling or hoaks signals",
    }


def _gen_mixed(rng: random.Random) -> dict[str, Any]:
    template, labels = rng.choice(_MIXED_TEMPLATES)
    site = rng.choice(_JUDOL_SITE_NAMES)
    wa = rng.choice(_FAKE_WA_NUMBERS)
    shorturl = rng.choice(_HOAKS_FAKE_URLS)
    domain = rng.choice(_FAKE_DOMAINS)

    text = template.format(site=site, wa=wa, shorturl=shorturl, domain=domain)

    return {
        "text": text,
        "label": "mixed",
        "label_detail": labels,
        "source_type": "text",
        "fake_url": _fake_url(rng, domain),
        "fake_contact": wa,
        "timestamp": _random_ts(rng),
        "notes": "Synthetic mixed sample — both judol and hoaks signals present",
    }


def _gen_url_judol(rng: random.Random) -> dict[str, Any]:
    """URL-type input that points to a fake gambling domain."""
    domain = rng.choice(_FAKE_DOMAINS)
    path = rng.choice(["daftar", "login", "promo", "scatter-hitam", "bocoran-slot"])
    ref = "".join(rng.choices("abcdefghijklmnopqrstuvwxyz0123456789", k=8))
    url = f"http://{domain}/{path}?ref={ref}"

    return {
        "text": url,
        "label": "judol",
        "label_detail": ["judol"],
        "source_type": "url",
        "fake_url": url,
        "fake_contact": None,
        "timestamp": _random_ts(rng),
        "notes": "Synthetic URL judol sample — gambling domain pattern",
    }


def _gen_url_hoaks(rng: random.Random) -> dict[str, Any]:
    """URL-type input that is a fake shortener link for hoaks."""
    shorturl = rng.choice(_HOAKS_FAKE_URLS)
    full = f"https://{shorturl}" if not shorturl.startswith("http") else shorturl

    return {
        "text": full,
        "label": "hoaks",
        "label_detail": ["hoaks"],
        "source_type": "url",
        "fake_url": full,
        "fake_contact": None,
        "timestamp": _random_ts(rng),
        "notes": "Synthetic URL hoaks sample — URL shortener used for phishing/hoaks",
    }


# ── Distribution ──────────────────────────────────────────────────────────────
# Each entry: (generator_fn, proportion_weight)
_GENERATORS = [
    (_gen_judol,     35),   # 35% judol text
    (_gen_hoaks,     25),   # 25% hoaks text
    (_gen_clean,     20),   # 20% clean
    (_gen_mixed,     10),   # 10% mixed
    (_gen_url_judol,  7),   # 7%  judol URL
    (_gen_url_hoaks,  3),   # 3%  hoaks URL
]


def generate(count: int = 100, seed: int = DEFAULT_SEED) -> list[dict[str, Any]]:
    rng = random.Random(seed)

    fns, weights = zip(*_GENERATORS)
    chosen_fns = rng.choices(fns, weights=weights, k=count)

    samples = []
    for i, fn in enumerate(chosen_fns):
        sample = fn(rng)
        sample["id"] = i + 1
        # Re-order keys for readability
        ordered = {
            "id":           sample["id"],
            "label":        sample["label"],
            "label_detail": sample["label_detail"],
            "source_type":  sample["source_type"],
            "text":         sample["text"],
            "fake_url":     sample["fake_url"],
            "fake_contact": sample["fake_contact"],
            "timestamp":    sample["timestamp"],
            "notes":        sample["notes"],
        }
        samples.append(ordered)

    return samples


def write_json(samples: list[dict], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(samples, f, ensure_ascii=False, indent=2)
    print(f"  [+] JSON -> {path}  ({len(samples)} records)")


def write_csv(samples: list[dict], path: str) -> None:
    if not samples:
        return
    # Flatten label_detail list to string for CSV
    rows = []
    for s in samples:
        row = dict(s)
        row["label_detail"] = "|".join(row["label_detail"])
        rows.append(row)

    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"  [+] CSV  -> {path}  ({len(rows)} records)")


def print_summary(samples: list[dict]) -> None:
    from collections import Counter
    counts = Counter(s["label"] for s in samples)
    url_counts = Counter(s["source_type"] for s in samples)
    print("\n  Distribution:")
    for label, n in sorted(counts.items()):
        pct = n / len(samples) * 100
        bar = "#" * int(pct / 2)
        print(f"    {label:8s}  {n:3d}  ({pct:4.1f}%)  {bar}")
    print(f"\n  Input type — text: {url_counts['text']}  url: {url_counts['url']}")


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate synthetic judol/hoaks labelled dataset"
    )
    parser.add_argument("--count", type=int, default=100,
                        help="Number of samples to generate (default: 100)")
    parser.add_argument("--seed",  type=int, default=DEFAULT_SEED,
                        help="Random seed for reproducibility (default: 42)")
    parser.add_argument("--out-dir", default=".",
                        help="Output directory (default: current dir)")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    json_path = os.path.join(args.out_dir, "synthetic_samples.json")
    csv_path  = os.path.join(args.out_dir, "synthetic_samples.csv")

    print(f"\nGenerating {args.count} synthetic samples (seed={args.seed})...")
    samples = generate(count=args.count, seed=args.seed)

    write_json(samples, json_path)
    write_csv(samples, csv_path)
    print_summary(samples)

    print("\nDone. Semua data bersifat sintetis — tidak ada data nyata.")
    print("Gunakan untuk testing / demo engine deteksi saja.")


if __name__ == "__main__":
    main()
