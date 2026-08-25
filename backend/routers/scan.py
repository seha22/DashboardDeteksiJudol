import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from auth.dependencies import get_current_user, require_role
from database import get_session
from detection.engine import run_detection
from models.scan import ScanResult
from models.user import User
from schemas.scan import ScanRequest, ScanResponse, SignalItem
from utils.audit import log_action
from utils.rate_limiter import check_rate_limit
from utils.sanitize import sanitize_input

router = APIRouter()

SCAN_ROLES = require_role(["admin", "operator"])


@router.post("/", response_model=ScanResponse, status_code=status.HTTP_201_CREATED)
def scan(
    body: ScanRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(SCAN_ROLES),
) -> ScanResponse:
    # Rate limit: 30 scans / minute per user
    check_rate_limit(user_id=current_user.id, max_per_minute=30)

    # Length enforcement
    try:
        body.validate_length()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    # Sanitize input before passing to engine
    clean_input = sanitize_input(body.raw_input)

    # Run detection engine — pass session so DB custom keywords are applied
    result = run_detection(
        raw_input=clean_input,
        input_type=body.input_type,
        fetch_confirmed=body.fetch_confirmed,
        session=session,
    )

    # Persist result
    db_record = ScanResult(
        input_type=body.input_type,
        raw_input=clean_input,
        classification=result["classification"],
        risk_score=result["risk_score"],
        signals=json.dumps(result["signals"]),
        scan_mode="fetch_confirmed" if body.fetch_confirmed else "string_only",
        scanned_by=current_user.id,
    )
    session.add(db_record)
    session.commit()
    session.refresh(db_record)

    log_action(
        session,
        user_id=current_user.id,
        action="scan",
        target_id=db_record.id,
        detail={
            "classification": result["classification"],
            "risk_score": result["risk_score"],
            "input_type": body.input_type,
        },
    )

    return ScanResponse(
        id=db_record.id,
        input_type=db_record.input_type,
        classification=db_record.classification,
        risk_score=db_record.risk_score,
        signals=[SignalItem(**s) for s in result["signals"]],
        scan_mode=db_record.scan_mode,
        created_at=db_record.created_at,
    )


@router.get("/{scan_id}", response_model=ScanResponse)
def get_scan(
    scan_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> ScanResponse:
    record = session.get(ScanResult, scan_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Scan result tidak ditemukan.")
    signals = [SignalItem(**s) for s in json.loads(record.signals)]
    return ScanResponse(
        id=record.id,
        input_type=record.input_type,
        classification=record.classification,
        risk_score=record.risk_score,
        signals=signals,
        scan_mode=record.scan_mode,
        created_at=record.created_at,
    )
