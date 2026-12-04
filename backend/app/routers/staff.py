from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_client_ip, require_main_admin, require_staff_or_admin
from app.core.security import hash_password
from app.models.attendance import Attendance, AttendanceStatus
from app.models.entry_exit import StudentEntryExit
from app.models.schedule import ClassSchedule
from app.models.staff import StaffProfile, StaffStatus
from app.models.student import Student, StudentStaffAssignment
from app.models.user import User, UserRole
from app.schemas.staff import (
    StaffAttendanceStats,
    StaffCreate,
    StaffDetailResponse,
    StaffResetPassword,
    StaffResponse,
    StaffStatusUpdate,
    StaffUpdate,
)
from app.services.audit_service import log_audit
from app.services.notification_service import notify_main_admin

router = APIRouter(prefix="/staff", tags=["Staff Management"])


def _generate_staff_code(db: Session, role: str = "STAFF") -> str:
    prefix = "MGR" if role == UserRole.MANAGER.value else "STF"
    max_id = db.query(func.coalesce(func.max(StaffProfile.id), 0)).scalar() or 0
    candidate_num = max_id + 1
    while True:
        code = f"{prefix}-{candidate_num:04d}"
        exists = db.query(StaffProfile.id).filter(StaffProfile.staff_code == code).first()
        if not exists:
            return code
        candidate_num += 1


def _to_staff_response(db: Session, sp: StaffProfile) -> StaffResponse:
    assigned_count = (
        db.query(func.count(StudentStaffAssignment.id))
        .filter(
            StudentStaffAssignment.staff_id == sp.id,
            StudentStaffAssignment.is_active.is_(True),
        )
        .scalar()
        or 0
    )
    return StaffResponse(
        id=sp.id,
        user_id=sp.user_id,
        staff_code=sp.staff_code,
        full_name=sp.full_name,
        email=sp.user.email,
        phone=sp.phone,
        address=sp.address,
        profile_picture_url=sp.profile_picture_url,
        specializations=sp.specializations or [],
        joining_date=sp.joining_date,
        status=sp.status,
        username=sp.user.username,
        role=sp.user.role,
        is_active=sp.user.is_active,
        assigned_student_count=assigned_count,
        created_at=sp.created_at,
        updated_at=sp.updated_at,
    )


def _ensure_can_manage_target(actor: User, target_sp: StaffProfile) -> None:
    if actor.role == UserRole.MANAGER.value and target_sp.user.role != UserRole.STAFF.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Managers can only view and manage Staff accounts",
        )


@router.get("/directory", response_model=List[dict])
def list_staff_directory(
    db: Session = Depends(get_db),
    _: User = Depends(require_staff_or_admin),
):
    """Minimal active staff directory for dropdown filters (accessible to staff, manager & admin)."""
    rows = (
        db.query(StaffProfile)
        .join(StaffProfile.user)
        .filter(
            StaffProfile.status == StaffStatus.ACTIVE.value,
            User.role == UserRole.STAFF.value,
        )
        .order_by(StaffProfile.full_name.asc())
        .all()
    )
    return [
        {
            "id": r.id,
            "staff_code": r.staff_code,
            "full_name": r.full_name,
            "specializations": r.specializations or [],
        }
        for r in rows
    ]


@router.get("", response_model=List[StaffResponse])
def list_staff(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_main_admin),
):
    q = (
        db.query(StaffProfile)
        .join(StaffProfile.user)
        .options(joinedload(StaffProfile.user))
    )
    if current_user.role == UserRole.MANAGER.value:
        q = q.filter(User.role == UserRole.STAFF.value)
    if status_filter:
        q = q.filter(StaffProfile.status == status_filter)
    if search:
        pattern = f"%{search.strip()}%"
        q = q.filter(
            (StaffProfile.full_name.ilike(pattern))
            | (StaffProfile.staff_code.ilike(pattern))
            | (User.username.ilike(pattern))
            | (User.email.ilike(pattern))
        )
    items = q.order_by(StaffProfile.id.asc()).all()
    return [_to_staff_response(db, sp) for sp in items]


