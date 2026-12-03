from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_client_ip, require_main_admin, require_staff_or_admin
from app.core.timezone import today_ist
from app.models.attendance import Attendance, AttendanceStatus
from app.models.audit_log import AuditLog
from app.models.schedule import ClassSchedule, ScheduleStatus
from app.models.staff import StaffProfile
from app.models.student import Student, StudentStaffAssignment
from app.models.user import User, UserRole
from app.schemas.attendance import (
    AttendanceAuditItem,
    AttendanceBulkRequest,
    AttendanceCreate,
    AttendanceResponse,
    AttendanceSummary,
    AttendanceUpdate,
)
from app.services.attendance_service import (
    mark_single_attendance,
    update_attendance_with_audit,
    verify_staff_access_to_student,
)
from app.services.notification_service import notify_main_admin

router = APIRouter(prefix="/attendance", tags=["Attendance Management"])


def _user_display_name(u: Optional[User]) -> Optional[str]:
    if not u:
        return None
    if u.staff_profile:
        return u.staff_profile.full_name
    if u.role == UserRole.MAIN_ADMIN.value:
        return "Main Admin"
    if u.role == UserRole.MANAGER.value:
        return "Manager"
    return u.username


def _to_attendance_response(r: Attendance) -> AttendanceResponse:
    slot_label = None
    if r.class_schedule:
        slot_label = (
            f"{r.class_schedule.start_time.strftime('%H:%M')} - "
            f"{r.class_schedule.end_time.strftime('%H:%M')}"
        )
    return AttendanceResponse(
        id=r.id,
        student_id=r.student_id,
        student_code=r.student.student_code if r.student else "",
        student_name=r.student.full_name if r.student else "",
        instrument_name=r.student.instrument.name if r.student and r.student.instrument else "",
        staff_id=r.staff_id,
        staff_name=r.staff.full_name if r.staff else "",
        class_schedule_id=r.class_schedule_id,
        schedule_slot_label=slot_label,
        attendance_date=r.attendance_date,
        status=r.status,
        remarks=r.remarks,
        marked_by_user_id=r.marked_by_user_id,
        marked_by_name=_user_display_name(r.marked_by) or "",
        updated_by_user_id=r.updated_by_user_id,
        updated_by_name=_user_display_name(r.updated_by),
        created_at=r.created_at,
        updated_at=r.updated_at,
    )


