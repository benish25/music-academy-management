from datetime import date
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.attendance import Attendance, AttendanceStatus
from app.models.schedule import ClassSchedule, ScheduleStatus
from app.models.staff import StaffProfile
from app.models.student import Student, StudentStaffAssignment
from app.models.user import User, UserRole
from app.services.audit_service import log_audit


def resolve_staff_profile_for_attendance(
    db: Session,
    *,
    student: Student,
    schedule: Optional[ClassSchedule],
    acting_user: User,
) -> StaffProfile:
    if schedule is not None:
        staff = db.query(StaffProfile).filter(StaffProfile.id == schedule.staff_id).first()
        if staff:
            return staff

    assignment = (
        db.query(StudentStaffAssignment)
        .filter(
            StudentStaffAssignment.student_id == student.id,
            StudentStaffAssignment.is_active.is_(True),
        )
        .first()
    )
    if assignment:
        staff = db.query(StaffProfile).filter(StaffProfile.id == assignment.staff_id).first()
        if staff:
            return staff

    if acting_user.staff_profile:
        return acting_user.staff_profile

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Student '{student.full_name}' has no assigned staff or class schedule to associate attendance with.",
    )


def verify_staff_access_to_student(
    db: Session,
    *,
    user: User,
    student: Student,
    schedule: Optional[ClassSchedule] = None,
) -> None:
    if user.role in (UserRole.MAIN_ADMIN.value, UserRole.MANAGER.value):
        return
    if not user.staff_profile:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Staff profile missing")

    staff_id = user.staff_profile.id
    if schedule and schedule.staff_id == staff_id:
        return
    assigned = (
        db.query(StudentStaffAssignment)
        .filter(
            StudentStaffAssignment.student_id == student.id,
            StudentStaffAssignment.staff_id == staff_id,
            StudentStaffAssignment.is_active.is_(True),
        )
        .first()
    )
    if assigned or student.registered_by_user_id == user.id:
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You are not authorized to manage attendance for this student",
    )


def mark_single_attendance(
    db: Session,
    *,
    student_id: int,
    class_schedule_id: Optional[int],
    attendance_date: date,
    att_status: str,
    remarks: str,
    acting_user: User,
    ip_address: Optional[str] = None,
) -> Attendance:
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    schedule: Optional[ClassSchedule] = None
    if class_schedule_id is not None:
        schedule = db.query(ClassSchedule).filter(ClassSchedule.id == class_schedule_id).first()
        if not schedule:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class schedule not found")
        if schedule.student_id != student_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected class schedule does not belong to this student",
            )
        if schedule.status == ScheduleStatus.CANCELLED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot mark attendance for a cancelled class schedule",
            )
        attendance_date = schedule.class_date
        duplicate = (
            db.query(Attendance)
            .filter(
                Attendance.student_id == student_id,
                Attendance.class_schedule_id == class_schedule_id,
            )
            .first()
        )
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Attendance already recorded for this student and class session",
            )
    else:
        # Auto-match a scheduled class for this student on attendance_date if one exists without attendance
        schedule = (
            db.query(ClassSchedule)
            .filter(
                ClassSchedule.student_id == student_id,
                ClassSchedule.class_date == attendance_date,
                ClassSchedule.status.in_([ScheduleStatus.SCHEDULED.value, ScheduleStatus.RESCHEDULED.value]),
            )
            .order_by(ClassSchedule.start_time.asc())
            .first()
        )
        if schedule:
            duplicate = (
                db.query(Attendance)
                .filter(
                    Attendance.student_id == student_id,
                    Attendance.class_schedule_id == schedule.id,
                )
                .first()
            )
            if duplicate:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Attendance already recorded for this student's class session on this date",
                )
        else:
            duplicate_nosched = (
                db.query(Attendance)
                .filter(
                    Attendance.student_id == student_id,
                    Attendance.attendance_date == attendance_date,
                    Attendance.class_schedule_id.is_(None),
                )
                .first()
            )
            if duplicate_nosched:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Attendance already recorded for this student on this date",
                )

    verify_staff_access_to_student(db, user=acting_user, student=student, schedule=schedule)
    staff = resolve_staff_profile_for_attendance(db, student=student, schedule=schedule, acting_user=acting_user)

    record = Attendance(
        student_id=student.id,
        staff_id=staff.id,
        class_schedule_id=schedule.id if schedule else None,
        attendance_date=attendance_date,
        status=att_status,
        remarks=remarks or "",
        marked_by_user_id=acting_user.id,
    )
    db.add(record)
    db.flush()

    log_audit(
        db,
        actor_user_id=acting_user.id,
        action="ATTENDANCE_MARKED",
        entity_type="attendance",
        entity_id=record.id,
        old_values=None,
        new_values={
            "student_id": student.id,
            "class_schedule_id": record.class_schedule_id,
            "attendance_date": attendance_date.isoformat(),
            "status": att_status,
            "remarks": record.remarks,
        },
        ip_address=ip_address,
    )
    return record


def update_attendance_with_audit(
    db: Session,
    *,
    record: Attendance,
    new_status: str,
    new_remarks: Optional[str],
    reason: str,
    acting_user: User,
    ip_address: Optional[str] = None,
) -> Attendance:
    student = db.query(Student).filter(Student.id == record.student_id).first()
    verify_staff_access_to_student(db, user=acting_user, student=student, schedule=record.class_schedule)

    old_values = {
        "status": record.status,
        "remarks": record.remarks,
    }
    record.status = new_status
    if new_remarks is not None:
        record.remarks = new_remarks
    record.updated_by_user_id = acting_user.id

    new_values = {
        "status": record.status,
        "remarks": record.remarks,
    }

    log_audit(
        db,
        actor_user_id=acting_user.id,
        action="ATTENDANCE_UPDATED",
        entity_type="attendance",
        entity_id=record.id,
        old_values=old_values,
        new_values=new_values,
        reason=reason,
        ip_address=ip_address,
    )
    db.flush()
    return record
