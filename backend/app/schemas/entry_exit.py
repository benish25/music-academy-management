from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


class CheckInRequest(BaseModel):
    student_id: int = Field(..., gt=0)
    class_schedule_id: Optional[int] = Field(default=None, gt=0)


class CheckOutRequest(BaseModel):
    student_id: int = Field(..., gt=0)


class EntryExitCorrectionRequest(BaseModel):
    in_time: Optional[datetime] = None
    out_time: Optional[datetime] = None
    reason: str = Field(..., min_length=5, max_length=500)


class EntryExitResponse(BaseModel):
    id: int
    student_id: int
    student_code: str
    student_name: str
    instrument_name: str
    assigned_staff_name: Optional[str] = None
    class_schedule_id: Optional[int] = None
    assigned_slot_label: Optional[str] = None
    entry_date: date
    in_time: datetime
    out_time: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    expected_duration_minutes: Optional[int] = None
    elapsed_minutes: int = 0
    is_overstay: bool
    status: str
    recorded_in_by_name: str
    recorded_out_by_name: Optional[str] = None
    correction_reason: Optional[str] = None
    corrected_by_name: Optional[str] = None
    corrected_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
