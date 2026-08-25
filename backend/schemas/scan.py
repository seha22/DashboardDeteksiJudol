from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, field_validator


MAX_TEXT_LEN = 5000
MAX_URL_LEN = 2048

VALID_INPUT_TYPES = {"text", "url"}


class SignalItem(BaseModel):
    rule_name: str
    matched_text: str
    weight: int
    category: str           # judol | hoaks | structural
    sub_category: str = ""  # e.g. "judol:promosi", "hoaks:phishing", "structural:urgensi"


class ScanRequest(BaseModel):
    input_type: str          # text | url
    raw_input: str
    fetch_confirmed: bool = False   # URL fetch opt-in — must be explicit

    @field_validator("input_type")
    @classmethod
    def valid_input_type(cls, v: str) -> str:
        if v not in VALID_INPUT_TYPES:
            raise ValueError(f"input_type harus: {VALID_INPUT_TYPES}")
        return v

    @field_validator("raw_input")
    @classmethod
    def not_empty_and_bounded(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("raw_input tidak boleh kosong.")
        return v

    def validate_length(self) -> None:
        """Call after construction to enforce per-type length limits."""
        limit = MAX_URL_LEN if self.input_type == "url" else MAX_TEXT_LEN
        if len(self.raw_input) > limit:
            raise ValueError(
                f"Input terlalu panjang. Maks {limit} karakter untuk tipe '{self.input_type}'."
            )


class ScanResponse(BaseModel):
    id: int
    input_type: str
    classification: str
    risk_score: int
    signals: List[SignalItem]
    scan_mode: str
    created_at: datetime
