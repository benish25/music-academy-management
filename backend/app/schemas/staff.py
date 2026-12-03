from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


class StaffCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    phone: str = Field(..., min_length=7, max_length=30)
    address: str = Field(default="", max_length=1000)
    profile_picture_url: Optional[str] = Field(default=None, max_length=500)
    specializations: List[str] = Field(default_factory=list)
    joining_date: date
    username: str = Field(..., min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9._-]+$")
    password: str = Field(..., min_length=8, max_length=128)
    role: str = Field(default="STAFF", pattern=r"^(STAFF|MANAGER)$")


class StaffUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, min_length=7, max_length=30)
    address: Optional[str] = Field(default=None, max_length=1000)
    profile_picture_url: Optional[str] = Field(default=None, max_length=500)
    specializations: Optional[List[str]] = None
    joining_date: Optional[date] = None
    role: Optional[str] = Field(default=None, pattern=r"^(STAFF|MANAGER)$")


class StaffResetPassword(BaseModel):
    new_password: str = Field(..., min_length=8, max_length=128)


class StaffStatusUpdate(BaseModel):
    status: str = Field(..., pattern=r"^(ACTIVE|INACTIVE)$")


class StaffAttendanceStats(BaseModel):
    total_records: int = 0
    present_count: int = 0
    absent_count: int = 0
    late_count: int = 0
    leave_count: int = 0
    attendance_percentage: float = 0.0


class StaffResponse(BaseModel):
    id: int
    user_id: int
    staff_code: str
    full_name: str
    email: EmailStr
    phone: str
    address: str
    profile_picture_url: Optional[str] = None
    specializations: List[str]
    joining_date: date
    status: str
    username: str
    role: str
    is_active: bool
    assigned_student_count: int = 0
    created_at: datetime
    updated_at: datetime


class StaffDetailResponse(StaffResponse):
    attendance_stats: StaffAttendanceStats
