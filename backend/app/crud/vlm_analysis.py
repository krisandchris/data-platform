from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime

from app.models.vlm_analysis import VLMAnalysis, AnalysisStatus
from app.schemas.vlm_analysis import VLMAnalysisUpdate


def get_analysis(db: Session, asset_id: int) -> Optional[VLMAnalysis]:
    return db.query(VLMAnalysis).filter(VLMAnalysis.asset_id == asset_id).first()


def create_analysis(db: Session, asset_id: int) -> VLMAnalysis:
    db_analysis = VLMAnalysis(
        asset_id=asset_id,
        status=AnalysisStatus.PENDING,
    )
    db.add(db_analysis)
    db.commit()
    db.refresh(db_analysis)
    return db_analysis


def update_analysis(
    db: Session,
    asset_id: int,
    analysis_update: VLMAnalysisUpdate,
) -> Optional[VLMAnalysis]:
    db_analysis = get_analysis(db, asset_id)
    if not db_analysis:
        return None

    update_data = analysis_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_analysis, field, value)

    if analysis_update.status == AnalysisStatus.COMPLETED:
        db_analysis.analyzed_at = datetime.utcnow()

    db.commit()
    db.refresh(db_analysis)
    return db_analysis
