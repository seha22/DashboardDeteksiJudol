import csv
import io
import json
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlmodel import Session, select

from auth.dependencies import get_current_user, require_role
from database import get_session
from models.scan import ScanResult
from models.user import User
from models.comment import CaseComment
from schemas.comment import CommentCreate, CommentRead
from schemas.report import AssignUpdate, FeedbackUpdate, ReportDetail, ReportListItem, StatusUpdate
from utils.audit import log_action

router = APIRouter()

EXPORT_ROLES = require_role(["admin", "operator"])

# Characters that trigger formula injection in spreadsheets
_FORMULA_CHARS = ("=", "+", "-", "@", "\t", "\r")


def _escape_csv(value: str) -> str:
    if value and value[0] in _FORMULA_CHARS:
        return "'" + value
    return value


def _build_query(
    session: Session,
    classification: Optional[str],
    date_from: Optional[datetime],
    date_to: Optional[datetime],
    min_score: Optional[int],
    max_score: Optional[int],
    scanned_by: Optional[int],
    feedback: Optional[str] = None,
):
    stmt = select(ScanResult)
    if classification:
        stmt = stmt.where(ScanResult.classification == classification)
    if date_from:
        stmt = stmt.where(ScanResult.created_at >= date_from)
    if date_to:
        stmt = stmt.where(ScanResult.created_at <= date_to)
    if min_score is not None:
        stmt = stmt.where(ScanResult.risk_score >= min_score)
    if max_score is not None:
        stmt = stmt.where(ScanResult.risk_score <= max_score)
    if scanned_by is not None:
        stmt = stmt.where(ScanResult.scanned_by == scanned_by)
    if feedback == "belum":
        stmt = stmt.where(ScanResult.feedback == None)  # noqa: E711
    elif feedback in ("benar", "salah"):
        stmt = stmt.where(ScanResult.feedback == feedback)
    return stmt.order_by(ScanResult.created_at.desc())


@router.get("/", response_model=list[ReportListItem])
def list_reports(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
    classification: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    min_score: Optional[int] = Query(None, ge=0, le=100),
    max_score: Optional[int] = Query(None, ge=0, le=100),
    scanned_by: Optional[int] = Query(None),
    feedback: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> list[ReportListItem]:
    stmt = _build_query(session, classification, date_from, date_to,
                        min_score, max_score, scanned_by, feedback)
    offset = (page - 1) * page_size
    records = session.exec(stmt.offset(offset).limit(page_size)).all()
    return [
        ReportListItem(
            id=r.id,
            input_type=r.input_type,
            classification=r.classification,
            risk_score=r.risk_score,
            scan_mode=r.scan_mode,
            scanned_by=r.scanned_by,
            status=r.status,
            assignee_id=r.assignee_id,
            feedback=r.feedback,
            feedback_classification=r.feedback_classification,
            created_at=r.created_at,
        )
        for r in records
    ]


@router.get("/export")
def export_reports(
    session: Session = Depends(get_session),
    current_user: User = Depends(EXPORT_ROLES),
    format: str = Query("csv", pattern="^(csv|json)$"),
    classification: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    min_score: Optional[int] = Query(None, ge=0, le=100),
    max_score: Optional[int] = Query(None, ge=0, le=100),
    scanned_by: Optional[int] = Query(None),
) -> StreamingResponse:
    stmt = _build_query(session, classification, date_from, date_to,
                        min_score, max_score, scanned_by)
    records = session.exec(stmt).all()

    log_action(session, user_id=current_user.id, action="export",
               detail={"format": format, "count": len(records)})

    if format == "json":
        data = [
            {
                "id": r.id,
                "input_type": r.input_type,
                "classification": r.classification,
                "risk_score": r.risk_score,
                "signals": json.loads(r.signals),
                "scan_mode": r.scan_mode,
                "scanned_by": r.scanned_by,
                "created_at": r.created_at.isoformat(),
            }
            for r in records
        ]
        body = json.dumps(data, ensure_ascii=False, indent=2)
        return StreamingResponse(
            io.StringIO(body),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="laporan.json"'},
        )

    # CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "input_type", "classification", "risk_score",
                     "signals_summary", "scan_mode", "scanned_by", "created_at"])
    for r in records:
        signals = json.loads(r.signals)
        summary = "; ".join(s["rule_name"] for s in signals) if signals else "-"
        writer.writerow([
            r.id,
            _escape_csv(r.input_type),
            _escape_csv(r.classification),
            r.risk_score,
            _escape_csv(summary),
            _escape_csv(r.scan_mode),
            r.scanned_by,
            r.created_at.isoformat(),
        ])
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="laporan.csv"'},
    )


