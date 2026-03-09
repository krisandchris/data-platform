from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.db.database import Base


class AnalysisStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VLMAnalysis(Base):
    __tablename__ = "vlm_analysis"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("data_asset.id"), nullable=False, unique=True, index=True)
    scene = Column(String(500))
    lighting = Column(String(500))
    weather = Column(String(500))
    quality_score = Column(Integer)
    quality_issues = Column(JSON)
    custom_tags = Column(JSON)
    model_used = Column(String(100))
    model_response = Column(Text)
    status = Column(Enum(AnalysisStatus), default=AnalysisStatus.PENDING)
    error_message = Column(Text)
    analyzed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    asset = relationship("DataAsset", back_populates="vlm_analysis")
