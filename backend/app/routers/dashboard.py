from datetime import date, timedelta
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import require_main_admin, require_staff_or_admin
from app.core.timezone import today_ist
from app.models.attendance import Attendance, AttendanceStatus
from app.models.entry_exit import EntryExitStatus, StudentEntryExit
from app.models.schedule import ClassSchedule, ScheduleStatus
from app.models.staff import StaffProfile, StaffStatus
from app.models.student import Student, StudentStaffAssignment, StudentStatus
from app.models.user import User, UserRole
from app.schemas.dashboard import (
    AdminDashboardResponse,
    AttendanceChartPoint,
    RecentEntryExitItem,
    RecentStudentItem,
    StaffDashboardResponse,
    UpcomingClassItem,
)
from app.services.entry_exit_service import compute_elapsed_and_overstay

router = APIRouter(prefix="/dashboard", tags=["Dashboards"])


def _build_attendance_point(label: str, recs: List[Attendance]) -> AttendanceChartPoint:
    pres = sum(1 for r in recs if r.status == AttendanceStatus.PRESENT.value)
    abs_c = sum(1 for r in recs if r.status == AttendanceStatus.ABSENT.value)
    late = sum(1 for r in recs if r.status == AttendanceStatus.LATE.value)
    leave = sum(1 for r in recs if r.status == AttendanceStatus.LEAVE.value)
    tot = len(recs)
    rate = round(((pres + late) / tot) * 100, 1) if tot else 0.0
    return AttendanceChartPoint(
        label=label,
        present=pres,
        absent=abs_c,
        late=late,
        leave=leave,
        rate=rate,
    )


@router.get("/admin", response_model=AdminDashboardResponse)
@router.get("/manager", response_model=AdminDashboardResponse)
def get_admin_dashboard(
    db: Session = Depends(get_db),
    _: User = Depends(require_main_admin),
):
    today = today_ist()

    total_students = db.query(func.count(Student.id)).filter(Student.status == StudentStatus.ACTIVE.value).scalar() or 0
    total_active_staff = (
        db.query(func.count(StaffProfile.id))
        .join(StaffProfile.user)
        .filter(
            StaffProfile.status == StaffStatus.ACTIVE.value,
            User.role == UserRole.STAFF.value,
        )
        .scalar()
        or 0
    )

    todays_classes = (
        db.query(ClassSchedule)
        .options(
            joinedload(ClassSchedule.student),
            joinedload(ClassSchedule.instrument),
            joinedload(ClassSchedule.staff),
        )
        .filter(
            ClassSchedule.class_date == today,
            ClassSchedule.status.in_([ScheduleStatus.SCHEDULED.value, ScheduleStatus.RESCHEDULED.value]),
        )
        .order_by(ClassSchedule.start_time.asc())
        .all()
    )

    todays_att = db.query(Attendance).filter(Attendance.attendance_date == today).all()
    present_today = sum(1 for a in todays_att if a.status == AttendanceStatus.PRESENT.value)
    absent_today = sum(1 for a in todays_att if a.status == AttendanceStatus.ABSENT.value)
    late_today = sum(1 for a in todays_att if a.status == AttendanceStatus.LATE.value)

    currently_inside = (
        db.query(func.count(StudentEntryExit.id))
        .filter(StudentEntryExit.status == EntryExitStatus.CHECKED_IN.value)
        .scalar()
        or 0
    )
    todays_entry_count = (
        db.query(func.count(StudentEntryExit.id))
        .filter(StudentEntryExit.entry_date == today)
        .scalar()
        or 0
    )

    # Weekly chart: last 7 days
    week_start = today - timedelta(days=6)
    week_atts = (
        db.query(Attendance)
        .filter(Attendance.attendance_date >= week_start, Attendance.attendance_date <= today)
        .all()
    )
    weekly_chart: List[AttendanceChartPoint] = []
    for i in range(7):
        d = week_start + timedelta(days=i)
        day_recs = [a for a in week_atts if a.attendance_date == d]
        weekly_chart.append(_build_attendance_point(d.strftime("%a %d"), day_recs))

    # Monthly chart: last 4 weeks
    month_start = today - timedelta(days=27)
    month_atts = (
        db.query(Attendance)
        .filter(Attendance.attendance_date >= month_start, Attendance.attendance_date <= today)
        .all()
    )
    monthly_chart: List[AttendanceChartPoint] = []
    for w in range(4):
        ws = month_start + timedelta(days=w * 7)
        we = ws + timedelta(days=6)
        w_recs = [a for a in month_atts if ws <= a.attendance_date <= we]
        monthly_chart.append(_build_attendance_point(f"{ws.strftime('%d %b')}", w_recs))

    recent_students = (
        db.query(Student)
        .options(
            joinedload(Student.instrument),
            joinedload(Student.staff_assignments).joinedload(StudentStaffAssignment.staff),
        )
        .order_by(Student.created_at.desc())
        .limit(6)
        .all()
    )
    recent_registrations = []
    for st in recent_students:
        assign = next((a for a in st.staff_assignments if a.is_active), None)
        recent_registrations.append(
            RecentStudentItem(
                id=st.id,
                student_code=st.student_code,
                full_name=st.full_name,
                instrument_name=st.instrument.name if st.instrument else "",
                skill_level=st.skill_level,
                class_mode=st.class_mode,
                joining_date=st.joining_date,
                assigned_staff_name=assign.staff.full_name if assign and assign.staff else None,
            )
        )

    upcoming_items = [
        UpcomingClassItem(
            id=c.id,
            student_name=c.student.full_name if c.student else "",
            student_code=c.student.student_code if c.student else "",
            instrument_name=c.instrument.name if c.instrument else "",
            staff_name=c.staff.full_name if c.staff else "",
            class_date=c.class_date,
            start_time=c.start_time,
            end_time=c.end_time,
            class_mode=c.class_mode,
            status=c.status,
        )
        for c in todays_classes[:8]
    ]

    recent_ee = (
        db.query(StudentEntryExit)
        .options(joinedload(StudentEntryExit.student))
        .order_by(StudentEntryExit.in_time.desc())
        .limit(8)
        .all()
    )
    recent_ee_items = []
    for r in recent_ee:
        _, overstay = compute_elapsed_and_overstay(r)
        recent_ee_items.append(
            RecentEntryExitItem(
                id=r.id,
                student_name=r.student.full_name if r.student else "",
                student_code=r.student.student_code if r.student else "",
                status=r.status,
                in_time=r.in_time,
                out_time=r.out_time,
                duration_minutes=r.duration_minutes,
                is_overstay=overstay,
            )
        )

    return AdminDashboardResponse(
        total_students=total_students,
        total_active_staff=total_active_staff,
        todays_scheduled_classes=len(todays_classes),
        present_students_today=present_today,
        absent_students_today=absent_today,
        late_students_today=late_today,
        currently_inside_academy=currently_inside,
        todays_entry_count=todays_entry_count,
        weekly_attendance_chart=weekly_chart,
        monthly_attendance_chart=monthly_chart,
        recent_registrations=recent_registrations,
        todays_upcoming_classes=upcoming_items,
        recent_entry_exit_activity=recent_ee_items,
    )


