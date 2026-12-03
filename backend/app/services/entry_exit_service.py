from datetime import datetime
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.timezone import now_ist, to_ist, today_ist
from app.models.entry_exit import EntryExitStatus, StudentEntryExit
from app.models.schedule import ClassSchedule, ScheduleStatus
from app.models.student import Student
from app.models.user import User
from app.services.attendance_service import verify_staff_access_to_student
from app.services.audit_service import log_audit

DEFAULT_EXPECTED_DURATION_MINUTES = 60


def compute_elapsed_and_overstay(record: StudentEntryExit) -> tuple[int, bool]:
    expected = record.expected_duration_minutes or DEFAULT_EXPECTED_DURATION_MINUTES
    if record.status == EntryExitStatus.CHECKED_OUT.value and record.duration_minutes is not None:
        return record.duration_minutes, record.duration_minutes > expected
    current = now_ist()
    in_dt = to_ist(record.in_time)
    elapsed = max(0, int((current - in_dt).total_seconds() // 60))
    return elapsed, elapsed > expected


def check_in_student(
    db: Session,
    *,
    student_id: int,
    class_schedule_id: Optional[int],
    acting_user: User,
    ip_address: Optional[str] = None,
) -> StudentEntryExit:
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    active_checkin = (
        db.query(StudentEntryExit)
        .filter(
            StudentEntryExit.student_id == student_id,
            StudentEntryExit.status == EntryExitStatus.CHECKED_IN.value,
        )
        .first()
    )
    if active_checkin:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Student '{student.full_name}' is already checked in and must check out first.",
        )

    today = today_ist()
    schedule: Optional[ClassSchedule] = None
    if class_schedule_id is not None:
        schedule = db.query(ClassSchedule).filter(ClassSchedule.id == class_schedule_id).first()
        if not schedule or schedule.student_id != student_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid class schedule for student check-in",
            )
    else:
        schedule = (
            db.query(ClassSchedule)
            .filter(
                ClassSchedule.student_id == student_id,
                ClassSchedule.class_date == today,
                ClassSchedule.status.in_([ScheduleStatus.SCHEDULED.value, ScheduleStatus.RESCHEDULED.value]),
            )
            .order_by(ClassSchedule.start_time.asc())
            .first()
        )

    verify_staff_access_to_student(db, user=acting_user, student=student, schedule=schedule)

    now = now_ist()
    expected_dur = schedule.duration_minutes if schedule else DEFAULT_EXPECTED_DURATION_MINUTES

    entry = StudentEntryExit(
        student_id=student.id,
        class_schedule_id=schedule.id if schedule else None,
        entry_date=now.date(),
        in_time=now,
        expected_duration_minutes=expected_dur,
        is_overstay=False,
        status=EntryExitStatus.CHECKED_IN.value,
        recorded_in_by_user_id=acting_user.id,
    )
    db.add(entry)
    db.flush()

    log_audit(
        db,
        actor_user_id=acting_user.id,
        action="STUDENT_CHECK_IN",
        entity_type="student_entry_exit",
        entity_id=entry.id,
        new_values={
            "student_id": student.id,
            "in_time": now.isoformat(),
            "class_schedule_id": entry.class_schedule_id,
        },
        ip_address=ip_address,
    )
    return entry


def check_out_student(
    db: Session,
    *,
    student_id: int,
    acting_user: User,
    ip_address: Optional[str] = None,
) -> StudentEntryExit:
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    active_checkin = (
        db.query(StudentEntryExit)
        .filter(
            StudentEntryExit.student_id == student_id,
            StudentEntryExit.status == EntryExitStatus.CHECKED_IN.value,
        )
        .first()
    )
    if not active_checkin:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Student '{student.full_name}' does not have an active check-in.",
        )

    verify_staff_access_to_student(
        db, user=acting_user, student=student, schedule=active_checkin.class_schedule
    )

    now = now_ist()
    in_dt = to_ist(active_checkin.in_time)
    duration_mins = max(0, int((now - in_dt).total_seconds() // 60))
    expected = active_checkin.expected_duration_minutes or DEFAULT_EXPECTED_DURATION_MINUTES

    active_checkin.out_time = now
    active_checkin.duration_minutes = duration_mins
    active_checkin.is_overstay = duration_mins > expected
    active_checkin.status = EntryExitStatus.CHECKED_OUT.value
    active_checkin.recorded_out_by_user_id = acting_user.id
    db.flush()

    log_audit(
        db,
        actor_user_id=acting_user.id,
        action="STUDENT_CHECK_OUT",
        entity_type="student_entry_exit",
        entity_id=active_checkin.id,
        new_values={
            "student_id": student.id,
            "out_time": now.isoformat(),
            "duration_minutes": duration_mins,
            "is_overstay": active_checkin.is_overstay,
        },
        ip_address=ip_address,
    )
    return active_checkin


def correct_entry_exit_record(
    db: Session,
    *,
    record: StudentEntryExit,
    in_time: Optional[datetime],
    out_time: Optional[datetime],
    reason: str,
    acting_user: User,
    ip_address: Optional[str] = None,
) -> StudentEntryExit:
    old_values = {
        "in_time": record.in_time.isoformat() if record.in_time else None,
        "out_time": record.out_time.isoformat() if record.out_time else None,
        "duration_minutes": record.duration_minutes,
        "status": record.status,
    }

    new_in = to_ist(in_time) if in_time else to_ist(record.in_time)
    new_out = to_ist(out_time) if out_time else (to_ist(record.out_time) if record.out_time else None)

    if new_out and new_out < new_in:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Corrected out_time cannot be earlier than in_time",
        )

    record.in_time = new_in
    record.entry_date = new_in.date()
    if new_out:
        record.out_time = new_out
        dur = max(0, int((new_out - new_in).total_seconds() // 60))
        record.duration_minutes = dur
        expected = record.expected_duration_minutes or DEFAULT_EXPECTED_DURATION_MINUTES
        record.is_overstay = dur > expected
        record.status = EntryExitStatus.CHECKED_OUT.value
        if not record.recorded_out_by_user_id:
            record.recorded_out_by_user_id = acting_user.id

    record.correction_reason = reason
    record.corrected_by_user_id = acting_user.id
    record.corrected_at = now_ist()
    db.flush()

    new_values = {
        "in_time": record.in_time.isoformat() if record.in_time else None,
        "out_time": record.out_time.isoformat() if record.out_time else None,
        "duration_minutes": record.duration_minutes,
        "status": record.status,
    }

    log_audit(
        db,
        actor_user_id=acting_user.id,
        action="ENTRY_EXIT_CORRECTED",
        entity_type="student_entry_exit",
        entity_id=record.id,
        old_values=old_values,
        new_values=new_values,
        reason=reason,
        ip_address=ip_address,
    )
    return record
