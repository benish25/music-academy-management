from datetime import date, datetime, time
from typing import List, Optional

from pydantic import BaseModel, Field, model_validator


class ScheduleCreate(BaseModel):
    student_id: int = Field(..., gt=0)
    instrument_id: int = Field(..., gt=0)
    staff_id: int = Field(..., gt=0)
    class_date: date
    start_time: time
    end_time: time
    class_mode: str = Field(default="Offline", pattern=r"^(Online|Offline)$")
    recurrence_type: str = Field(default="NONE", pattern=r"^(NONE|DAILY|WEEKDAYS)$")
    recurrence_days: List[str] = Field(default_factory=list)
    recurrence_end_date: Optional[date] = None
    class_capacity: int = Field(default=1, ge=1, le=30)
    notes: str = Field(default="", max_length=500)

    @model_validator(mode="after")
    def validate_times_and_recurrence(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        if self.recurrence_type == "WEEKDAYS" and not self.recurrence_days:
            raise ValueError("recurrence_days must be provided when recurrence_type is WEEKDAYS")
        if self.recurrence_type != "NONE":
            if self.recurrence_end_date and self.recurrence_end_date < self.class_date:
                raise ValueError("recurrence_end_date must be on or after class_date")
        return self


class ScheduleUpdate(BaseModel):
    student_id: Optional[int] = Field(default=None, gt=0)
    instrument_id: Optional[int] = Field(default=None, gt=0)
    staff_id: Optional[int] = Field(default=None, gt=0)
    class_date: Optional[date] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    class_mode: Optional[str] = Field(default=None, pattern=r"^(Online|Offline)$")
    class_capacity: Optional[int] = Field(default=None, ge=1, le=30)
    status: Optional[str] = Field(default=None, pattern=r"^(SCHEDULED|COMPLETED|CANCELLED|RESCHEDULED)$")
    notes: Optional[str] = Field(default=None, max_length=500)


class ScheduleResponse(BaseModel):
    id: int
    student_id: int
    student_code: str
    student_name: str
    instrument_id: int
    instrument_name: str
    staff_id: int
    staff_code: str
    staff_name: str
    class_date: date
    start_time: time
    end_time: time
    duration_minutes: int
    class_mode: str
    recurrence_type: str
    recurrence_days: List[str]
    recurrence_group_id: Optional[str] = None
    class_capacity: int
    booked_count: int = 1
    status: str
    notes: str
    created_at: datetime
    updated_at: datetime
