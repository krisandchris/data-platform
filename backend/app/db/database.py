from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.base import Base

# Import all models to ensure SQLAlchemy relationships work
from app.models.user import User
from app.models.project import Project
from app.models.data_asset import DataAsset
from app.models.metadata import DataAssetMetadata
from app.models.vlm_analysis import VLMAnalysis
from app.models.data_version import DataVersion
from app.models.tag_library import TagLibrary
from app.models.task_queue import TaskQueue

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=3600,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
