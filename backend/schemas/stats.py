from pydantic import BaseModel
from typing import List


class ClassificationCount(BaseModel):
    judol: int
    hoaks: int
    mixed: int
    clean: int


class TrendPoint(BaseModel):
    date: str       # "MM-DD"
    total: int
    judol: int
    hoaks: int
    mixed: int
    clean: int


class StatsResponse(BaseModel):
    total: int
    by_classification: ClassificationCount
    avg_score: float
    trend: List[TrendPoint]   # last 7 days, oldest first
