from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from app.models.data_asset import AssetStatus


class DataAssetBase(BaseModel):
    file_name: str
    file_path: str
    file_size: int
    file_type: str
    md5: Optional[str] = None


class DataAssetCreate(DataAssetBase):
    project_id: int


class DataAssetUpdate(BaseModel):
    status: Optional[AssetStatus] = None


class DataAssetResponse(DataAssetBase):
    id: int
    project_id: int
    uploader_id: int
    status: AssetStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
