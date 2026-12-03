from datetime import date, datetime, time, timedelta
from typing import List, Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.instrument import Instrument
from app.models.schedule import ClassSchedule, RecurrenceType, ScheduleStatus
from app.models.staff import StaffProfile, StaffStatus
from app.models.student import Student, StudentStatus

WEEKDAY_MAP = {
    "MON": 0,
    "TUE": 1,
    "WED": 2,
    "THU": 3,
    "FRI": 4,
    "SAT": 5,
    "SUN": 6,
}

ACTIVE_SCHEDULE_STATUSES = (
    ScheduleStatus.SCHEDULED.value,
    ScheduleStatus.RESCHEDULED.value,
)


def compute_duration_minutes(start_t: time, end_t: time) -> int:
    dt_start = datetime.combine(date(2000, 1, 1), start_t)
    dt_end = datetime.combine(date(2000, 1, 1), end_t)
    return int((dt_end - dt_start).total_seconds() // 60)


def expand_recurrence_dates(
    start_date: date,
    recurrence_type: str,
    recurrence_days: List[str],
    recurrence_end_date: Optional[date],
) -> List[date]:
    if recurrence_type == RecurrenceType.NONE.value:
        return [start_date]

    end_d = recurrence_end_date or (start_date + timedelta(days=27))
    if (end_d - start_date).days > 180:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Recurring schedules cannot span more than 180 days at once",
        )

    dates: List[date] = []
    cur = start_date
    if recurrence_type == RecurrenceType.DAILY.value:
        while cur <= end_d:
            dates.append(cur)
            cur += timedelta(days=1)
    elif recurrence_type == RecurrenceType.WEEKDAYS.value:
        target_weekdays = set()
        for day_code in recurrence_days:
            key = day_code.strip().upper()[:3]
            if key not in WEEKDAY_MAP:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid weekday code '{day_code}'. Use MON, TUE, WED, THU, FRI, SAT, SUN.",
                )
            target_weekdays.add(WEEKDAY_MAP[key])
        while cur <= end_d:
            if cur.weekday() in target_weekdays:
                dates.append(cur)
            cur += timedelta(days=1)
        if not dates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No matching dates found in the selected recurrence range",
            )
    return dates


def validate_schedule_slot(
    db: Session,
    *,
    student_id: int,
    staff_id: int,
    instrument_id: int,
    class_date: date,
    start_time: time,
    end_time: time,
    class_capacity: int,
    exclude_schedule_id: Optional[int] = None,
) -> None:
    if end_time <= start_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Class end time must be strictly after start time",
        )

    # 1. Prevent conflicting student schedules on the same date & overlapping time
    student_q = db.query(ClassSchedule).filter(
        ClassSchedule.student_id == student_id,
        ClassSchedule.class_date == class_date,
        ClassSchedule.status.in_(ACTIVE_SCHEDULE_STATUSES),
        ClassSchedule.start_time < end_time,
        ClassSchedule.end_time > start_time,
    )
    if exclude_schedule_id is not None:
        student_q = student_q.filter(ClassSchedule.id != exclude_schedule_id)
    student_conflict = student_q.first()
    if student_conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Scheduling conflict: Student already has a class on {class_date.isoformat()} "
                f"from {student_conflict.start_time.strftime('%H:%M')} to "
                f"{student_conflict.end_time.strftime('%H:%M')}."
            ),
        )

    # 2. Check overlapping classes for the same staff member & capacity rules
    staff_q = db.query(ClassSchedule).filter(
        ClassSchedule.staff_id == staff_id,
        ClassSchedule.class_date == class_date,
        ClassSchedule.status.in_(ACTIVE_SCHEDULE_STATUSES),
        ClassSchedule.start_time < end_time,
        ClassSchedule.end_time > start_time,
    )
    if exclude_schedule_id is not None:
        staff_q = staff_q.filter(ClassSchedule.id != exclude_schedule_id)
    overlapping_staff_classes = staff_q.all()

    if overlapping_staff_classes:
        # Allow shared group slot ONLY if exact same time window & instrument and capacity permits
        exact_group_matches = [
            c
            for c in overlapping_staff_classes
            if c.start_time == start_time
            and c.end_time == end_time
            and c.instrument_id == instrument_id
        ]
        if len(exact_group_matches) != len(overlapping_staff_classes):
            c = overlapping_staff_classes[0]
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Staff scheduling conflict: Staff member already has an overlapping class on "
                    f"{class_date.isoformat()} ({c.start_time.strftime('%H:%M')} - "
                    f"{c.end_time.strftime('%H:%M')})."
                ),
            )
        effective_capacity = min([class_capacity] + [c.class_capacity for c in exact_group_matches])
        if len(exact_group_matches) >= effective_capacity:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Class capacity exceeded: Maximum capacity ({effective_capacity}) already reached "
                    f"for this time slot on {class_date.isoformat()}."
                ),
            )


def create_schedules_with_validation(
    db: Session,
    *,
    student_id: int,
    instrument_id: int,
    staff_id: int,
    class_date: date,
    start_time: time,
    end_time: time,
    class_mode: str,
    recurrence_type: str,
    recurrence_days: List[str],
    recurrence_end_date: Optional[date],
    class_capacity: int,
    notes: str,
    created_by_user_id: int,
) -> List[ClassSchedule]:
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student or student.status != StudentStatus.ACTIVE.value:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Active student not found")

    staff = db.query(StaffProfile).filter(StaffProfile.id == staff_id).first()
    if not staff or staff.status != StaffStatus.ACTIVE.value:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Active staff member not found")

    instrument = db.query(Instrument).filter(Instrument.id == instrument_id).first()
    if not instrument or not instrument.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Active instrument not found")

    dates = expand_recurrence_dates(class_date, recurrence_type, recurrence_days, recurrence_end_date)
    duration = compute_duration_minutes(start_time, end_time)
    group_id = str(uuid.uuid4()) if len(dates) > 1 or recurrence_type != RecurrenceType.NONE.value else None

    for d in dates:
        validate_schedule_slot(
            db,
            student_id=student_id,
            staff_id=staff_id,
            instrument_id=instrument_id,
            class_date=d,
            start_time=start_time,
            end_time=end_time,
            class_capacity=class_capacity,
        )

    created: List[ClassSchedule] = []
    normalized_days = [d.strip().upper()[:3] for d in recurrence_days]
    for d in dates:
        sched = ClassSchedule(
            student_id=student_id,
            instrument_id=instrument_id,
            staff_id=staff_id,
            class_date=d,
            start_time=start_time,
            end_time=end_time,
            duration_minutes=duration,
            class_mode=class_mode,
            recurrence_type=recurrence_type,
            recurrence_days=normalized_days,
            recurrence_group_id=group_id,
            class_capacity=class_capacity,
            status=ScheduleStatus.SCHEDULED.value,
            notes=notes,
            created_by_user_id=created_by_user_id,
        )
        db.add(sched)
        created.append(sched)

    db.flush()
    return created
