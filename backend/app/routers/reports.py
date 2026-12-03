from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_main_admin
from app.models.user import User
from app.schemas.report import ReportResponse
from app.services.report_service import (
    export_report_csv,
    export_report_excel,
    export_report_pdf,
    generate_report_data,
)

router = APIRouter(prefix="/reports", tags=["Reports & Analytics"])


@router.get("/{report_type}", response_model=ReportResponse)
def get_report(
    report_type: str,
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    staff_id: Optional[int] = Query(default=None),
    instrument_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_main_admin),
):
    data = generate_report_data(
        db,
        report_type=report_type,
        start_date=start_date,
        end_date=end_date,
        staff_id=staff_id,
        instrument_id=instrument_id,
    )
    return ReportResponse(**data)


@router.get("/{report_type}/export")
def export_report(
    report_type: str,
    format: str = Query(default="csv", pattern=r"^(csv|excel|pdf)$"),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    staff_id: Optional[int] = Query(default=None),
    instrument_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_main_admin),
):
    data = generate_report_data(
        db,
        report_type=report_type,
        start_date=start_date,
        end_date=end_date,
        staff_id=staff_id,
        instrument_id=instrument_id,
    )

    if format == "csv":
        content = export_report_csv(data)
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{report_type}.csv"'},
        )
    if format == "excel":
        content = export_report_excel(data)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{report_type}.xlsx"'},
        )
    if format == "pdf":
        content = export_report_pdf(data)
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{report_type}.pdf"'},
        )
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported format")
