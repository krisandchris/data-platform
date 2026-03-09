from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.db.database import get_db
from app.crud import data_asset as crud_asset
from app.crud import vlm_analysis as crud_vlm
from app.schemas.vlm_analysis import VLMAnalysisResponse, VLMAnalysisUpdate
from app.deps.auth import get_current_user
from app.models.user import User
from app.models.vlm_analysis import AnalysisStatus
from app.models.data_asset import AssetStatus
from app.services.vlm_manager import vlm_manager, VLMModelConfig

router = APIRouter(prefix="/vlm", tags=["vlm"])


class RegisterModelRequest(BaseModel):
    name: str
    model_type: str
    endpoint: Optional[str] = None
    api_key: Optional[str] = None
    model_path: Optional[str] = None
    priority: int = 0


@router.post("/models", status_code=status.HTTP_201_CREATED)
def register_model(
    request: RegisterModelRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    model = VLMModelConfig(
        name=request.name,
        type=request.model_type,
        endpoint=request.endpoint,
        api_key=request.api_key,
        model_path=request.model_path,
        priority=request.priority,
    )
    vlm_manager.register_model(model)
    return {"message": "Model registered", "name": request.name}


@router.get("/models")
def list_models():
    return [
        {
            "name": m.name,
            "type": m.type,
            "priority": m.priority,
        }
        for m in vlm_manager.models
    ]


@router.post("/analyze/{asset_id}", response_model=VLMAnalysisResponse)
def analyze_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Get asset
    asset = crud_asset.get_asset(db, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    # Create or get analysis record
    analysis = crud_vlm.get_analysis(db, asset_id)
    if not analysis:
        analysis = crud_vlm.create_analysis(db, asset_id)

    # Update status to processing
    analysis = crud_vlm.update_analysis(
        db,
        asset_id,
        VLMAnalysisUpdate(status=AnalysisStatus.PROCESSING),
    )

    # Update asset status
    crud_asset.update_asset(
        db,
        asset_id,
        DataAssetUpdate(status=AssetStatus.ANALYZING),
    )

    try:
        # Run VLM analysis
        result = vlm_manager.analyze_image(asset.file_path)

        # Update with results
        analysis = crud_vlm.update_analysis(
            db,
            asset_id,
            VLMAnalysisUpdate(
                scene=result.get("scene"),
                lighting=result.get("lighting"),
                weather=result.get("weather"),
                quality_score=result.get("quality_score"),
                quality_issues=result.get("quality_issues"),
                custom_tags=result.get("custom_tags"),
                model_used=result.get("model_used"),
                model_response=str(result),
                status=AnalysisStatus.COMPLETED,
            ),
        )

        # Update asset status
        crud_asset.update_asset(
            db,
            asset_id,
            DataAssetUpdate(status=AssetStatus.ANALYZED),
        )

    except Exception as e:
        analysis = crud_vlm.update_analysis(
            db,
            asset_id,
            VLMAnalysisUpdate(
                status=AnalysisStatus.FAILED,
                error_message=str(e),
            ),
        )
        crud_asset.update_asset(
            db,
            asset_id,
            DataAssetUpdate(status=AssetStatus.ERROR),
        )

    return analysis


@router.get("/analysis/{asset_id}", response_model=VLMAnalysisResponse)
def get_analysis(
    asset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    analysis = crud_vlm.get_analysis(db, asset_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return analysis


# Import needed for update
from app.schemas.data_asset import DataAssetUpdate
