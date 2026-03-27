from pydantic import BaseModel
from typing import Optional


class AlertCreate(BaseModel):
    alert_type: str
    min_severity: str = "medium"
    competitor_id: Optional[int] = None
    page_url: Optional[str] = None
