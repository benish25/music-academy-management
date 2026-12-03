import csv
import io
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.timezone import to_ist, today_ist
from app.models.attendance import Attendance, AttendanceStatus
from app.models.entry_exit import EntryExitStatus, StudentEntryExit
from app.models.instrument import Instrument
from app.models.staff import StaffProfile
from app.models.student import Student, StudentStaffAssignment
from app.services.entry_exit_service import compute_elapsed_and_overstay


def generate_report_data(
    db: Session,
    *,
    report_type: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    staff_id: Optional[int] = None,
    instrument_id: Optional[int] = None,
) -> Dict[str, Any]:
    today = today_ist()
    if report_type == "daily_attendance":
        s_date = start_date or today
        e_date = end_date or s_date
        return _attendance_report(db, "Daily Attendance Report", report_type, s_date, e_date, staff_id, instrument_id)

    if report_type == "weekly_attendance":
        e_date = end_date or today
        s_date = start_date or (e_date - timedelta(days=6))
        return _attendance_report(db, "Weekly Attendance Report", report_type, s_date, e_date, staff_id, instrument_id)

    if report_type == "monthly_attendance":
        e_date = end_date or today
        s_date = start_date or e_date.replace(day=1)
        return _attendance_report(db, "Monthly Attendance Report", report_type, s_date, e_date, staff_id, instrument_id)

    if report_type == "student_attendance_percentage":
        s_date = start_date or (today - timedelta(days=30))
        e_date = end_date or today
        return _student_attendance_percentage_report(db, s_date, e_date, staff_id, instrument_id)

    if report_type == "entry_exit":
        s_date = start_date or (today - timedelta(days=7))
        e_date = end_date or today
        return _entry_exit_report(db, s_date, e_date, staff_id)

    if report_type == "staff_wise_students":
        return _staff_wise_report(db, staff_id)

    if report_type == "instrument_wise_students":
        return _instrument_wise_report(db, instrument_id)

    if report_type == "late_arrivals":
        s_date = start_date or (today - timedelta(days=30))
        e_date = end_date or today
        return _late_arrival_report(db, s_date, e_date, staff_id)

    if report_type == "currently_inside":
        return _currently_inside_report(db)

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Unsupported report_type '{report_type}'",
    )


def _attendance_report(
    db: Session,
    title: str,
    report_type: str,
    s_date: date,
    e_date: date,
    staff_id: Optional[int],
    instrument_id: Optional[int],
) -> Dict[str, Any]:
    q = (
        db.query(Attendance)
        .options(
            joinedload(Attendance.student).joinedload(Student.instrument),
            joinedload(Attendance.staff),
        )
        .filter(Attendance.attendance_date >= s_date, Attendance.attendance_date <= e_date)
    )
    if staff_id:
        q = q.filter(Attendance.staff_id == staff_id)
    if instrument_id:
        q = q.join(Attendance.student).filter(Student.instrument_id == instrument_id)

    records = q.order_by(Attendance.attendance_date.desc(), Attendance.id.desc()).all()
    columns = ["Date", "Student ID", "Student Name", "Instrument", "Staff", "Status", "Remarks"]
    rows = [
        {
            "Date": r.attendance_date.isoformat(),
            "Student ID": r.student.student_code,
            "Student Name": r.student.full_name,
            "Instrument": r.student.instrument.name if r.student.instrument else "",
            "Staff": r.staff.full_name if r.staff else "",
            "Status": r.status,
            "Remarks": r.remarks,
        }
        for r in records
    ]
    total = len(records)
    present = sum(1 for r in records if r.status == AttendanceStatus.PRESENT.value)
    late = sum(1 for r in records if r.status == AttendanceStatus.LATE.value)
    absent = sum(1 for r in records if r.status == AttendanceStatus.ABSENT.value)
    leave = sum(1 for r in records if r.status == AttendanceStatus.LEAVE.value)
    rate = round(((present + late) / total) * 100, 1) if total else 0.0

    return {
        "report_type": report_type,
        "title": f"{title} ({s_date.isoformat()} to {e_date.isoformat()})",
        "columns": columns,
        "rows": rows,
        "summary": {
            "total": total,
            "present": present,
            "late": late,
            "absent": absent,
            "leave": leave,
            "attendance_percentage": rate,
        },
    }


