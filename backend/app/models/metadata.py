from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.db.base import Base


class MetadataSource(str, enum.Enum):
    SYSTEM = "system"
    VLM = "vlm"
    MANUAL = "manual"


class DataAssetMetadata(Base):
    __tablename__ = "data_asset_metadata"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("data_asset.id"), nullable=False, index=True)
    key = Column(String(100), nullable=False)
    value = Column(Text)
    source = Column(Enum(MetadataSource), default=MetadataSource.MANUAL)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    asset = relationship("DataAsset", back_populates="asset_metadata")

    __table_args__ = (
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )
