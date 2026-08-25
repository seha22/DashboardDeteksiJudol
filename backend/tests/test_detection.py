import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from detection.engine import run_detection


# ── Fixtures / helpers ────────────────────────────────────────────────────────

def _rule_names(result):
    return [s["rule_name"] for s in result["signals"]]


# ── Tests: text mode ──────────────────────────────────────────────────────────

def test_clean_text():
    result = run_detection("Cuaca hari ini cerah dan angin sepoi-sepoi.", "text")
    assert result["classification"] == "clean"
    assert result["risk_score"] == 0
    assert result["signals"] == []


def test_judol_text_single_keyword():
    result = run_detection("Daftar di situs judi terpercaya kami!", "text")
    assert result["classification"] == "judol"
    assert result["risk_score"] > 0
    assert any("judol" in n for n in _rule_names(result))


def test_judol_text_multiple_keywords():
    result = run_detection(
        "Slot gacor jackpot maxwin scatter hitam bocoran slot hari ini rtp tinggi 99%!",
        "text"
    )
    assert result["classification"] == "judol"
    assert result["risk_score"] >= 80


def test_hoaks_text():
    result = run_detection(
        "Pemerintah menyembunyikan obat mujarab ini! Segera sebarkan ke semua grup!",
        "text"
    )
    assert result["classification"] == "hoaks"
    assert result["risk_score"] >= 60


def test_mixed_text():
    result = run_detection(
        "Slot gacor jackpot! Presiden mengundurkan diri! Segera sebarkan info ini!",
        "text"
    )
    # Both judol and hoaks signals — should be mixed or judol depending on weight balance
    assert result["classification"] in ("judol", "hoaks", "mixed")
    assert result["risk_score"] >= 40


def test_url_string_judol():
    result = run_detection("https://slotgacor99.xyz/daftar", "url")
    assert result["classification"] == "judol"
    assert result["risk_score"] > 0


def test_url_string_clean():
    result = run_detection("https://example.com/berita/cuaca-jakarta", "url")
    assert result["classification"] == "clean"
    assert result["risk_score"] == 0


def test_url_string_referral():
    result = run_detection("https://games.togel-online.net/join?ref=abc123", "url")
    assert result["classification"] == "judol"


def test_phone_number_detected():
    result = run_detection("Hubungi kami di +6281234567890 untuk info lebih lanjut.", "text")
    assert any("phone_id" in n for n in _rule_names(result))


def test_url_shortener_detected():
    result = run_detection("Klik di sini: https://bit.ly/slotgacormaxwin", "text")
    assert any("url_shortener" in n for n in _rule_names(result))


def test_risk_score_capped_at_100():
    """Pile on many high-weight signals — score must not exceed 100."""
    massive = " ".join([
        "situs judi", "slot gacor", "togel online", "bandar togel", "agen slot",
        "casino online", "poker online", "judi online", "jackpot maxwin", "scatter hitam",
        "bocoran slot", "pola slot", "rtp tinggi", "rtp live", "daftar slot",
        "link slot", "withdraw cepat", "deposit minimal", "referral slot", "freespin",
        "segera sebarkan", "pemerintah menyembunyikan", "klik link ini sebelum dihapus",
    ])
    result = run_detection(massive, "text")
    assert result["risk_score"] <= 100


def test_signals_have_required_fields():
    result = run_detection("Daftar slot gacor sekarang!", "text")
    for signal in result["signals"]:
        assert "rule_name" in signal
        assert "matched_text" in signal
        assert "weight" in signal
        assert "category" in signal


def test_word_boundary_no_false_positive():
    """'slot' inside an unrelated word must NOT trigger keyword_judol:slot gacor."""
    # "pistol" contains "slot" as substring — must not match "slot gacor"
    result = run_detection("Ini tentang pistol air dan absolut bukan judi.", "text")
    judol_rules = [s["rule_name"] for s in result["signals"] if "judol" in s["rule_name"]]
    assert judol_rules == [], f"False positive keyword signals: {judol_rules}"


def test_word_boundary_matches_standalone():
    """'slot gacor' as a standalone phrase must still be detected."""
    result = run_detection("Main slot gacor sekarang dan menang!", "text")
    assert any(s["rule_name"] == "keyword_judol:slot gacor" for s in result["signals"])


def test_signals_have_sub_category():
    """Setiap signal yang berasal dari keyword atau pattern harus punya sub_category."""
    result = run_detection("Daftar slot gacor bonus new member sekarang!", "text")
    for signal in result["signals"]:
        assert "sub_category" in signal, f"Signal {signal['rule_name']} tidak punya sub_category"
        # keyword judol harus punya sub_category non-empty
        if signal["rule_name"].startswith("keyword_judol:"):
            assert signal["sub_category"] != "", f"sub_category kosong untuk {signal['rule_name']}"


def test_sub_category_values_are_correct():
    """Verifikasi nilai sub_category spesifik untuk beberapa keyword."""
    result = run_detection("slot gacor tersedia disini", "text")
    slot_signal = next(
        (s for s in result["signals"] if s["rule_name"] == "keyword_judol:slot gacor"), None
    )
    assert slot_signal is not None
    assert slot_signal["sub_category"] == "judol:promosi"
