from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_staff_or_admin
from app.models.instrument import Instrument
from app.models.user import User
from app.schemas.instrument import InstrumentResponse

router = APIRouter(prefix="/instruments", tags=["Instruments"])


@router.get("", response_model=List[InstrumentResponse])
def list_instruments(
    db: Session = Depends(get_db),
    _: User = Depends(require_staff_or_admin),
):
    return (
        db.query(Instrument)
        .filter(Instrument.is_active.is_(True))
        .order_by(Instrument.id.asc())
        .all()
    )
