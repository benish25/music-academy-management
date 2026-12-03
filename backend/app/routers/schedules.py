from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_client_ip, require_main_admin, require_staff_or_admin
from app.models.schedule import ClassSchedule, ScheduleStatus
from app.models.staff import StaffProfile
from app.models.student import Student
from app.models.user import User, UserRole
from app.schemas.schedule import ScheduleCreate, ScheduleResponse, ScheduleUpdate
from app.services.audit_service import log_audit
from app.services.notification_service import notify_main_admin, notify_user
from app.services.schedule_service import (
    ACTIVE_SCHEDULE_STATUSES,
    compute_duration_minutes,
    create_schedules_with_validation,
    validate_schedule_slot,
)

router = APIRouter(prefix="/schedules", tags=["Class Schedules"])


def _to_schedule_response(db: Session, sched: ClassSchedule) -> ScheduleResponse:
    booked = (
        db.query(func.count(ClassSchedule.id))
        .filter(
            ClassSchedule.staff_id == sched.staff_id,
            ClassSchedule.class_date == sched.class_date,
            ClassSchedule.start_time == sched.start_time,
            ClassSchedule.end_time == sched.end_time,
            ClassSchedule.instrument_id == sched.instrument_id,
            ClassSchedule.status.in_(ACTIVE_SCHEDULE_STATUSES),
        )
        .scalar()
        or 1
    )
    return ScheduleResponse(
        id=sched.id,
        student_id=sched.student_id,
        student_code=sched.student.student_code if sched.student else "",
        student_name=sched.student.full_name if sched.student else "",
        instrument_id=sched.instrument_id,
        instrument_name=sched.instrument.name if sched.instrument else "",
        staff_id=sched.staff_id,
        staff_code=sched.staff.staff_code if sched.staff else "",
        staff_name=sched.staff.full_name if sched.staff else "",
        class_date=sched.class_date,
        start_time=sched.start_time,
        end_time=sched.end_time,
        duration_minutes=sched.duration_minutes,
        class_mode=sched.class_mode,
        recurrence_type=sched.recurrence_type,
        recurrence_days=sched.recurrence_days or [],
        recurrence_group_id=sched.recurrence_group_id,
        class_capacity=sched.class_capacity,
        booked_count=booked,
        status=sched.status,
        notes=sched.notes,
        created_at=sched.created_at,
        updated_at=sched.updated_at,
    )


@router.get("", response_model=List[ScheduleResponse])
def list_schedules(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    staff_id: Optional[int] = Query(default=None),
    instrument_id: Optional[int] = Query(default=None),
    student_id: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    class_mode: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    q = db.query(ClassSchedule).options(
        joinedload(ClassSchedule.student),
        joinedload(ClassSchedule.instrument),
        joinedload(ClassSchedule.staff),
    )

    # Staff can only view their students' / own assigned schedules
    if current_user.role == UserRole.STAFF.value:
        if not current_user.staff_profile:
            return []
        q = q.filter(ClassSchedule.staff_id == current_user.staff_profile.id)
    elif staff_id:
        q = q.filter(ClassSchedule.staff_id == staff_id)

    if start_date:
        q = q.filter(ClassSchedule.class_date >= start_date)
    if end_date:
        q = q.filter(ClassSchedule.class_date <= end_date)
    if instrument_id:
        q = q.filter(ClassSchedule.instrument_id == instrument_id)
    if student_id:
        q = q.filter(ClassSchedule.student_id == student_id)
    if status_filter:
        q = q.filter(ClassSchedule.status == status_filter)
    if class_mode:
        q = q.filter(ClassSchedule.class_mode == class_mode)

    rows = q.order_by(ClassSchedule.class_date.asc(), ClassSchedule.start_time.asc()).all()
    return [_to_schedule_response(db, r) for r in rows]


@router.post("", response_model=List[ScheduleResponse], status_code=status.HTTP_201_CREATED)
def create_schedule(
    payload: ScheduleCreate,
    request: Request,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_main_admin),
):
    created = create_schedules_with_validation(
        db,
        student_id=payload.student_id,
        instrument_id=payload.instrument_id,
        staff_id=payload.staff_id,
        class_date=payload.class_date,
        start_time=payload.start_time,
        end_time=payload.end_time,
        class_mode=payload.class_mode,
        recurrence_type=payload.recurrence_type,
        recurrence_days=payload.recurrence_days,
        recurrence_end_date=payload.recurrence_end_date,
        class_capacity=payload.class_capacity,
        notes=payload.notes,
        created_by_user_id=admin_user.id,
    )

    staff = db.query(StaffProfile).filter(StaffProfile.id == payload.staff_id).first()
    student = db.query(Student).filter(Student.id == payload.student_id).first()
    if staff:
        notify_user(
            db,
            recipient_user_id=staff.user_id,
            title="Daily Schedule Updated",
            message=(
                f"{len(created)} class session(s) scheduled for {student.full_name} starting "
                f"{payload.class_date.isoformat()} ({payload.start_time.strftime('%H:%M')} - {payload.end_time.strftime('%H:%M')})."
            ),
            category="SCHEDULE_UPDATED",
            entity_type="class_schedule",
            entity_id=created[0].id,
        )
    notify_main_admin(
        db,
        title="Schedule Allocated",
        message=f"Allocated {len(created)} class slot(s) for {student.full_name} with {staff.full_name}.",
        category="SCHEDULE_CHANGED",
        entity_type="class_schedule",
        entity_id=created[0].id,
    )
    log_audit(
        db,
        actor_user_id=admin_user.id,
        action="SCHEDULE_CREATED",
        entity_type="class_schedule",
        entity_id=created[0].id,
        new_values={"count": len(created), "student_id": payload.student_id, "staff_id": payload.staff_id},
        ip_address=get_client_ip(request),
    )
    db.commit()

    ids = [c.id for c in created]
    refreshed = (
        db.query(ClassSchedule)
        .options(
            joinedload(ClassSchedule.student),
            joinedload(ClassSchedule.instrument),
            joinedload(ClassSchedule.staff),
        )
        .filter(ClassSchedule.id.in_(ids))
        .order_by(ClassSchedule.class_date.asc(), ClassSchedule.start_time.asc())
        .all()
    )
    return [_to_schedule_response(db, r) for r in refreshed]


