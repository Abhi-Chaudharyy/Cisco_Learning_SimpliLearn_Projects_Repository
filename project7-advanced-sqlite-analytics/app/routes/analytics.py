from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.repositories.analytics import DeviceAnalytics, get_analytics

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/devices")
def device_analytics(session: Session = Depends(get_session)) -> DeviceAnalytics:
    return get_analytics(session)