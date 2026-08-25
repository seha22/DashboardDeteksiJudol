from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlmodel import Session, select

from auth.dependencies import get_current_user
from database import get_session
from models.scan import ScanResult
from models.user import User
from schemas.stats import ClassificationCount, StatsResponse, TrendPoint

router = APIRouter()


@router.get("/", response_model=StatsResponse)
def get_stats(
    session: Session = Depends(get_session),
    _: User = Depends(get_current_user),
) -> StatsResponse:
    # Total count
    total: int = session.exec(select(func.count(ScanResult.id))).one()

    # Count per classification
    class_rows = session.exec(
        select(ScanResult.classification, func.count(ScanResult.id))
        .group_by(ScanResult.classification)
    ).all()
    class_map: dict[str, int] = {row[0]: row[1] for row in class_rows}
    by_classification = ClassificationCount(
        judol=class_map.get("judol", 0),
        hoaks=class_map.get("hoaks", 0),
        mixed=class_map.get("mixed", 0),
        clean=class_map.get("clean", 0),
    )

    # Average risk score
    avg_raw = session.exec(select(func.avg(ScanResult.risk_score))).one()
    avg_score: float = float(avg_raw) if avg_raw is not None else 0.0

    # Trend: last 7 days
    start_date = datetime.utcnow() - timedelta(days=6)
    start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)

    trend_rows = session.exec(
        select(
            func.strftime("%m-%d", ScanResult.created_at).label("day"),
            ScanResult.classification,
            func.count(ScanResult.id),
        )
        .where(ScanResult.created_at >= start_date)
        .group_by(
            func.strftime("%m-%d", ScanResult.created_at),
            ScanResult.classification,
        )
    ).all()

    # Build a nested map: day -> classification -> count
    day_class_map: dict[str, dict[str, int]] = {}
    for day_str, cls, cnt in trend_rows:
        day_class_map.setdefault(day_str, {})[cls] = cnt

    # Enumerate all 7 days and fill in zeros where missing
    trend: list[TrendPoint] = []
    for i in range(7):
        d = start_date + timedelta(days=i)
        day_key = d.strftime("%m-%d")
        cls_counts = day_class_map.get(day_key, {})
        judol = cls_counts.get("judol", 0)
        hoaks = cls_counts.get("hoaks", 0)
        mixed = cls_counts.get("mixed", 0)
        clean = cls_counts.get("clean", 0)
        trend.append(TrendPoint(
            date=day_key,
            total=judol + hoaks + mixed + clean,
            judol=judol,
            hoaks=hoaks,
            mixed=mixed,
            clean=clean,
        ))

    return StatsResponse(
        total=total,
        by_classification=by_classification,
        avg_score=round(avg_score, 2),
        trend=trend,
    )
