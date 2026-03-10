from sqlalchemy import Column, Integer, String, BigInteger, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.db.base import Base


class AssetStatus(str, enum.Enum):
    UPLOADING = "uploading"
    UPLOADED = "uploaded"
    ANALYZING = "analyzing"
    ANALYZED = "analyzed"
    ERROR = "error"


class DataAsset(Base):
    __tablename__ = "data_asset"

    id = Column(Integer, primary_key=True, index=True)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(BigInteger, nullable=False)
    file_type = Column(String(50), nullable=False)
    md5 = Column(String(32), index=True)
    project_id = Column(Integer, ForeignKey("project.id"), nullable=False, index=True)
    uploader_id = Column(Integer, ForeignKey("user.id"), nullable=False)
    status = Column(Enum(AssetStatus), default=AssetStatus.UPLOADED, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    project = relationship("Project", back_populates="assets")
    uploader = relationship("User", back_populates="uploaded_assets")
    asset_metadata = relationship("DataAssetMetadata", back_populates="asset", cascade="all, delete-orphan")
    vlm_analysis = relationship("VLMAnalysis", back_populates="asset", uselist=False)
    versions = relationship("DataVersion", back_populates="asset", cascade="all, delete-orphan")