def _student_attendance_percentage_report(
    db: Session,
    s_date: date,
    e_date: date,
    staff_id: Optional[int],
    instrument_id: Optional[int],
) -> Dict[str, Any]:
    q = (
        db.query(Student)
        .options(joinedload(Student.instrument), joinedload(Student.staff_assignments).joinedload(StudentStaffAssignment.staff))
        .filter(Student.status == "ACTIVE")
    )
    if instrument_id:
        q = q.filter(Student.instrument_id == instrument_id)
    if staff_id:
        q = q.join(Student.staff_assignments).filter(
            StudentStaffAssignment.staff_id == staff_id,
            StudentStaffAssignment.is_active.is_(True),
        )
    students = q.order_by(Student.full_name.asc()).all()

    att_records = (
        db.query(Attendance)
        .filter(Attendance.attendance_date >= s_date, Attendance.attendance_date <= e_date)
        .all()
    )
    by_student: Dict[int, List[Attendance]] = {}
    for a in att_records:
        by_student.setdefault(a.student_id, []).append(a)

    columns = ["Student ID", "Student Name", "Instrument", "Assigned Staff", "Total Classes", "Present", "Late", "Absent", "Leave", "Attendance %"]
    rows = []
    for st in students:
        recs = by_student.get(st.id, [])
        tot = len(recs)
        pres = sum(1 for r in recs if r.status == AttendanceStatus.PRESENT.value)
        late = sum(1 for r in recs if r.status == AttendanceStatus.LATE.value)
        abs_c = sum(1 for r in recs if r.status == AttendanceStatus.ABSENT.value)
        lv = sum(1 for r in recs if r.status == AttendanceStatus.LEAVE.value)
        pct = round(((pres + late) / tot) * 100, 1) if tot else 0.0
        active_assign = next((a for a in st.staff_assignments if a.is_active), None)
        rows.append(
            {
                "Student ID": st.student_code,
                "Student Name": st.full_name,
                "Instrument": st.instrument.name if st.instrument else "",
                "Assigned Staff": active_assign.staff.full_name if active_assign and active_assign.staff else "Unassigned",
                "Total Classes": tot,
                "Present": pres,
                "Late": late,
                "Absent": abs_c,
                "Leave": lv,
                "Attendance %": f"{pct}%",
            }
        )

    return {
        "report_type": "student_attendance_percentage",
        "title": f"Student Attendance Percentage ({s_date.isoformat()} to {e_date.isoformat()})",
        "columns": columns,
        "rows": rows,
        "summary": {"total_students": len(rows)},
    }