@router.get("/staff", response_model=StaffDashboardResponse)
def get_staff_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    today = today_ist()
    if current_user.role in (UserRole.MAIN_ADMIN.value, UserRole.MANAGER.value):
        # Fallback preview if admin or manager queries staff dashboard
        staff_id = None
    else:
        staff_id = current_user.staff_profile.id

    st_q = (
        db.query(Student)
        .options(
            joinedload(Student.instrument),
            joinedload(Student.staff_assignments).joinedload(StudentStaffAssignment.staff),
        )
        .filter(Student.status == StudentStatus.ACTIVE.value)
    )
    if staff_id is not None:
        assigned_ids_sub = (
            db.query(StudentStaffAssignment.student_id)
            .filter(
                StudentStaffAssignment.staff_id == staff_id,
                StudentStaffAssignment.is_active.is_(True),
            )
        )
        st_q = st_q.filter(
            (Student.id.in_(assigned_ids_sub)) | (Student.registered_by_user_id == current_user.id)
        )
    my_students = st_q.order_by(Student.full_name.asc()).all()
    my_student_ids = [s.id for s in my_students]

    sched_q = (
        db.query(ClassSchedule)
        .options(
            joinedload(ClassSchedule.student),
            joinedload(ClassSchedule.instrument),
            joinedload(ClassSchedule.staff),
        )
        .filter(
            ClassSchedule.class_date == today,
            ClassSchedule.status.in_([ScheduleStatus.SCHEDULED.value, ScheduleStatus.RESCHEDULED.value]),
        )
    )
    if staff_id is not None:
        sched_q = sched_q.filter(ClassSchedule.staff_id == staff_id)
    todays_classes = sched_q.order_by(ClassSchedule.start_time.asc()).all()

    att_q = db.query(Attendance).filter(Attendance.attendance_date == today)
    if staff_id is not None:
        att_q = att_q.filter(Attendance.staff_id == staff_id)
    marked_today = att_q.count()
    marked_sched_ids = {a.class_schedule_id for a in att_q.all() if a.class_schedule_id is not None}
    pending_today = sum(1 for c in todays_classes if c.id not in marked_sched_ids)

    ee_q = (
        db.query(StudentEntryExit)
        .options(joinedload(StudentEntryExit.student))
        .filter(StudentEntryExit.student_id.in_(my_student_ids) if my_student_ids else False)
    )
    currently_inside = (
        ee_q.filter(StudentEntryExit.status == EntryExitStatus.CHECKED_IN.value).count()
        if my_student_ids
        else 0
    )
    recent_ee = ee_q.order_by(StudentEntryExit.in_time.desc()).limit(6).all() if my_student_ids else []

    return StaffDashboardResponse(
        assigned_students_count=len(my_students),
        todays_classes_count=len(todays_classes),
        marked_attendance_today=marked_today,
        pending_attendance_today=pending_today,
        currently_inside_assigned=currently_inside,
        todays_classes=[
            UpcomingClassItem(
                id=c.id,
                student_name=c.student.full_name if c.student else "",
                student_code=c.student.student_code if c.student else "",
                instrument_name=c.instrument.name if c.instrument else "",
                staff_name=c.staff.full_name if c.staff else "",
                class_date=c.class_date,
                start_time=c.start_time,
                end_time=c.end_time,
                class_mode=c.class_mode,
                status=c.status,
            )
            for c in todays_classes
        ],
        assigned_students=[
            RecentStudentItem(
                id=s.id,
                student_code=s.student_code,
                full_name=s.full_name,
                instrument_name=s.instrument.name if s.instrument else "",
                skill_level=s.skill_level,
                class_mode=s.class_mode,
                joining_date=s.joining_date,
                assigned_staff_name=current_user.staff_profile.full_name if current_user.staff_profile else None,
            )
            for s in my_students[:8]
        ],
        recent_entry_exit_activity=[
            RecentEntryExitItem(
                id=r.id,
                student_name=r.student.full_name if r.student else "",
                student_code=r.student.student_code if r.student else "",
                status=r.status,
                in_time=r.in_time,
                out_time=r.out_time,
                duration_minutes=r.duration_minutes,
                is_overstay=compute_elapsed_and_overstay(r)[1],
            )
            for r in recent_ee
        ],
    )
