from sqlalchemy import Column, Integer, String, BigInteger, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.database import Base


class DataVersion(Base):
    __tablename__ = "data_version"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("data_asset.id"), nullable=False, index=True)
    version_num = Column(Integer, nullable=False)
    file_path = Column(String(500), nullable=False)
    file_hash = Column(String(32), nullable=False)
    file_size = Column(BigInteger, nullable=False)
    created_by = Column(Integer, ForeignKey("user.id"), nullable=False)
    comment = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    asset = relationship("DataAsset", back_populates="versions")
    creator = relationship("User", back_populates="data_versions")