def _build_report_detail(session: Session, record: ScanResult) -> ReportDetail:
    """Shared helper: build a ReportDetail from a ScanResult row."""
    signals = json.loads(record.signals)
    summary = "; ".join(s["rule_name"] for s in signals) if signals else "Tidak ada sinyal."

    assignee_username: Optional[str] = None
    if record.assignee_id is not None:
        assignee_user = session.get(User, record.assignee_id)
        if assignee_user:
            assignee_username = assignee_user.username

    scanned_by_username: Optional[str] = None
    if record.scanned_by is not None:
        scanned_user = session.get(User, record.scanned_by)
        if scanned_user:
            scanned_by_username = scanned_user.username

    return ReportDetail(
        id=record.id,
        input_type=record.input_type,
        classification=record.classification,
        risk_score=record.risk_score,
        scan_mode=record.scan_mode,
        scanned_by=record.scanned_by,
        status=record.status,
        assignee_id=record.assignee_id,
        feedback=record.feedback,
        feedback_classification=record.feedback_classification,
        created_at=record.created_at,
        raw_input=record.raw_input,
        signals_summary=summary,
        signals=signals,
        assignee_username=assignee_username,
        scanned_by_username=scanned_by_username,
    )


MUTATION_ROLES = require_role(["admin", "operator"])
ALL_AUTH = get_current_user


@router.patch("/{report_id}/feedback", response_model=ReportDetail)
def submit_feedback(
    report_id: int,
    body: FeedbackUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> ReportDetail:
    record = session.get(ScanResult, report_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Laporan tidak ditemukan.")
    record.feedback = body.feedback
    record.feedback_classification = body.feedback_classification
    session.add(record)
    session.commit()
    session.refresh(record)
    log_action(session, user_id=current_user.id, action="case_feedback",
               target_id=report_id,
               detail={"feedback": body.feedback,
                       "feedback_classification": body.feedback_classification})
    return _build_report_detail(session, record)


@router.patch("/{report_id}/status", response_model=ReportDetail)
def update_status(
    report_id: int,
    body: StatusUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(MUTATION_ROLES),
) -> ReportDetail:
    record = session.get(ScanResult, report_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Laporan tidak ditemukan.")
    old_status = record.status
    record.status = body.status
    session.add(record)
    session.commit()
    session.refresh(record)
    log_action(session, user_id=current_user.id, action="case_status_change",
               target_id=report_id,
               detail={"old_status": old_status, "new_status": body.status})
    return _build_report_detail(session, record)


@router.patch("/{report_id}/assign", response_model=ReportDetail)
def assign_case(
    report_id: int,
    body: AssignUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(MUTATION_ROLES),
) -> ReportDetail:
    record = session.get(ScanResult, report_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Laporan tidak ditemukan.")
    assignee_user: Optional[User] = None
    if body.assignee_id is not None:
        assignee_user = session.get(User, body.assignee_id)
        if assignee_user is None or not assignee_user.is_active:
            raise HTTPException(status_code=404, detail="Pengguna tidak ditemukan atau tidak aktif.")
    record.assignee_id = body.assignee_id
    session.add(record)
    session.commit()
    session.refresh(record)
    log_action(session, user_id=current_user.id, action="case_assign",
               target_id=report_id,
               detail={"assignee_id": body.assignee_id,
                       "assignee_username": assignee_user.username if assignee_user else None})
    return _build_report_detail(session, record)


@router.post("/{report_id}/comments", response_model=CommentRead)
def add_comment(
    report_id: int,
    body: CommentCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> CommentRead:
    record = session.get(ScanResult, report_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Laporan tidak ditemukan.")
    comment = CaseComment(scan_id=report_id, author_id=current_user.id, body=body.body)
    session.add(comment)
    session.commit()
    session.refresh(comment)
    log_action(session, user_id=current_user.id, action="case_comment",
               target_id=report_id, detail={"comment_id": comment.id})
    return CommentRead(
        id=comment.id,
        scan_id=comment.scan_id,
        author_id=comment.author_id,
        author_username=current_user.username,
        body=comment.body,
        created_at=comment.created_at,
    )


@router.get("/{report_id}/comments", response_model=list[CommentRead])
def list_comments(
    report_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> list[CommentRead]:
    record = session.get(ScanResult, report_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Laporan tidak ditemukan.")
    stmt = (
        select(CaseComment)
        .where(CaseComment.scan_id == report_id)
        .order_by(CaseComment.created_at)
    )
    comments = session.exec(stmt).all()
    result = []
    for c in comments:
        author = session.get(User, c.author_id)
        result.append(CommentRead(
            id=c.id,
            scan_id=c.scan_id,
            author_id=c.author_id,
            author_username=author.username if author else None,
            body=c.body,
            created_at=c.created_at,
        ))
    return result


@router.get("/{report_id}", response_model=ReportDetail)
def get_report(
    report_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> ReportDetail:
    record = session.get(ScanResult, report_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Laporan tidak ditemukan.")
    return _build_report_detail(session, record)
