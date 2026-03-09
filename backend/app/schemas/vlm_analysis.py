from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict, Any
from app.models.vlm_analysis import AnalysisStatus


class VLMAnalysisBase(BaseModel):
    scene: Optional[str] = None
    lighting: Optional[str] = None
    weather: Optional[str] = None
    quality_score: Optional[int] = None
    quality_issues: Optional[Dict[str, Any]] = None
    custom_tags: Optional[Dict[str, Any]] = None


class VLMAnalysisCreate(VLMAnalysisBase):
    pass


class VLMAnalysisUpdate(BaseModel):
    scene: Optional[str] = None
    lighting: Optional[str] = None
    weather: Optional[str] = None
    quality_score: Optional[int] = None
    quality_issues: Optional[Dict[str, Any]] = None
    custom_tags: Optional[Dict[str, Any]] = None
    model_used: Optional[str] = None
    model_response: Optional[str] = None
    status: Optional[AnalysisStatus] = None
    error_message: Optional[str] = None


class VLMAnalysisResponse(VLMAnalysisBase):
    id: int
    asset_id: int
    model_used: Optional[str] = None
    model_response: Optional[str] = None
    status: AnalysisStatus
    error_message: Optional[str] = None
    analyzed_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True
