from sqlalchemy import Column, Integer, String, Text, DateTime, JSON
from datetime import datetime

from app.db.database import Base


class TagLibrary(Base):
    __tablename__ = "tag_library"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(50), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    values = Column(JSON, nullable=False)
    description = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)