@router.put("/{schedule_id}", response_model=ScheduleResponse)
def update_schedule(
    schedule_id: int,
    payload: ScheduleUpdate,
    request: Request,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_main_admin),
):
    sched = (
        db.query(ClassSchedule)
        .options(
            joinedload(ClassSchedule.student),
            joinedload(ClassSchedule.instrument),
            joinedload(ClassSchedule.staff),
        )
        .filter(ClassSchedule.id == schedule_id)
        .first()
    )
    if not sched:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found")

    old_values = {
        "class_date": sched.class_date.isoformat(),
        "start_time": sched.start_time.strftime("%H:%M"),
        "end_time": sched.end_time.strftime("%H:%M"),
        "staff_id": sched.staff_id,
        "status": sched.status,
    }

    new_student_id = payload.student_id if payload.student_id is not None else sched.student_id
    new_instrument_id = payload.instrument_id if payload.instrument_id is not None else sched.instrument_id
    new_staff_id = payload.staff_id if payload.staff_id is not None else sched.staff_id
    new_date = payload.class_date if payload.class_date is not None else sched.class_date
    new_start = payload.start_time if payload.start_time is not None else sched.start_time
    new_end = payload.end_time if payload.end_time is not None else sched.end_time
    new_capacity = payload.class_capacity if payload.class_capacity is not None else sched.class_capacity
    new_status = payload.status if payload.status is not None else sched.status

    if new_status in ACTIVE_SCHEDULE_STATUSES:
        validate_schedule_slot(
            db,
            student_id=new_student_id,
            staff_id=new_staff_id,
            instrument_id=new_instrument_id,
            class_date=new_date,
            start_time=new_start,
            end_time=new_end,
            class_capacity=new_capacity,
            exclude_schedule_id=sched.id,
        )

    sched.student_id = new_student_id
    sched.instrument_id = new_instrument_id
    sched.staff_id = new_staff_id
    sched.class_date = new_date
    sched.start_time = new_start
    sched.end_time = new_end
    sched.duration_minutes = compute_duration_minutes(new_start, new_end)
    sched.class_capacity = new_capacity
    sched.status = new_status
    if payload.class_mode is not None:
        sched.class_mode = payload.class_mode
    if payload.notes is not None:
        sched.notes = payload.notes

    staff = db.query(StaffProfile).filter(StaffProfile.id == new_staff_id).first()
    student = db.query(Student).filter(Student.id == new_student_id).first()
    if staff:
        notify_user(
            db,
            recipient_user_id=staff.user_id,
            title="Student Time Slot Changed",
            message=(
                f"Class schedule for {student.full_name} updated to {new_date.isoformat()} "
                f"({new_start.strftime('%H:%M')} - {new_end.strftime('%H:%M')}) [{new_status}]."
            ),
            category="TIME_SLOT_CHANGED",
            entity_type="class_schedule",
            entity_id=sched.id,
        )
    notify_main_admin(
        db,
        title="Schedule Updated",
        message=f"Class schedule #{sched.id} for {student.full_name} updated ({new_status}).",
        category="SCHEDULE_CHANGED",
        entity_type="class_schedule",
        entity_id=sched.id,
    )
    log_audit(
        db,
        actor_user_id=admin_user.id,
        action="SCHEDULE_UPDATED",
        entity_type="class_schedule",
        entity_id=sched.id,
        old_values=old_values,
        new_values={
            "class_date": new_date.isoformat(),
            "start_time": new_start.strftime("%H:%M"),
            "end_time": new_end.strftime("%H:%M"),
            "staff_id": new_staff_id,
            "status": new_status,
        },
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(sched)
    return _to_schedule_response(db, sched)


@router.post("/{schedule_id}/cancel", response_model=ScheduleResponse)
def cancel_schedule(
    schedule_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_main_admin),
):
    sched = (
        db.query(ClassSchedule)
        .options(
            joinedload(ClassSchedule.student),
            joinedload(ClassSchedule.instrument),
            joinedload(ClassSchedule.staff),
        )
        .filter(ClassSchedule.id == schedule_id)
        .first()
    )
    if not sched:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found")

    sched.status = ScheduleStatus.CANCELLED.value
    if sched.staff:
        notify_user(
            db,
            recipient_user_id=sched.staff.user_id,
            title="Class Cancelled",
            message=f"Class on {sched.class_date.isoformat()} ({sched.start_time.strftime('%H:%M')}) for {sched.student.full_name} was cancelled.",
            category="TIME_SLOT_CHANGED",
            entity_type="class_schedule",
            entity_id=sched.id,
        )
    notify_main_admin(
        db,
        title="Class Cancelled",
        message=f"Cancelled class #{sched.id} for {sched.student.full_name}.",
        category="SCHEDULE_CHANGED",
        entity_type="class_schedule",
        entity_id=sched.id,
    )
    log_audit(
        db,
        actor_user_id=admin_user.id,
        action="SCHEDULE_CANCELLED",
        entity_type="class_schedule",
        entity_id=sched.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(sched)
    return _to_schedule_response(db, sched)
