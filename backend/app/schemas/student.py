from datetime import date, datetime, time
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class StudentCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    date_of_birth: date
    gender: str = Field(..., pattern=r"^(Male|Female|Other|Prefer not to say)$")
    phone: str = Field(..., min_length=7, max_length=30)
    guardian_name: str = Field(default="", max_length=150)
    guardian_phone: str = Field(default="", max_length=30)
    email: Optional[EmailStr] = None
    address: str = Field(default="", max_length=1000)
    profile_photo_url: Optional[str] = Field(default=None, max_length=500)
    instrument_id: int = Field(..., gt=0)
    skill_level: str = Field(..., pattern=r"^(Beginner|Intermediate|Advanced)$")
    class_mode: str = Field(default="Offline", pattern=r"^(Online|Offline)$")
    joining_date: date
    status: str = Field(default="ACTIVE", pattern=r"^(ACTIVE|INACTIVE)$")
    assigned_staff_id: Optional[int] = Field(default=None, gt=0)


class StudentUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    date_of_birth: Optional[date] = None
    gender: Optional[str] = Field(default=None, pattern=r"^(Male|Female|Other|Prefer not to say)$")
    phone: Optional[str] = Field(default=None, min_length=7, max_length=30)
    guardian_name: Optional[str] = Field(default=None, max_length=150)
    guardian_phone: Optional[str] = Field(default=None, max_length=30)
    email: Optional[EmailStr] = None
    address: Optional[str] = Field(default=None, max_length=1000)
    profile_photo_url: Optional[str] = Field(default=None, max_length=500)
    instrument_id: Optional[int] = Field(default=None, gt=0)
    skill_level: Optional[str] = Field(default=None, pattern=r"^(Beginner|Intermediate|Advanced)$")
    class_mode: Optional[str] = Field(default=None, pattern=r"^(Online|Offline)$")
    joining_date: Optional[date] = None
    status: Optional[str] = Field(default=None, pattern=r"^(ACTIVE|INACTIVE)$")


class StudentAssignStaffRequest(BaseModel):
    staff_id: int = Field(..., gt=0)
    notes: str = Field(default="", max_length=500)


class ScheduleBrief(BaseModel):
    id: int
    class_date: date
    start_time: time
    end_time: time
    duration_minutes: int
    instrument_name: str
    staff_name: str
    class_mode: str = "Offline"
    status: str


class StudentResponse(BaseModel):
    id: int
    student_code: str
    full_name: str
    date_of_birth: date
    age: int
    gender: str
    phone: str
    guardian_name: str
    guardian_phone: str
    email: Optional[str] = None
    address: str
    profile_photo_url: Optional[str] = None
    instrument_id: int
    instrument_name: str
    skill_level: str
    class_mode: str
    joining_date: date
    status: str
    registered_by_user_id: int
    registered_by_name: str
    assigned_staff_id: Optional[int] = None
    assigned_staff_name: Optional[str] = None
    assigned_staff_code: Optional[str] = None
    next_schedule: Optional[ScheduleBrief] = None
    created_at: datetime
    updated_at: datetime
