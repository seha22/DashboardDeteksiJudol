"""
Seed script — creates synthetic users and synthetic scan results for demo purposes.

Run:  python seed.py
"""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from sqlmodel import Session, select
from database import create_db_and_tables, engine
from auth.utils import hash_password
from models.user import User
from models.scan import ScanResult
from models.audit import AuditLog


# ── Synthetic users ───────────────────────────────────────────────────────────
SEED_USERS = [
    {"username": "admin_komdigi",    "password": "Admin@1234!",  "role": "admin"},
    {"username": "operator_satu",    "password": "Operator@1!",  "role": "operator"},
    {"username": "operator_dua",     "password": "Operator@2!",  "role": "operator"},
    {"username": "auditor_satu",     "password": "Auditor@1!",   "role": "auditor"},
]

# ── Synthetic scan data (representative, no real PII) ─────────────────────────
SEED_SCANS = [
    {
        "input_type": "text",
        "raw_input": "Daftar sekarang di agen slot gacor terpercaya! Bonus new member 100% deposit minimal 10rb. Withdraw cepat. Link: bit.ly/SLOTGACOR999",
        "classification": "judol",
        "risk_score": 92,
        "signals": json.dumps([
            {"rule_name": "keyword_judol:slot gacor",    "matched_text": "slot gacor",    "weight": 35, "category": "judol"},
            {"rule_name": "keyword_judol:agen slot",     "matched_text": "agen slot",     "weight": 30, "category": "judol"},
            {"rule_name": "keyword_judol:bonus new member","matched_text": "bonus new member","weight": 20,"category": "judol"},
            {"rule_name": "keyword_judol:deposit minimal","matched_text": "deposit minimal","weight": 20,"category": "judol"},
            {"rule_name": "keyword_judol:withdraw cepat","matched_text": "withdraw cepat","weight": 20, "category": "judol"},
            {"rule_name": "pattern:url_shortener",       "matched_text": "bit.ly/SLOTGACOR999","weight": 20,"category": "structural"},
        ]),
        "scan_mode": "string_only",
        "scanned_by": 2,
    },
    {
        "input_type": "text",
        "raw_input": "INFO PENTING!!! Pemerintah menyembunyikan obat mujarab COVID. Dokter tidak mau kasih tahu. Segera sebarkan ke semua grup WhatsApp kamu!",
        "classification": "hoaks",
        "risk_score": 85,
        "signals": json.dumps([
            {"rule_name": "keyword_hoaks:pemerintah menyembunyikan","matched_text": "pemerintah menyembunyikan","weight": 30,"category": "hoaks"},
            {"rule_name": "keyword_hoaks:obat mujarab",             "matched_text": "obat mujarab",            "weight": 20,"category": "hoaks"},
            {"rule_name": "keyword_hoaks:dokter tidak mau kasih tahu","matched_text": "dokter tidak mau kasih tahu","weight": 25,"category": "hoaks"},
            {"rule_name": "keyword_hoaks:segera sebarkan",          "matched_text": "segera sebarkan",         "weight": 30,"category": "hoaks"},
            {"rule_name": "pattern:excessive_exclamation",          "matched_text": "!!!",                     "weight": 10,"category": "structural"},
        ]),
        "scan_mode": "string_only",
        "scanned_by": 2,
    },
    {
        "input_type": "url",
        "raw_input": "http://slotgacor-maxwin-terpercaya.xyz/daftar?ref=abc123",
        "classification": "judol",
        "risk_score": 100,
        "signals": json.dumps([
            {"rule_name": "url:domain_judol_token",      "matched_text": "slot",          "weight": 35, "category": "judol"},
            {"rule_name": "url_pattern:domain_judol",    "matched_text": "http://slotgacor-maxwin-terpercaya.xyz","weight": 40,"category": "judol"},
            {"rule_name": "url_pattern:referral_link",   "matched_text": "ref=abc123",    "weight": 15, "category": "judol"},
        ]),
        "scan_mode": "string_only",
        "scanned_by": 2,
    },
    {
        "input_type": "text",
        "raw_input": "Halo, hari ini cuaca Jakarta cerah berawan. Indeks UV sedang, disarankan memakai tabir surya jika beraktivitas di luar.",
        "classification": "clean",
        "risk_score": 0,
        "signals": json.dumps([]),
        "scan_mode": "string_only",
        "scanned_by": 3,
    },
    {
        "input_type": "text",
        "raw_input": "BREAKING: Presiden mengundurkan diri! Uang gratis pemerintah 5 juta untuk semua warga. Klik link ini sebelum dihapus: t.me/beritaviral123",
        "classification": "hoaks",
        "risk_score": 100,
        "signals": json.dumps([
            {"rule_name": "keyword_hoaks:presiden mengundurkan diri", "matched_text": "presiden mengundurkan diri","weight": 25,"category": "hoaks"},
            {"rule_name": "keyword_hoaks:uang gratis pemerintah",     "matched_text": "uang gratis pemerintah",    "weight": 35,"category": "hoaks"},
            {"rule_name": "keyword_hoaks:klik link ini sebelum dihapus","matched_text": "klik link ini sebelum dihapus","weight": 35,"category": "hoaks"},
            {"rule_name": "pattern:tg_invite",                         "matched_text": "t.me/beritaviral123",        "weight": 10,"category": "structural"},
            {"rule_name": "keyword_hoaks:breaking: ",                  "matched_text": "breaking: ",                 "weight": 15,"category": "hoaks"},
        ]),
        "scan_mode": "string_only",
        "scanned_by": 2,
    },
    {
        "input_type": "text",
        "raw_input": "Jackpot maxwin scatter hitam bocoran slot hari ini! Pola slot jitu RTP live 98%! Gabung grup VIP kami di chat.whatsapp.com/AbCdEfGhIjK +628123456789",
        "classification": "judol",
        "risk_score": 100,
        "signals": json.dumps([
            {"rule_name": "keyword_judol:jackpot maxwin",  "matched_text": "jackpot maxwin",  "weight": 30, "category": "judol"},
            {"rule_name": "keyword_judol:scatter hitam",   "matched_text": "scatter hitam",   "weight": 30, "category": "judol"},
            {"rule_name": "keyword_judol:bocoran slot",    "matched_text": "bocoran slot",    "weight": 30, "category": "judol"},
            {"rule_name": "keyword_judol:pola slot",       "matched_text": "pola slot",       "weight": 20, "category": "judol"},
            {"rule_name": "keyword_judol:rtp live",        "matched_text": "rtp live",        "weight": 20, "category": "judol"},
            {"rule_name": "pattern:wa_group_invite",       "matched_text": "chat.whatsapp.com/AbCdEfGhIjK","weight": 15,"category": "structural"},
            {"rule_name": "pattern:phone_id",              "matched_text": "+628123456789",   "weight": 15, "category": "structural"},
        ]),
        "scan_mode": "string_only",
        "scanned_by": 2,
    },
    {
        "input_type": "text",
        "raw_input": "Konfirmasi data anda sekarang! Akun anda akan diblokir dalam 24 jam. Kami butuh informasi anda untuk verifikasi. Klik: bit.ly/verif-mandiri-resmi",
        "classification": "mixed",
        "risk_score": 75,
        "signals": json.dumps([
            {"rule_name": "keyword_hoaks:konfirmasi data anda",  "matched_text": "konfirmasi data anda",  "weight": 20, "category": "hoaks"},
            {"rule_name": "keyword_hoaks:akun anda akan diblokir","matched_text": "akun anda akan diblokir","weight": 25, "category": "hoaks"},
            {"rule_name": "keyword_hoaks:kami butuh informasi anda","matched_text": "kami butuh informasi anda","weight": 20, "category": "hoaks"},
            {"rule_name": "pattern:url_shortener",               "matched_text": "bit.ly/verif-mandiri-resmi","weight": 20, "category": "structural"},
            {"rule_name": "pattern:urgency_phrase",              "matched_text": "segera",                "weight": 15, "category": "structural"},
        ]),
        "scan_mode": "string_only",
        "scanned_by": 3,
    },
]