def _entry_exit_report(db: Session, s_date: date, e_date: date, staff_id: Optional[int]) -> Dict[str, Any]:
    q = (
        db.query(StudentEntryExit)
        .options(
            joinedload(StudentEntryExit.student).joinedload(Student.instrument),
            joinedload(StudentEntryExit.recorded_in_by),
            joinedload(StudentEntryExit.recorded_out_by),
        )
        .filter(StudentEntryExit.entry_date >= s_date, StudentEntryExit.entry_date <= e_date)
    )
    if staff_id:
        q = q.join(StudentEntryExit.student).join(Student.staff_assignments).filter(
            StudentStaffAssignment.staff_id == staff_id,
            StudentStaffAssignment.is_active.is_(True),
        )
    records = q.order_by(StudentEntryExit.in_time.desc()).all()
    columns = ["Date", "Student ID", "Student Name", "Instrument", "IN-TIME", "OUT-TIME", "Duration (mins)", "Overstay", "Status"]
    rows = []
    for r in records:
        in_ist = to_ist(r.in_time)
        out_ist = to_ist(r.out_time)
        elapsed, overstay = compute_elapsed_and_overstay(r)
        rows.append(
            {
                "Date": r.entry_date.isoformat(),
                "Student ID": r.student.student_code,
                "Student Name": r.student.full_name,
                "Instrument": r.student.instrument.name if r.student.instrument else "",
                "IN-TIME": in_ist.strftime("%Y-%m-%d %H:%M:%S") if in_ist else "",
                "OUT-TIME": out_ist.strftime("%Y-%m-%d %H:%M:%S") if out_ist else "Inside",
                "Duration (mins)": r.duration_minutes if r.duration_minutes is not None else elapsed,
                "Overstay": "Yes" if overstay else "No",
                "Status": r.status,
            }
        )
    return {
        "report_type": "entry_exit",
        "title": f"Student Entry/Exit Report ({s_date.isoformat()} to {e_date.isoformat()})",
        "columns": columns,
        "rows": rows,
        "summary": {
            "total_entries": len(rows),
            "overstays": sum(1 for r in rows if r["Overstay"] == "Yes"),
            "currently_inside": sum(1 for r in rows if r["Status"] == EntryExitStatus.CHECKED_IN.value),
        },
    }


def _staff_wise_report(db: Session, staff_id: Optional[int]) -> Dict[str, Any]:
    q = db.query(StaffProfile)
    if staff_id:
        q = q.filter(StaffProfile.id == staff_id)
    staff_list = q.order_by(StaffProfile.full_name.asc()).all()
    columns = ["Staff Code", "Staff Name", "Specializations", "Status", "Assigned Students", "Active Students", "Attendance Rate %"]
    rows = []
    for sp in staff_list:
        assigns = (
            db.query(StudentStaffAssignment)
            .options(joinedload(StudentStaffAssignment.student))
            .filter(StudentStaffAssignment.staff_id == sp.id, StudentStaffAssignment.is_active.is_(True))
            .all()
        )
        total_st = len(assigns)
        active_st = sum(1 for a in assigns if a.student and a.student.status == "ACTIVE")
        atts = db.query(Attendance).filter(Attendance.staff_id == sp.id).all()
        tot_a = len(atts)
        pos_a = sum(1 for a in atts if a.status in (AttendanceStatus.PRESENT.value, AttendanceStatus.LATE.value))
        pct = round((pos_a / tot_a) * 100, 1) if tot_a else 0.0
        rows.append(
            {
                "Staff Code": sp.staff_code,
                "Staff Name": sp.full_name,
                "Specializations": ", ".join(sp.specializations or []),
                "Status": sp.status,
                "Assigned Students": total_st,
                "Active Students": active_st,
                "Attendance Rate %": f"{pct}%",
            }
        )
    return {
        "report_type": "staff_wise_students",
        "title": "Staff-Wise Student Report",
        "columns": columns,
        "rows": rows,
        "summary": {"total_staff": len(rows)},
    }


def _instrument_wise_report(db: Session, instrument_id: Optional[int]) -> Dict[str, Any]:
    q = db.query(Instrument)
    if instrument_id:
        q = q.filter(Instrument.id == instrument_id)
    instruments = q.order_by(Instrument.name.asc()).all()
    columns = ["Instrument", "Total Students", "Active Students", "Beginner", "Intermediate", "Advanced"]
    rows = []
    for inst in instruments:
        sts = db.query(Student).filter(Student.instrument_id == inst.id).all()
        rows.append(
            {
                "Instrument": inst.name,
                "Total Students": len(sts),
                "Active Students": sum(1 for s in sts if s.status == "ACTIVE"),
                "Beginner": sum(1 for s in sts if s.skill_level == "Beginner"),
                "Intermediate": sum(1 for s in sts if s.skill_level == "Intermediate"),
                "Advanced": sum(1 for s in sts if s.skill_level == "Advanced"),
            }
        )
    return {
        "report_type": "instrument_wise_students",
        "title": "Instrument-Wise Student Report",
        "columns": columns,
        "rows": rows,
        "summary": {"total_instruments": len(rows)},
    }


