from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.crud import data_asset as crud_asset
from app.crud import project as crud_project
from app.schemas.data_asset import DataAssetCreate, DataAssetUpdate, DataAssetResponse
from app.deps.auth import get_current_user
from app.models.user import User
from app.models.data_asset import AssetStatus

router = APIRouter(prefix="/assets", tags=["assets"])


@router.get("", response_model=List[DataAssetResponse])
def list_assets(
    project_id: Optional[int] = None,
    asset_status: Optional[AssetStatus] = Query(None, alias="status"),
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return crud_asset.get_assets(db, project_id=project_id, status=asset_status, skip=skip, limit=limit)


@router.post("", response_model=DataAssetResponse, status_code=status.HTTP_201_CREATED)
def create_asset(
    asset: DataAssetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Verify project exists
    db_project = crud_project.get_project(db, asset.project_id)
    if not db_project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Create asset
    db_asset = crud_asset.create_asset(db, asset, user_id=current_user.id)
    return db_asset


@router.get("/{asset_id}", response_model=DataAssetResponse)
def get_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db_asset = crud_asset.get_asset(db, asset_id)
    if not db_asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return db_asset


@router.put("/{asset_id}", response_model=DataAssetResponse)
def update_asset(
    asset_id: int,
    asset_update: DataAssetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db_asset = crud_asset.update_asset(db, asset_id, asset_update)
    if not db_asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return db_asset


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    success = crud_asset.delete_asset(db, asset_id)
    if not success:
        raise HTTPException(status_code=404, detail="Asset not found")
