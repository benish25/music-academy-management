import csv
import io
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_client_ip, require_main_admin, require_staff_or_admin
from app.core.timezone import today_ist
from app.models.instrument import Instrument
from app.models.schedule import ClassSchedule, ScheduleStatus
from app.models.staff import StaffProfile, StaffStatus
from app.models.student import Student, StudentStaffAssignment, StudentStatus
from app.models.user import User, UserRole
from app.schemas.student import (
    ScheduleBrief,
    StudentAssignStaffRequest,
    StudentCreate,
    StudentResponse,
    StudentUpdate,
)
from app.services.attendance_service import verify_staff_access_to_student
from app.services.audit_service import log_audit
from app.services.notification_service import notify_main_admin, notify_user

router = APIRouter(prefix="/students", tags=["Student Management"])


def _calculate_age(dob: date) -> int:
    today = today_ist()
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    if age < 2 or age > 120:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Student age computed from date_of_birth must be between 2 and 120 years",
        )
    return age


def _generate_student_code(db: Session) -> str:
    year = today_ist().year
    max_id = db.query(func.coalesce(func.max(Student.id), 0)).scalar() or 0
    candidate = max_id + 1
    while True:
        code = f"STU-{year}-{candidate:04d}"
        if not db.query(Student.id).filter(Student.student_code == code).first():
            return code
        candidate += 1


def _student_to_response(db: Session, s: Student) -> StudentResponse:
    active_assign = next((a for a in s.staff_assignments if a.is_active), None)
    today = today_ist()
    next_sched = (
        db.query(ClassSchedule)
        .options(joinedload(ClassSchedule.instrument), joinedload(ClassSchedule.staff))
        .filter(
            ClassSchedule.student_id == s.id,
            ClassSchedule.class_date >= today,
            ClassSchedule.status.in_([ScheduleStatus.SCHEDULED.value, ScheduleStatus.RESCHEDULED.value]),
        )
        .order_by(ClassSchedule.class_date.asc(), ClassSchedule.start_time.asc())
        .first()
    )
    reg_name = "Main Admin"
    if s.registered_by:
        reg_name = s.registered_by.staff_profile.full_name if s.registered_by.staff_profile else s.registered_by.username

    return StudentResponse(
        id=s.id,
        student_code=s.student_code,
        full_name=s.full_name,
        date_of_birth=s.date_of_birth,
        age=s.age,
        gender=s.gender,
        phone=s.phone,
        guardian_name=s.guardian_name,
        guardian_phone=s.guardian_phone,
        email=s.email,
        address=s.address,
        profile_photo_url=s.profile_photo_url,
        instrument_id=s.instrument_id,
        instrument_name=s.instrument.name if s.instrument else "",
        skill_level=s.skill_level,
        class_mode=s.class_mode,
        joining_date=s.joining_date,
        status=s.status,
        registered_by_user_id=s.registered_by_user_id,
        registered_by_name=reg_name,
        assigned_staff_id=active_assign.staff.id if active_assign and active_assign.staff else None,
        assigned_staff_name=active_assign.staff.full_name if active_assign and active_assign.staff else None,
        assigned_staff_code=active_assign.staff.staff_code if active_assign and active_assign.staff else None,
        next_schedule=(
            ScheduleBrief(
                id=next_sched.id,
                class_date=next_sched.class_date,
                start_time=next_sched.start_time,
                end_time=next_sched.end_time,
                duration_minutes=next_sched.duration_minutes,
                instrument_name=next_sched.instrument.name if next_sched.instrument else "",
                staff_name=next_sched.staff.full_name if next_sched.staff else "",
                class_mode=next_sched.class_mode,
                status=next_sched.status,
            )
            if next_sched
            else None
        ),
        created_at=s.created_at,
        updated_at=s.updated_at,
    )