@router.post("", response_model=StaffResponse, status_code=status.HTTP_201_CREATED)
def create_staff(
    payload: StaffCreate,
    request: Request,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_main_admin),
):
    if admin_user.role == UserRole.MANAGER.value and payload.role != UserRole.STAFF.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Main Admin can create Manager accounts",
        )
    if db.query(User).filter(func.lower(User.username) == payload.username.lower()).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username is already taken")
    if db.query(User).filter(func.lower(User.email) == payload.email.lower()).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")

    user = User(
        username=payload.username.strip(),
        email=payload.email.strip().lower(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.flush()

    staff = StaffProfile(
        user_id=user.id,
        staff_code=_generate_staff_code(db, payload.role),
        full_name=payload.full_name.strip(),
        phone=payload.phone.strip(),
        address=payload.address.strip(),
        profile_picture_url=payload.profile_picture_url,
        specializations=payload.specializations,
        joining_date=payload.joining_date,
        status=StaffStatus.ACTIVE.value,
    )
    db.add(staff)
    db.flush()

    notify_main_admin(
        db,
        title="Staff Account Created",
        message=f"Staff account '{staff.full_name}' ({staff.staff_code}) was created.",
        category="STAFF_CREATED",
        entity_type="staff_profile",
        entity_id=staff.id,
    )
    log_audit(
        db,
        actor_user_id=admin_user.id,
        action="STAFF_CREATED",
        entity_type="staff_profile",
        entity_id=staff.id,
        new_values={"staff_code": staff.staff_code, "full_name": staff.full_name, "username": user.username},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(staff)
    return _to_staff_response(db, staff)


@router.get("/{staff_id}", response_model=StaffDetailResponse)
def get_staff_detail(
    staff_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_main_admin),
):
    sp = (
        db.query(StaffProfile)
        .options(joinedload(StaffProfile.user))
        .filter(StaffProfile.id == staff_id)
        .first()
    )
    if not sp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Staff member not found")
    _ensure_can_manage_target(current_user, sp)

    base = _to_staff_response(db, sp)
    records = db.query(Attendance).filter(Attendance.staff_id == sp.id).all()
    total = len(records)
    pres = sum(1 for r in records if r.status == AttendanceStatus.PRESENT.value)
    abs_c = sum(1 for r in records if r.status == AttendanceStatus.ABSENT.value)
    late = sum(1 for r in records if r.status == AttendanceStatus.LATE.value)
    leave = sum(1 for r in records if r.status == AttendanceStatus.LEAVE.value)
    pct = round(((pres + late) / total) * 100, 1) if total else 0.0

    return StaffDetailResponse(
        **base.model_dump(),
        attendance_stats=StaffAttendanceStats(
            total_records=total,
            present_count=pres,
            absent_count=abs_c,
            late_count=late,
            leave_count=leave,
            attendance_percentage=pct,
        ),
    )


@router.put("/{staff_id}", response_model=StaffResponse)
def update_staff(
    staff_id: int,
    payload: StaffUpdate,
    request: Request,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_main_admin),
):
    sp = (
        db.query(StaffProfile)
        .options(joinedload(StaffProfile.user))
        .filter(StaffProfile.id == staff_id)
        .first()
    )
    if not sp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Staff member not found")
    _ensure_can_manage_target(admin_user, sp)
    if admin_user.role == UserRole.MANAGER.value and payload.role is not None and payload.role != UserRole.STAFF.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Main Admin can promote or change Manager roles",
        )

    if payload.email and payload.email.lower() != sp.user.email.lower():
        conflict = db.query(User).filter(func.lower(User.email) == payload.email.lower(), User.id != sp.user_id).first()
        if conflict:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already in use")
        sp.user.email = payload.email.lower()

    if payload.full_name is not None:
        sp.full_name = payload.full_name.strip()
    if payload.phone is not None:
        sp.phone = payload.phone.strip()
    if payload.address is not None:
        sp.address = payload.address.strip()
    if payload.profile_picture_url is not None:
        sp.profile_picture_url = payload.profile_picture_url
    if payload.specializations is not None:
        sp.specializations = payload.specializations
    if payload.joining_date is not None:
        sp.joining_date = payload.joining_date
    if payload.role is not None:
        sp.user.role = payload.role

    log_audit(
        db,
        actor_user_id=admin_user.id,
        action="STAFF_UPDATED",
        entity_type="staff_profile",
        entity_id=sp.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(sp)
    return _to_staff_response(db, sp)


@router.patch("/{staff_id}/status", response_model=StaffResponse)
def update_staff_status(
    staff_id: int,
    payload: StaffStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_main_admin),
):
    sp = (
        db.query(StaffProfile)
        .options(joinedload(StaffProfile.user))
        .filter(StaffProfile.id == staff_id)
        .first()
    )
    if not sp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Staff member not found")
    _ensure_can_manage_target(admin_user, sp)

    old_status = sp.status
    sp.status = payload.status
    sp.user.is_active = payload.status == StaffStatus.ACTIVE.value

    log_audit(
        db,
        actor_user_id=admin_user.id,
        action="STAFF_STATUS_CHANGED",
        entity_type="staff_profile",
        entity_id=sp.id,
        old_values={"status": old_status},
        new_values={"status": payload.status},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(sp)
    return _to_staff_response(db, sp)


@router.post("/{staff_id}/reset-password", status_code=status.HTTP_200_OK)
def reset_staff_password(
    staff_id: int,
    payload: StaffResetPassword,
    request: Request,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_main_admin),
):
    sp = (
        db.query(StaffProfile)
        .options(joinedload(StaffProfile.user))
        .filter(StaffProfile.id == staff_id)
        .first()
    )
    if not sp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Staff member not found")
    _ensure_can_manage_target(admin_user, sp)

    sp.user.password_hash = hash_password(payload.new_password)
    log_audit(
        db,
        actor_user_id=admin_user.id,
        action="STAFF_PASSWORD_RESET",
        entity_type="staff_profile",
        entity_id=sp.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": f"Password reset successfully for {sp.full_name}"}


@router.delete("/{staff_id}", status_code=status.HTTP_200_OK)
def delete_staff(
    staff_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_main_admin),
):
    sp = (
        db.query(StaffProfile)
        .options(joinedload(StaffProfile.user))
        .filter(StaffProfile.id == staff_id)
        .first()
    )
    if not sp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Staff member not found")
    _ensure_can_manage_target(admin_user, sp)

    if sp.status != StaffStatus.INACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Staff member must be deactivated (INACTIVE) before deleting.",
        )

    user = sp.user
    staff_code = sp.staff_code

    # Reassign user creator/recorder references so User deletion respects RESTRICT FKs
    db.query(Student).filter(Student.registered_by_user_id == user.id).update(
        {Student.registered_by_user_id: admin_user.id}, synchronize_session=False
    )
    db.query(StudentStaffAssignment).filter(StudentStaffAssignment.assigned_by_user_id == user.id).update(
        {StudentStaffAssignment.assigned_by_user_id: admin_user.id}, synchronize_session=False
    )
    db.query(ClassSchedule).filter(ClassSchedule.created_by_user_id == user.id).update(
        {ClassSchedule.created_by_user_id: admin_user.id}, synchronize_session=False
    )
    db.query(Attendance).filter(Attendance.marked_by_user_id == user.id).update(
        {Attendance.marked_by_user_id: admin_user.id}, synchronize_session=False
    )
    db.query(StudentEntryExit).filter(StudentEntryExit.recorded_in_by_user_id == user.id).update(
        {StudentEntryExit.recorded_in_by_user_id: admin_user.id}, synchronize_session=False
    )

    # Remove staff profile dependent assignments, attendance, and schedules before deleting profile
    db.query(StudentStaffAssignment).filter(StudentStaffAssignment.staff_id == sp.id).delete(
        synchronize_session=False
    )
    db.query(Attendance).filter(Attendance.staff_id == sp.id).delete(synchronize_session=False)
    db.query(ClassSchedule).filter(ClassSchedule.staff_id == sp.id).delete(synchronize_session=False)
    db.flush()

    db.delete(sp)
    db.flush()
    db.delete(user)
    log_audit(
        db,
        actor_user_id=admin_user.id,
        action="STAFF_DELETED",
        entity_type="staff_profile",
        entity_id=staff_id,
        old_values={"staff_code": staff_code},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": f"Staff {staff_code} deleted successfully"}


@router.get("/{staff_id}/students", response_model=List[dict])
def get_staff_students(
    staff_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_main_admin),
):
    sp = (
        db.query(StaffProfile)
        .options(joinedload(StaffProfile.user))
        .filter(StaffProfile.id == staff_id)
        .first()
    )
    if not sp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Staff member not found")
    _ensure_can_manage_target(current_user, sp)

    assignments = (
        db.query(StudentStaffAssignment)
        .options(joinedload(StudentStaffAssignment.student).joinedload(Student.instrument))
        .filter(
            StudentStaffAssignment.staff_id == staff_id,
            StudentStaffAssignment.is_active.is_(True),
        )
        .all()
    )
    return [
        {
            "id": a.student.id,
            "student_code": a.student.student_code,
            "full_name": a.student.full_name,
            "instrument_name": a.student.instrument.name if a.student.instrument else "",
            "skill_level": a.student.skill_level,
            "status": a.student.status,
            "phone": a.student.phone,
            "assigned_at": a.assigned_at,
        }
        for a in assignments
        if a.student
    ]