def seed() -> None:
    create_db_and_tables()

    with Session(engine) as session:
        # Users
        created_user_ids: dict[int, int] = {}  # seed index → actual db id
        for i, u in enumerate(SEED_USERS):
            existing = session.exec(select(User).where(User.username == u["username"])).first()
            if existing:
                print(f"  [skip] user '{u['username']}' already exists (id={existing.id})")
                created_user_ids[i + 1] = existing.id
                continue
            user = User(
                username=u["username"],
                hashed_password=hash_password(u["password"]),
                role=u["role"],
            )
            session.add(user)
            session.commit()
            session.refresh(user)
            created_user_ids[i + 1] = user.id
            print(f"  [+] user '{user.username}' (role={user.role}, id={user.id})")

        # Scans
        existing_scans = session.exec(select(ScanResult)).all()
        if existing_scans:
            print(f"  [skip] {len(existing_scans)} scan result(s) already exist — skipping scan seed.")
        else:
            for sc in SEED_SCANS:
                record = ScanResult(
                    input_type=sc["input_type"],
                    raw_input=sc["raw_input"],
                    classification=sc["classification"],
                    risk_score=sc["risk_score"],
                    signals=sc["signals"],
                    scan_mode=sc["scan_mode"],
                    scanned_by=created_user_ids.get(sc["scanned_by"]),
                )
                session.add(record)
            session.commit()
            print(f"  [+] {len(SEED_SCANS)} synthetic scan result(s) inserted.")

    print("\nSeed complete.")
    print("\nCredentials (SYNTHETIC — prototipe saja):")
    for u in SEED_USERS:
        print(f"  {u['role']:10s}  username={u['username']:25s}  password={u['password']}")


if __name__ == "__main__":
    seed()
