from pydantic import BaseModel


class OverviewOut(BaseModel):
    total_calls: int
    total_prospects: int
    calls_this_week: int
    avg_sentiment: float  # -1..1
    sentiment_distribution: dict[str, int]
    objections_by_type: dict[str, int]
    calls_per_day: list[dict]  # [{date, count}]
    conversion_rate: float
