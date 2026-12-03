from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_client_ip, require_staff_or_admin
from app.models.audit_log import AuditLog
from app.models.entry_exit import EntryExitStatus, StudentEntryExit
from app.models.student import Student, StudentStaffAssignment
from app.models.user import User, UserRole
from app.schemas.entry_exit import (
    CheckInRequest,
    CheckOutRequest,
    EntryExitCorrectionRequest,
    EntryExitResponse,
)
from app.services.attendance_service import verify_staff_access_to_student
from app.services.entry_exit_service import (
    check_in_student,
    check_out_student,
    compute_elapsed_and_overstay,
    correct_entry_exit_record,
)

router = APIRouter(prefix="/entry-exit", tags=["Student Entry & Exit"])


def _user_name(u: Optional[User]) -> Optional[str]:
    if not u:
        return None
    if u.staff_profile:
        return u.staff_profile.full_name
    if u.role == UserRole.MAIN_ADMIN.value:
        return "Main Admin"
    if u.role == UserRole.MANAGER.value:
        return "Manager"
    return u.username


def _to_entry_exit_response(r: StudentEntryExit) -> EntryExitResponse:
    elapsed, overstay = compute_elapsed_and_overstay(r)
    active_assign = next((a for a in r.student.staff_assignments if a.is_active), None) if r.student else None
    slot_label = None
    if r.class_schedule:
        slot_label = (
            f"{r.class_schedule.start_time.strftime('%H:%M')} - "
            f"{r.class_schedule.end_time.strftime('%H:%M')}"
        )
    return EntryExitResponse(
        id=r.id,
        student_id=r.student_id,
        student_code=r.student.student_code if r.student else "",
        student_name=r.student.full_name if r.student else "",
        instrument_name=r.student.instrument.name if r.student and r.student.instrument else "",
        assigned_staff_name=active_assign.staff.full_name if active_assign and active_assign.staff else None,
        class_schedule_id=r.class_schedule_id,
        assigned_slot_label=slot_label,
        entry_date=r.entry_date,
        in_time=r.in_time,
        out_time=r.out_time,
        duration_minutes=r.duration_minutes,
        expected_duration_minutes=r.expected_duration_minutes,
        elapsed_minutes=elapsed,
        is_overstay=overstay,
        status=r.status,
        recorded_in_by_name=_user_name(r.recorded_in_by) or "",
        recorded_out_by_name=_user_name(r.recorded_out_by),
        correction_reason=r.correction_reason,
        corrected_by_name=_user_name(r.corrected_by),
        corrected_at=r.corrected_at,
        created_at=r.created_at,
        updated_at=r.updated_at,
    )


def _base_query(db: Session, current_user: User):
    q = db.query(StudentEntryExit).options(
        joinedload(StudentEntryExit.student).joinedload(Student.instrument),
        joinedload(StudentEntryExit.student)
        .joinedload(Student.staff_assignments)
        .joinedload(StudentStaffAssignment.staff),
        joinedload(StudentEntryExit.class_schedule),
        joinedload(StudentEntryExit.recorded_in_by).joinedload(User.staff_profile),
        joinedload(StudentEntryExit.recorded_out_by).joinedload(User.staff_profile),
        joinedload(StudentEntryExit.corrected_by).joinedload(User.staff_profile),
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
        q = q.join(StudentEntryExit.student).filter(
            (Student.id.in_(assigned_ids))
            | (Student.registered_by_user_id == current_user.id)
        )
    return q


@router.get("", response_model=List[EntryExitResponse])
def list_entry_exit_records(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    student_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    q = _base_query(db, current_user)
    if start_date:
        q = q.filter(StudentEntryExit.entry_date >= start_date)
    if end_date:
        q = q.filter(StudentEntryExit.entry_date <= end_date)
    if status_filter:
        q = q.filter(StudentEntryExit.status == status_filter)
    if student_id:
        q = q.filter(StudentEntryExit.student_id == student_id)
    rows = q.order_by(StudentEntryExit.in_time.desc()).all()
    return [_to_entry_exit_response(r) for r in rows]


@router.get("/currently-inside", response_model=List[EntryExitResponse])
def list_currently_inside(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    rows = (
        _base_query(db, current_user)
        .filter(StudentEntryExit.status == EntryExitStatus.CHECKED_IN.value)
        .order_by(StudentEntryExit.in_time.asc())
        .all()
    )
    return [_to_entry_exit_response(r) for r in rows]


@router.post("/check-in", response_model=EntryExitResponse, status_code=status.HTTP_201_CREATED)
def student_check_in(
    payload: CheckInRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    entry = check_in_student(
        db,
        student_id=payload.student_id,
        class_schedule_id=payload.class_schedule_id,
        acting_user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    refreshed = _base_query(db, current_user).filter(StudentEntryExit.id == entry.id).first()
    return _to_entry_exit_response(refreshed)


@router.post("/check-out", response_model=EntryExitResponse)
def student_check_out(
    payload: CheckOutRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    entry = check_out_student(
        db,
        student_id=payload.student_id,
        acting_user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    refreshed = _base_query(db, current_user).filter(StudentEntryExit.id == entry.id).first()
    return _to_entry_exit_response(refreshed)


@router.put("/{record_id}/correct", response_model=EntryExitResponse)
def correct_entry_exit(
    record_id: int,
    payload: EntryExitCorrectionRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    rec = db.query(StudentEntryExit).options(joinedload(StudentEntryExit.student)).filter(StudentEntryExit.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entry/exit record not found")

    verify_staff_access_to_student(db, user=current_user, student=rec.student, schedule=rec.class_schedule)
    correct_entry_exit_record(
        db,
        record=rec,
        in_time=payload.in_time,
        out_time=payload.out_time,
        reason=payload.reason,
        acting_user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    refreshed = _base_query(db, current_user).filter(StudentEntryExit.id == rec.id).first()
    return _to_entry_exit_response(refreshed)


@router.get("/{record_id}/audit", response_model=List[dict])
def get_entry_exit_audit(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    rec = db.query(StudentEntryExit).options(joinedload(StudentEntryExit.student)).filter(StudentEntryExit.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entry/exit record not found")
    verify_staff_access_to_student(db, user=current_user, student=rec.student, schedule=rec.class_schedule)

    logs = (
        db.query(AuditLog)
        .options(joinedload(AuditLog.actor).joinedload(User.staff_profile))
        .filter(AuditLog.entity_type == "student_entry_exit", AuditLog.entity_id == record_id)
        .order_by(AuditLog.created_at.desc())
        .all()
    )
    return [
        {
            "id": l.id,
            "action": l.action,
            "actor_name": _user_name(l.actor) or "System",
            "old_values": l.old_values,
            "new_values": l.new_values,
            "reason": l.reason,
            "created_at": l.created_at,
        }
        for l in logs
    ]
