from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, field_validator

from schemas.scan import SignalItem


class ReportListItem(BaseModel):
    id: int
    input_type: str
    classification: str
    risk_score: int
    scan_mode: str
    scanned_by: Optional[int]
    status: Optional[str] = None
    assignee_id: Optional[int] = None
    feedback: Optional[str] = None
    feedback_classification: Optional[str] = None
    created_at: datetime


class ReportDetail(ReportListItem):
    raw_input: str
    signals_summary: str   # human-readable summary of triggered rules
    signals: List[SignalItem] = []
    assignee_username: Optional[str] = None
    scanned_by_username: Optional[str] = None


class ReportFilter(BaseModel):
    classification: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    min_score: Optional[int] = None
    max_score: Optional[int] = None
    scanned_by: Optional[int] = None
    page: int = 1
    page_size: int = 20


VALID_STATUSES = {"baru", "dalam_review", "perlu_bukti", "diteruskan", "selesai", "ditolak"}


class StatusUpdate(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def valid_status(cls, v: str) -> str:
        if v not in VALID_STATUSES:
            raise ValueError(f"Status harus salah satu dari: {VALID_STATUSES}")
        return v


class AssignUpdate(BaseModel):
    assignee_id: Optional[int] = None


class FeedbackUpdate(BaseModel):
    feedback: Literal["benar", "salah"]
    feedback_classification: Optional[str] = None   # required when feedback="salah"

    @field_validator("feedback_classification", mode="after")
    @classmethod
    def required_when_salah(cls, v: Optional[str], info) -> Optional[str]:
        # info.data contains already-validated fields; use model_validator for cross-field
        return v

    def model_post_init(self, __context) -> None:  # type: ignore[override]
        if self.feedback == "salah" and not self.feedback_classification:
            raise ValueError("feedback_classification wajib diisi jika feedback='salah'.")
