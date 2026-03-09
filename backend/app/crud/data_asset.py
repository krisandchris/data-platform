from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models.data_asset import DataAsset, AssetStatus
from app.schemas.data_asset import DataAssetCreate, DataAssetUpdate


def get_assets(
    db: Session,
    project_id: Optional[int] = None,
    status: Optional[AssetStatus] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[DataAsset]:
    query = db.query(DataAsset)
    if project_id:
        query = query.filter(DataAsset.project_id == project_id)
    if status:
        query = query.filter(DataAsset.status == status)
    return query.offset(skip).limit(limit).all()


def get_asset(db: Session, asset_id: int) -> Optional[DataAsset]:
    return db.query(DataAsset).filter(DataAsset.id == asset_id).first()


def search_assets(
    db: Session,
    project_id: int,
    tags: Optional[dict] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[DataAsset]:
    query = db.query(DataAsset).filter(DataAsset.project_id == project_id)

    if tags:
        from app.models.metadata import DataAssetMetadata
        for key, value in tags.items():
            query = query.join(DataAssetMetadata).filter(
                DataAssetMetadata.key == key,
                DataAssetMetadata.value.like(f"%{value}%")
            )

    return query.offset(skip).limit(limit).all()


def create_asset(db: Session, asset: DataAssetCreate, user_id: int) -> DataAsset:
    db_asset = DataAsset(
        file_name=asset.file_name,
        file_path=asset.file_path,
        file_size=asset.file_size,
        file_type=asset.file_type,
        md5=asset.md5,
        project_id=asset.project_id,
        uploader_id=user_id,
    )
    db.add(db_asset)
    db.commit()
    db.refresh(db_asset)
    return db_asset


def update_asset(db: Session, asset_id: int, asset_update: DataAssetUpdate) -> Optional[DataAsset]:
    db_asset = get_asset(db, asset_id)
    if not db_asset:
        return None

    update_data = asset_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_asset, field, value)

    db.commit()
    db.refresh(db_asset)
    return db_asset


def delete_asset(db: Session, asset_id: int) -> bool:
    db_asset = get_asset(db, asset_id)
    if not db_asset:
        return False
    db.delete(db_asset)
    db.commit()
    return True
