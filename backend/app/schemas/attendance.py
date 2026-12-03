from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AttendanceCreate(BaseModel):
    student_id: int = Field(..., gt=0)
    class_schedule_id: Optional[int] = Field(default=None, gt=0)
    attendance_date: date
    status: str = Field(..., pattern=r"^(PRESENT|ABSENT|LATE|LEAVE)$")
    remarks: str = Field(default="", max_length=500)


class AttendanceBulkItem(BaseModel):
    student_id: int = Field(..., gt=0)
    class_schedule_id: Optional[int] = Field(default=None, gt=0)
    status: str = Field(..., pattern=r"^(PRESENT|ABSENT|LATE|LEAVE)$")
    remarks: str = Field(default="", max_length=500)


class AttendanceBulkRequest(BaseModel):
    attendance_date: date
    records: List[AttendanceBulkItem] = Field(..., min_length=1)


class AttendanceUpdate(BaseModel):
    status: str = Field(..., pattern=r"^(PRESENT|ABSENT|LATE|LEAVE)$")
    remarks: Optional[str] = Field(default=None, max_length=500)
    reason: str = Field(..., min_length=3, max_length=500)


class AttendanceResponse(BaseModel):
    id: int
    student_id: int
    student_code: str
    student_name: str
    instrument_name: str
    staff_id: int
    staff_name: str
    class_schedule_id: Optional[int] = None
    schedule_slot_label: Optional[str] = None
    attendance_date: date
    status: str
    remarks: str
    marked_by_user_id: int
    marked_by_name: str
    updated_by_user_id: Optional[int] = None
    updated_by_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class AttendanceAuditItem(BaseModel):
    id: int
    action: str
    actor_name: str
    old_values: Optional[Dict[str, Any]] = None
    new_values: Optional[Dict[str, Any]] = None
    reason: Optional[str] = None
    created_at: datetime


class AttendanceSummary(BaseModel):
    total_classes: int
    present: int
    absent: int
    late: int
    leave: int
    attendance_percentage: float
