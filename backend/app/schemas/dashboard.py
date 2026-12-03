from datetime import date, datetime, time
from typing import List, Optional

from pydantic import BaseModel


class AttendanceChartPoint(BaseModel):
    label: str
    present: int
    absent: int
    late: int
    leave: int
    rate: float


class RecentStudentItem(BaseModel):
    id: int
    student_code: str
    full_name: str
    instrument_name: str
    skill_level: str
    class_mode: str = "Offline"
    joining_date: date
    assigned_staff_name: Optional[str] = None


class UpcomingClassItem(BaseModel):
    id: int
    student_name: str
    student_code: str
    instrument_name: str
    staff_name: str
    class_date: date
    start_time: time
    end_time: time
    class_mode: str = "Offline"
    status: str


class RecentEntryExitItem(BaseModel):
    id: int
    student_name: str
    student_code: str
    status: str
    in_time: datetime
    out_time: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    is_overstay: bool


class AdminDashboardResponse(BaseModel):
    total_students: int
    total_active_staff: int
    todays_scheduled_classes: int
    present_students_today: int
    absent_students_today: int
    late_students_today: int
    currently_inside_academy: int
    todays_entry_count: int
    weekly_attendance_chart: List[AttendanceChartPoint]
    monthly_attendance_chart: List[AttendanceChartPoint]
    recent_registrations: List[RecentStudentItem]
    todays_upcoming_classes: List[UpcomingClassItem]
    recent_entry_exit_activity: List[RecentEntryExitItem]


class StaffDashboardResponse(BaseModel):
    assigned_students_count: int
    todays_classes_count: int
    marked_attendance_today: int
    pending_attendance_today: int
    currently_inside_assigned: int
    todays_classes: List[UpcomingClassItem]
    assigned_students: List[RecentStudentItem]
    recent_entry_exit_activity: List[RecentEntryExitItem]