def _late_arrival_report(db: Session, s_date: date, e_date: date, staff_id: Optional[int]) -> Dict[str, Any]:
    q = (
        db.query(Attendance)
        .options(
            joinedload(Attendance.student).joinedload(Student.instrument),
            joinedload(Attendance.staff),
        )
        .filter(
            Attendance.attendance_date >= s_date,
            Attendance.attendance_date <= e_date,
            Attendance.status == AttendanceStatus.LATE.value,
        )
    )
    if staff_id:
        q = q.filter(Attendance.staff_id == staff_id)
    records = q.order_by(Attendance.attendance_date.desc()).all()
    columns = ["Date", "Student ID", "Student Name", "Instrument", "Staff", "Remarks"]
    rows = [
        {
            "Date": r.attendance_date.isoformat(),
            "Student ID": r.student.student_code,
            "Student Name": r.student.full_name,
            "Instrument": r.student.instrument.name if r.student.instrument else "",
            "Staff": r.staff.full_name if r.staff else "",
            "Remarks": r.remarks,
        }
        for r in records
    ]
    return {
        "report_type": "late_arrivals",
        "title": f"Late Arrival Report ({s_date.isoformat()} to {e_date.isoformat()})",
        "columns": columns,
        "rows": rows,
        "summary": {"total_late_arrivals": len(rows)},
    }


def _currently_inside_report(db: Session) -> Dict[str, Any]:
    records = (
        db.query(StudentEntryExit)
        .options(joinedload(StudentEntryExit.student).joinedload(Student.instrument))
        .filter(StudentEntryExit.status == EntryExitStatus.CHECKED_IN.value)
        .order_by(StudentEntryExit.in_time.asc())
        .all()
    )
    columns = ["Student ID", "Student Name", "Instrument", "IN-TIME", "Elapsed (mins)", "Expected (mins)", "Overstay"]
    rows = []
    for r in records:
        in_ist = to_ist(r.in_time)
        elapsed, overstay = compute_elapsed_and_overstay(r)
        rows.append(
            {
                "Student ID": r.student.student_code,
                "Student Name": r.student.full_name,
                "Instrument": r.student.instrument.name if r.student.instrument else "",
                "IN-TIME": in_ist.strftime("%Y-%m-%d %H:%M:%S") if in_ist else "",
                "Elapsed (mins)": elapsed,
                "Expected (mins)": r.expected_duration_minutes or 60,
                "Overstay": "Yes" if overstay else "No",
            }
        )
    return {
        "report_type": "currently_inside",
        "title": "Currently Inside Academy Report",
        "columns": columns,
        "rows": rows,
        "summary": {
            "currently_inside": len(rows),
            "overstaying": sum(1 for r in rows if r["Overstay"] == "Yes"),
        },
    }


def export_report_csv(report: Dict[str, Any]) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=report["columns"])
    writer.writeheader()
    for row in report["rows"]:
        writer.writerow(row)
    return buf.getvalue().encode("utf-8-sig")


def export_report_excel(report: Dict[str, Any]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Report"

    ws.append([report["title"]])
    ws["A1"].font = Font(bold=True, size=14, color="0B1120")
    ws.append([])
    ws.append(report["columns"])

    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for col_idx in range(1, len(report["columns"]) + 1):
        cell = ws.cell(row=3, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font

    for row in report["rows"]:
        ws.append([row.get(col, "") for col in report["columns"]])

    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=12)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 42)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def export_report_pdf(report: Dict[str, Any]) -> bytes:
    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(f"<b>Music Academy Management System</b>", styles["Normal"]),
        Paragraph(report["title"], styles["Title"]),
        Spacer(1, 12),
    ]

    cols = report["columns"]
    data = [cols] + [[str(row.get(c, "")) for c in cols] for row in report["rows"]]
    if len(data) == 1:
        data.append(["No records found"] + [""] * (len(cols) - 1))

    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    return out.getvalue()