def _query_accessible_students(
    db: Session,
    current_user: User,
    search: Optional[str],
    instrument_id: Optional[int],
    staff_id: Optional[int],
    status_filter: Optional[str],
    class_mode: Optional[str] = None,
) -> List[Student]:
    q = db.query(Student).options(
        joinedload(Student.instrument),
        joinedload(Student.registered_by).joinedload(User.staff_profile),
        joinedload(Student.staff_assignments).joinedload(StudentStaffAssignment.staff),
    )

    if current_user.role == UserRole.STAFF.value:
        my_staff_id = current_user.staff_profile.id
        assigned_student_ids = (
            db.query(StudentStaffAssignment.student_id)
            .filter(
                StudentStaffAssignment.staff_id == my_staff_id,
                StudentStaffAssignment.is_active.is_(True),
            )
        )
        q = q.filter(
            (Student.id.in_(assigned_student_ids))
            | (Student.registered_by_user_id == current_user.id)
        )

    if instrument_id:
        q = q.filter(Student.instrument_id == instrument_id)
    if status_filter:
        q = q.filter(Student.status == status_filter)
    if class_mode:
        q = q.filter(Student.class_mode == class_mode)
    if staff_id:
        filtered_ids = (
            db.query(StudentStaffAssignment.student_id)
            .filter(
                StudentStaffAssignment.staff_id == staff_id,
                StudentStaffAssignment.is_active.is_(True),
            )
        )
        q = q.filter(Student.id.in_(filtered_ids))
    if search:
        pattern = f"%{search.strip()}%"
        q = q.filter(
            (Student.full_name.ilike(pattern))
            | (Student.student_code.ilike(pattern))
            | (Student.phone.ilike(pattern))
            | (Student.email.ilike(pattern))
        )

    return q.order_by(Student.id.desc()).all()


