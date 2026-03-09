from typing import Optional, List, Dict
import os
from pydantic import BaseModel


class VLMModelConfig(BaseModel):
    name: str
    type: str  # "local" or "api"
    endpoint: Optional[str] = None
    api_key: Optional[str] = None
    model_path: Optional[str] = None
    priority: int = 0  # Lower = higher priority


class VLMManager:
    def __init__(self):
        self.models: List[VLMModelConfig] = []

    def register_model(self, model: VLMModelConfig):
        self.models.append(model)
        self.models.sort(key=lambda x: x.priority)

    def get_available_model(self) -> Optional[VLMModelConfig]:
        for model in self.models:
            if model.type == "local" and model.model_path:
                if os.path.exists(model.model_path):
                    return model
            elif model.type == "api":
                if model.api_key:
                    return model
        return None

    def analyze_image(self, image_path: str, model: Optional[VLMModelConfig] = None) -> Dict:
        if model is None:
            model = self.get_available_model()
            if model is None:
                raise Exception("No available VLM model")

        if model.type == "local":
            return self._analyze_with_local(image_path, model)
        else:
            return self._analyze_with_api(image_path, model)

    def _analyze_with_local(self, image_path: str, model: VLMModelConfig) -> Dict:
        # Placeholder for local model inference
        # In production, implement with LLaVA, Qwen-VL, etc.
        return {
            "scene": ["未知"],
            "lighting": ["未知"],
            "weather": None,
            "quality_score": 0,
            "quality_issues": [],
            "custom_tags": {},
            "model_used": model.name,
        }

    def _analyze_with_api(self, image_path: str, model: VLMModelConfig) -> Dict:
        # Placeholder for API-based inference
        # In production, implement with OpenAI Vision, Qwen-VL API, etc.
        return {
            "scene": ["未知"],
            "lighting": ["未知"],
            "weather": None,
            "quality_score": 0,
            "quality_issues": [],
            "custom_tags": {},
            "model_used": model.name,
        }


vlm_manager = VLMManager()