@router.get("", response_model=List[AttendanceResponse])
def list_attendance(
    attendance_date: Optional[date] = Query(default=None),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    student_id: Optional[int] = Query(default=None),
    staff_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    q = db.query(Attendance).options(
        joinedload(Attendance.student).joinedload(Student.instrument),
        joinedload(Attendance.staff),
        joinedload(Attendance.class_schedule),
        joinedload(Attendance.marked_by).joinedload(User.staff_profile),
        joinedload(Attendance.updated_by).joinedload(User.staff_profile),
    )

    if current_user.role == UserRole.STAFF.value:
        my_staff_id = current_user.staff_profile.id
        assigned_ids = (
            db.query(StudentStaffAssignment.student_id)
            .filter(
                StudentStaffAssignment.staff_id == my_staff_id,
                StudentStaffAssignment.is_active.is_(True),
            )
        )
        q = q.filter(
            (Attendance.staff_id == my_staff_id) | (Attendance.student_id.in_(assigned_ids))
        )
    elif staff_id:
        q = q.filter(Attendance.staff_id == staff_id)

    if attendance_date:
        q = q.filter(Attendance.attendance_date == attendance_date)
    if start_date:
        q = q.filter(Attendance.attendance_date >= start_date)
    if end_date:
        q = q.filter(Attendance.attendance_date <= end_date)
    if student_id:
        q = q.filter(Attendance.student_id == student_id)

    rows = q.order_by(Attendance.attendance_date.desc(), Attendance.id.desc()).all()
    return [_to_attendance_response(r) for r in rows]


@router.get("/daily-sheet", response_model=List[dict])
def get_daily_attendance_sheet(
    target_date: Optional[date] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    """Return scheduled sessions + unscheduled assigned active students for daily marking."""
    d = target_date or today_ist()

    sched_q = (
        db.query(ClassSchedule)
        .options(
            joinedload(ClassSchedule.student).joinedload(Student.instrument),
            joinedload(ClassSchedule.staff),
        )
        .filter(
            ClassSchedule.class_date == d,
            ClassSchedule.status.in_([ScheduleStatus.SCHEDULED.value, ScheduleStatus.RESCHEDULED.value]),
        )
    )
    if current_user.role == UserRole.STAFF.value:
        sched_q = sched_q.filter(ClassSchedule.staff_id == current_user.staff_profile.id)

    schedules = sched_q.order_by(ClassSchedule.start_time.asc()).all()
    existing_atts = db.query(Attendance).filter(Attendance.attendance_date == d).all()
    by_sched = {a.class_schedule_id: a for a in existing_atts if a.class_schedule_id is not None}
    by_student_nosched = {a.student_id: a for a in existing_atts if a.class_schedule_id is None}

    items: List[dict] = []
    scheduled_student_ids = set()
    for s in schedules:
        scheduled_student_ids.add(s.student_id)
        att = by_sched.get(s.id)
        items.append(
            {
                "student_id": s.student_id,
                "student_code": s.student.student_code,
                "student_name": s.student.full_name,
                "instrument_name": s.instrument.name if s.instrument else "",
                "staff_id": s.staff_id,
                "staff_name": s.staff.full_name if s.staff else "",
                "class_schedule_id": s.id,
                "slot_label": f"{s.start_time.strftime('%H:%M')} - {s.end_time.strftime('%H:%M')}",
                "attendance_id": att.id if att else None,
                "status": att.status if att else None,
                "remarks": att.remarks if att else "",
            }
        )

    # Also include active students assigned to staff who don't have a schedule on date `d`
    st_q = (
        db.query(Student)
        .options(
            joinedload(Student.instrument),
            joinedload(Student.staff_assignments).joinedload(StudentStaffAssignment.staff),
        )
        .filter(Student.status == "ACTIVE")
    )
    if current_user.role == UserRole.STAFF.value:
        my_staff_id = current_user.staff_profile.id
        assigned_ids = (
            db.query(StudentStaffAssignment.student_id)
            .filter(
                StudentStaffAssignment.staff_id == my_staff_id,
                StudentStaffAssignment.is_active.is_(True),
            )
        )
        st_q = st_q.filter(
            (Student.id.in_(assigned_ids)) | (Student.registered_by_user_id == current_user.id)
        )
    for st in st_q.order_by(Student.full_name.asc()).all():
        if st.id in scheduled_student_ids:
            continue
        active_assign = next((a for a in st.staff_assignments if a.is_active), None)
        att = by_student_nosched.get(st.id)
        items.append(
            {
                "student_id": st.id,
                "student_code": st.student_code,
                "student_name": st.full_name,
                "instrument_name": st.instrument.name if st.instrument else "",
                "staff_id": active_assign.staff_id if active_assign else None,
                "staff_name": active_assign.staff.full_name if active_assign and active_assign.staff else "Unassigned",
                "class_schedule_id": None,
                "slot_label": "Ad-hoc / No Slot",
                "attendance_id": att.id if att else None,
                "status": att.status if att else None,
                "remarks": att.remarks if att else "",
            }
        )
    return items


@router.post("", response_model=AttendanceResponse, status_code=status.HTTP_201_CREATED)
def create_attendance(
    payload: AttendanceCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    record = mark_single_attendance(
        db,
        student_id=payload.student_id,
        class_schedule_id=payload.class_schedule_id,
        attendance_date=payload.attendance_date,
        att_status=payload.status,
        remarks=payload.remarks,
        acting_user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    refreshed = (
        db.query(Attendance)
        .options(
            joinedload(Attendance.student).joinedload(Student.instrument),
            joinedload(Attendance.staff),
            joinedload(Attendance.class_schedule),
            joinedload(Attendance.marked_by).joinedload(User.staff_profile),
        )
        .filter(Attendance.id == record.id)
        .first()
    )
    return _to_attendance_response(refreshed)


@router.post("/bulk", response_model=List[AttendanceResponse], status_code=status.HTTP_201_CREATED)
def bulk_mark_attendance(
    payload: AttendanceBulkRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    created_ids: List[int] = []
    ip = get_client_ip(request)
    for item in payload.records:
        rec = mark_single_attendance(
            db,
            student_id=item.student_id,
            class_schedule_id=item.class_schedule_id,
            attendance_date=payload.attendance_date,
            att_status=item.status,
            remarks=item.remarks,
            acting_user=current_user,
            ip_address=ip,
        )
        created_ids.append(rec.id)
    db.commit()

    refreshed = (
        db.query(Attendance)
        .options(
            joinedload(Attendance.student).joinedload(Student.instrument),
            joinedload(Attendance.staff),
            joinedload(Attendance.class_schedule),
            joinedload(Attendance.marked_by).joinedload(User.staff_profile),
        )
        .filter(Attendance.id.in_(created_ids))
        .all()
    )
    return [_to_attendance_response(r) for r in refreshed]


@router.put("/{attendance_id}", response_model=AttendanceResponse)
def update_attendance(
    attendance_id: int,
    payload: AttendanceUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    rec = (
        db.query(Attendance)
        .options(
            joinedload(Attendance.student).joinedload(Student.instrument),
            joinedload(Attendance.staff),
            joinedload(Attendance.class_schedule),
            joinedload(Attendance.marked_by).joinedload(User.staff_profile),
            joinedload(Attendance.updated_by).joinedload(User.staff_profile),
        )
        .filter(Attendance.id == attendance_id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attendance record not found")

    update_attendance_with_audit(
        db,
        record=rec,
        new_status=payload.status,
        new_remarks=payload.remarks,
        reason=payload.reason,
        acting_user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(rec)
    return _to_attendance_response(rec)


@router.get("/{attendance_id}/audit", response_model=List[AttendanceAuditItem])
def get_attendance_audit(
    attendance_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    rec = db.query(Attendance).options(joinedload(Attendance.student)).filter(Attendance.id == attendance_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attendance record not found")
    verify_staff_access_to_student(db, user=current_user, student=rec.student, schedule=rec.class_schedule)

    logs = (
        db.query(AuditLog)
        .options(joinedload(AuditLog.actor).joinedload(User.staff_profile))
        .filter(AuditLog.entity_type == "attendance", AuditLog.entity_id == attendance_id)
        .order_by(AuditLog.created_at.desc())
        .all()
    )
    return [
        AttendanceAuditItem(
            id=log.id,
            action=log.action,
            actor_name=_user_display_name(log.actor) or "System",
            old_values=log.old_values,
            new_values=log.new_values,
            reason=log.reason,
            created_at=log.created_at,
        )
        for log in logs
    ]


@router.get("/student/{student_id}/summary", response_model=AttendanceSummary)
def get_student_attendance_summary(
    student_id: int,
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    verify_staff_access_to_student(db, user=current_user, student=student)

    q = db.query(Attendance).filter(Attendance.student_id == student_id)
    if start_date:
        q = q.filter(Attendance.attendance_date >= start_date)
    if end_date:
        q = q.filter(Attendance.attendance_date <= end_date)
    recs = q.all()
    tot = len(recs)
    pres = sum(1 for r in recs if r.status == AttendanceStatus.PRESENT.value)
    abs_c = sum(1 for r in recs if r.status == AttendanceStatus.ABSENT.value)
    late = sum(1 for r in recs if r.status == AttendanceStatus.LATE.value)
    leave = sum(1 for r in recs if r.status == AttendanceStatus.LEAVE.value)
    pct = round(((pres + late) / tot) * 100, 1) if tot else 0.0
    return AttendanceSummary(
        total_classes=tot,
        present=pres,
        absent=abs_c,
        late=late,
        leave=leave,
        attendance_percentage=pct,
    )


@router.get("/staff-report", response_model=List[dict])
def get_staff_attendance_report(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_main_admin),
):
    staff_list = db.query(StaffProfile).order_by(StaffProfile.full_name.asc()).all()
    results = []
    for sp in staff_list:
        q = db.query(Attendance).filter(Attendance.staff_id == sp.id)
        if start_date:
            q = q.filter(Attendance.attendance_date >= start_date)
        if end_date:
            q = q.filter(Attendance.attendance_date <= end_date)
        recs = q.all()
        tot = len(recs)
        pres = sum(1 for r in recs if r.status == AttendanceStatus.PRESENT.value)
        late = sum(1 for r in recs if r.status == AttendanceStatus.LATE.value)
        abs_c = sum(1 for r in recs if r.status == AttendanceStatus.ABSENT.value)
        leave = sum(1 for r in recs if r.status == AttendanceStatus.LEAVE.value)
        pct = round(((pres + late) / tot) * 100, 1) if tot else 0.0
        results.append(
            {
                "staff_id": sp.id,
                "staff_code": sp.staff_code,
                "staff_name": sp.full_name,
                "total": tot,
                "present": pres,
                "late": late,
                "absent": abs_c,
                "leave": leave,
                "attendance_percentage": pct,
            }
        )
    return results


@router.post("/check-incomplete", status_code=status.HTTP_200_OK)
def check_incomplete_attendance(
    target_date: Optional[date] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_main_admin),
):
    d = target_date or today_ist()
    scheduled = (
        db.query(ClassSchedule)
        .filter(
            ClassSchedule.class_date == d,
            ClassSchedule.status.in_([ScheduleStatus.SCHEDULED.value, ScheduleStatus.RESCHEDULED.value]),
        )
        .all()
    )
    marked_sched_ids = {
        row[0]
        for row in db.query(Attendance.class_schedule_id)
        .filter(Attendance.attendance_date == d, Attendance.class_schedule_id.isnot(None))
        .all()
    }
    pending = [s for s in scheduled if s.id not in marked_sched_ids]
    if pending:
        notify_main_admin(
            db,
            title="Incomplete Attendance Alert",
            message=f"{len(pending)} scheduled class(es) on {d.isoformat()} still have unmarked attendance.",
            category="ATTENDANCE_INCOMPLETE",
            entity_type="attendance",
            entity_id=None,
        )
        db.commit()
    return {"date": d.isoformat(), "scheduled_count": len(scheduled), "pending_count": len(pending)}
