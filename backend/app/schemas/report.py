from typing import Any, Dict, List
from pydantic import BaseModel


class ReportResponse(BaseModel):
    report_type: str
    title: str
    columns: List[str]
    rows: List[Dict[str, Any]]
    summary: Dict[str, Any]
