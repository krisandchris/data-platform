from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, JSON, Text
from datetime import datetime
import enum

from app.db.database import Base


class TaskType(str, enum.Enum):
    VLM_ANALYSIS = "vlm_analysis"
    EXPORT = "export"
    PREPROCESS = "preprocess"


class TaskTargetType(str, enum.Enum):
    ASSET = "asset"
    PROJECT = "project"
    DATASET = "dataset"


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskQueue(Base):
    __tablename__ = "task_queue"

    id = Column(Integer, primary_key=True, index=True)
    task_type = Column(Enum(TaskType), nullable=False, index=True)
    target_id = Column(Integer, nullable=False)
    target_type = Column(Enum(TaskTargetType), nullable=False)
    params = Column(JSON)
    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING, index=True)
    result = Column(JSON)
    error_message = Column(Text)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