@router.get("", response_model=List[StudentResponse])
def list_students(
    search: Optional[str] = Query(default=None),
    instrument_id: Optional[int] = Query(default=None),
    staff_id: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    class_mode: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    students = _query_accessible_students(db, current_user, search, instrument_id, staff_id, status_filter, class_mode)
    return [_student_to_response(db, s) for s in students]


@router.get("/export")
def export_students_csv(
    search: Optional[str] = Query(default=None),
    instrument_id: Optional[int] = Query(default=None),
    staff_id: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    class_mode: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    students = _query_accessible_students(db, current_user, search, instrument_id, staff_id, status_filter, class_mode)
    buf = io.StringIO()
    cols = [
        "Student ID", "Full Name", "DOB", "Age", "Gender", "Phone",
        "Guardian Name", "Guardian Phone", "Email", "Instrument",
        "Skill Level", "Class Mode", "Joining Date", "Assigned Staff", "Status",
    ]
    writer = csv.DictWriter(buf, fieldnames=cols)
    writer.writeheader()
    for s in students:
        resp = _student_to_response(db, s)
        writer.writerow(
            {
                "Student ID": resp.student_code,
                "Full Name": resp.full_name,
                "DOB": resp.date_of_birth.isoformat(),
                "Age": resp.age,
                "Gender": resp.gender,
                "Phone": resp.phone,
                "Guardian Name": resp.guardian_name,
                "Guardian Phone": resp.guardian_phone,
                "Email": resp.email or "",
                "Instrument": resp.instrument_name,
                "Skill Level": resp.skill_level,
                "Class Mode": resp.class_mode,
                "Joining Date": resp.joining_date.isoformat(),
                "Assigned Staff": resp.assigned_staff_name or "Unassigned",
                "Status": resp.status,
            }
        )
    return Response(
        content=buf.getvalue().encode("utf-8-sig"),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="students_export.csv"'},
    )


@router.post("", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
def create_student(
    payload: StudentCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    inst = db.query(Instrument).filter(Instrument.id == payload.instrument_id, Instrument.is_active.is_(True)).first()
    if not inst:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selected instrument is invalid")

    age = _calculate_age(payload.date_of_birth)
    student = Student(
        student_code=_generate_student_code(db),
        full_name=payload.full_name.strip(),
        date_of_birth=payload.date_of_birth,
        age=age,
        gender=payload.gender,
        phone=payload.phone.strip(),
        guardian_name=payload.guardian_name.strip(),
        guardian_phone=payload.guardian_phone.strip(),
        email=payload.email.lower() if payload.email else None,
        address=payload.address.strip(),
        profile_photo_url=payload.profile_photo_url,
        instrument_id=payload.instrument_id,
        skill_level=payload.skill_level,
        class_mode=payload.class_mode,
        joining_date=payload.joining_date,
        status=payload.status,
        registered_by_user_id=current_user.id,
    )
    db.add(student)
    db.flush()

    # Staff assignment during creation: Main Admin can assign any active staff;
    # if a Staff member registers a student without specifying, auto-assign to that staff or require admin assignment.
    target_staff: Optional[StaffProfile] = None
    if payload.assigned_staff_id is not None:
        if current_user.role not in (UserRole.MAIN_ADMIN.value, UserRole.MANAGER.value):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only Main Admin or Manager can assign a student to another staff member",
            )
        target_staff = (
            db.query(StaffProfile)
            .filter(StaffProfile.id == payload.assigned_staff_id, StaffProfile.status == StaffStatus.ACTIVE.value)
            .first()
        )
        if not target_staff:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selected staff member not found or inactive")
    elif current_user.role == UserRole.STAFF.value and current_user.staff_profile:
        target_staff = current_user.staff_profile

    if target_staff:
        db.add(
            StudentStaffAssignment(
                student_id=student.id,
                staff_id=target_staff.id,
                assigned_by_user_id=current_user.id,
                is_active=True,
                notes="Initial assignment on registration",
            )
        )
        if target_staff.user_id != current_user.id:
            notify_user(
                db,
                recipient_user_id=target_staff.user_id,
                title="New Student Assigned",
                message=f"Student '{student.full_name}' ({student.student_code}) has been assigned to you for {inst.name}.",
                category="STUDENT_ASSIGNED",
                entity_type="student",
                entity_id=student.id,
            )

    notify_main_admin(
        db,
        title="New Student Registered",
        message=f"Student '{student.full_name}' ({student.student_code}) was registered for {inst.name}.",
        category="STUDENT_REGISTERED",
        entity_type="student",
        entity_id=student.id,
    )
    log_audit(
        db,
        actor_user_id=current_user.id,
        action="STUDENT_REGISTERED",
        entity_type="student",
        entity_id=student.id,
        new_values={"student_code": student.student_code, "full_name": student.full_name},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(student)
    return _student_to_response(db, student)


@router.get("/{student_id}", response_model=StudentResponse)
def get_student(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    student = (
        db.query(Student)
        .options(
            joinedload(Student.instrument),
            joinedload(Student.registered_by).joinedload(User.staff_profile),
            joinedload(Student.staff_assignments).joinedload(StudentStaffAssignment.staff),
        )
        .filter(Student.id == student_id)
        .first()
    )
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    verify_staff_access_to_student(db, user=current_user, student=student)
    return _student_to_response(db, student)


@router.put("/{student_id}", response_model=StudentResponse)
def update_student(
    student_id: int,
    payload: StudentUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    student = (
        db.query(Student)
        .options(
            joinedload(Student.instrument),
            joinedload(Student.registered_by).joinedload(User.staff_profile),
            joinedload(Student.staff_assignments).joinedload(StudentStaffAssignment.staff),
        )
        .filter(Student.id == student_id)
        .first()
    )
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    verify_staff_access_to_student(db, user=current_user, student=student)

    if payload.instrument_id is not None:
        inst = db.query(Instrument).filter(Instrument.id == payload.instrument_id, Instrument.is_active.is_(True)).first()
        if not inst:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid instrument")
        student.instrument_id = payload.instrument_id

    if payload.full_name is not None:
        student.full_name = payload.full_name.strip()
    if payload.date_of_birth is not None:
        student.date_of_birth = payload.date_of_birth
        student.age = _calculate_age(payload.date_of_birth)
    if payload.gender is not None:
        student.gender = payload.gender
    if payload.phone is not None:
        student.phone = payload.phone.strip()
    if payload.guardian_name is not None:
        student.guardian_name = payload.guardian_name.strip()
    if payload.guardian_phone is not None:
        student.guardian_phone = payload.guardian_phone.strip()
    if payload.email is not None:
        student.email = payload.email.lower()
    if payload.address is not None:
        student.address = payload.address.strip()
    if payload.profile_photo_url is not None:
        student.profile_photo_url = payload.profile_photo_url
    if payload.skill_level is not None:
        student.skill_level = payload.skill_level
    if payload.class_mode is not None:
        student.class_mode = payload.class_mode
    if payload.joining_date is not None:
        student.joining_date = payload.joining_date
    if payload.status is not None:
        student.status = payload.status

    log_audit(
        db,
        actor_user_id=current_user.id,
        action="STUDENT_UPDATED",
        entity_type="student",
        entity_id=student.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(student)
    return _student_to_response(db, student)


@router.post("/{student_id}/assign-staff", response_model=StudentResponse)
def assign_student_to_staff(
    student_id: int,
    payload: StudentAssignStaffRequest,
    request: Request,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_main_admin),
):
    student = (
        db.query(Student)
        .options(
            joinedload(Student.instrument),
            joinedload(Student.staff_assignments).joinedload(StudentStaffAssignment.staff),
        )
        .filter(Student.id == student_id)
        .first()
    )
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    staff = (
        db.query(StaffProfile)
        .filter(StaffProfile.id == payload.staff_id, StaffProfile.status == StaffStatus.ACTIVE.value)
        .first()
    )
    if not staff:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Target staff member not found or inactive")

    current_active = (
        db.query(StudentStaffAssignment)
        .filter(
            StudentStaffAssignment.student_id == student_id,
            StudentStaffAssignment.is_active.is_(True),
        )
        .all()
    )
    for ca in current_active:
        ca.is_active = False
    db.flush()

    db.add(
        StudentStaffAssignment(
            student_id=student.id,
            staff_id=staff.id,
            assigned_by_user_id=admin_user.id,
            is_active=True,
            notes=payload.notes,
        )
    )

    notify_user(
        db,
        recipient_user_id=staff.user_id,
        title="Student Assigned to You",
        message=f"You have been assigned student '{student.full_name}' ({student.student_code}).",
        category="STUDENT_ASSIGNED",
        entity_type="student",
        entity_id=student.id,
    )
    notify_main_admin(
        db,
        title="Student Assignment Updated",
        message=f"Student '{student.full_name}' assigned to {staff.full_name} ({staff.staff_code}).",
        category="STUDENT_ASSIGNED",
        entity_type="student",
        entity_id=student.id,
    )
    log_audit(
        db,
        actor_user_id=admin_user.id,
        action="STUDENT_STAFF_ASSIGNED",
        entity_type="student",
        entity_id=student.id,
        new_values={"staff_id": staff.id, "staff_name": staff.full_name},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(student)
    return _student_to_response(db, student)


@router.patch("/{student_id}/status", response_model=StudentResponse)
def update_student_status(
    student_id: int,
    payload: dict,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    new_status = str(payload.get("status", "")).upper()
    if new_status not in (StudentStatus.ACTIVE.value, StudentStatus.INACTIVE.value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status must be ACTIVE or INACTIVE",
        )
    student = (
        db.query(Student)
        .options(
            joinedload(Student.instrument),
            joinedload(Student.registered_by).joinedload(User.staff_profile),
            joinedload(Student.staff_assignments).joinedload(StudentStaffAssignment.staff),
        )
        .filter(Student.id == student_id)
        .first()
    )
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    verify_staff_access_to_student(db, user=current_user, student=student)
    old_status = student.status
    student.status = new_status
    log_audit(
        db,
        actor_user_id=current_user.id,
        action="STUDENT_STATUS_CHANGED",
        entity_type="student",
        entity_id=student.id,
        old_values={"status": old_status},
        new_values={"status": new_status},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(student)
    return _student_to_response(db, student)


@router.delete("/{student_id}", status_code=status.HTTP_200_OK)
def delete_student(
    student_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_admin),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    verify_staff_access_to_student(db, user=current_user, student=student)

    if student.status != StudentStatus.INACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Student must be set to INACTIVE before deleting.",
        )

    student_code = student.student_code
    student_name = student.full_name
    db.delete(student)
    log_audit(
        db,
        actor_user_id=current_user.id,
        action="STUDENT_DELETED",
        entity_type="student",
        entity_id=student_id,
        old_values={"student_code": student_code, "full_name": student_name},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": f"Student {student_code} deleted successfully"}
