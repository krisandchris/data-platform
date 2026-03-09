# VLM CV数据治理平台 - 实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 构建一个VLM CV数据治理平台，支持数据资产管理、VLM分析、Pipeline导出，功能覆盖元数据管理、版本控制、标签库、用户权限。

**Architecture:** 模块化单体架构，FastAPI后端 + React前端 + MySQL + Redis。VLM分析模块支持本地模型优先+API回退。

**Tech Stack:** Python(FastAPI), React, MySQL, Redis, SQLAlchemy, bcrypt, JWT

---

## 阶段一：项目基础设施搭建

### Task 1: 初始化项目结构

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/core/__init__.py`
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/crud/__init__.py`
- Create: `backend/app/db/__init__.py`
- Create: `frontend/package.json`

**Step 1: 创建后端 pyproject.toml**

```toml
[project]
name = "cv-data-platform"
version = "0.1.0"
description = "VLM CV Data Governance Platform"
requires-python = ">=3.10"
dependencies = [
    "fastapi>=0.109.0",
    "uvicorn[standard]>=0.27.0",
    "sqlalchemy>=2.0.0",
    "pymysql>=1.1.0",
    "redis>=5.0.0",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
    "python-multipart>=0.0.6",
    "pydantic>=2.5.0",
    "pydantic-settings>=2.1.0",
    "alembic>=1.13.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-asyncio>=0.23.0",
    "httpx>=0.26.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

**Step 2: 创建前端 package.json**

```json
{
  "name": "cv-data-platform-frontend",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview",
    "test": "vitest"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.21.0",
    "axios": "^1.6.0",
    "zustand": "^4.4.0"
  },
  "devDependencies": {
    "@types/react": "^18.2.0",
    "@types/react-dom": "^18.2.0",
    "@vitejs/plugin-react": "^4.2.0",
    "typescript": "^5.3.0",
    "vite": "^5.0.0",
    "vitest": "^1.0.0"
  }
}
```

**Step 3: Commit**

```bash
git add .
git commit -m "chore: initialize project structure"
```

---

### Task 2: 创建数据库配置和连接

**Files:**
- Create: `backend/app/core/config.py`
- Create: `backend/app/db/database.py`
- Create: `backend/app/db/__init__.py` (update)

**Step 1: 创建配置模块**

```python
# backend/app/core/config.py
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "CV Data Platform"
    DEBUG: bool = True
    SECRET_KEY: str = "change-me-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 24 * 60  # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = "password"
    DB_NAME: str = "cv_data_platform"

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    # Storage
    STORAGE_BASE_PATH: str = "/data/storage"

    @property
    def DATABASE_URL(self) -> str:
        return f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @property
    def REDIS_URL(self) -> str:
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
```

**Step 2: 创建数据库连接**

```python
# backend/app/db/database.py
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=3600,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

**Step 3: Commit**

```bash
git add backend/
git commit -m "feat: add database configuration and connection"
```

---

### Task 3: 创建基础数据模型

**Files:**
- Create: `backend/app/models/user.py`
- Create: `backend/app/models/project.py`
- Create: `backend/app/models/data_asset.py`
- Create: `backend/app/models/metadata.py`
- Create: `backend/app/models/vlm_analysis.py`
- Create: `backend/app/models/data_version.py`
- Create: `backend/app/models/tag_library.py`
- Create: `backend/app/models/task_queue.py`

**Step 1: 创建 User 模型**

```python
# backend/app/models/user.py
from sqlalchemy import Column, Integer, String, DateTime, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.db.database import Base


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    ENGINEER = "engineer"
    VIEWER = "viewer"


class User(Base):
    __tablename__ = "user"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.VIEWER)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    projects = relationship("Project", back_populates="creator")
    uploaded_assets = relationship("DataAsset", back_populates="uploader")
    data_versions = relationship("DataVersion", back_populates="creator")
```

**Step 2: 创建 Project 模型**

```python
# backend/app/models/project.py
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.database import Base


class Project(Base):
    __tablename__ = "project"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    description = Column(Text)
    storage_path = Column(String(500), nullable=False)
    created_by = Column(Integer, ForeignKey("user.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    creator = relationship("User", back_populates="projects")
    assets = relationship("DataAsset", back_populates="project")
```

**Step 3: 创建 DataAsset 模型**

```python
# backend/app/models/data_asset.py
from sqlalchemy import Column, Integer, String, BigInteger, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.db.database import Base


class AssetStatus(str, enum.Enum):
    UPLOADING = "uploading"
    UPLOADED = "uploaded"
    ANALYZING = "analyzing"
    ANALYZED = "analyzed"
    ERROR = "error"


class DataAsset(Base):
    __tablename__ = "data_asset"

    id = Column(Integer, primary_key=True, index=True)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(BigInteger, nullable=False)
    file_type = Column(String(50), nullable=False)
    md5 = Column(String(32), index=True)
    project_id = Column(Integer, ForeignKey("project.id"), nullable=False, index=True)
    uploader_id = Column(Integer, ForeignKey("user.id"), nullable=False)
    status = Column(Enum(AssetStatus), default=AssetStatus.UPLOADED, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    project = relationship("Project", back_populates="assets")
    uploader = relationship("User", back_populates="uploaded_assets")
    metadata = relationship("DataAssetMetadata", back_populates="asset", cascade="all, delete-orphan")
    vlm_analysis = relationship("VLMAnalysis", back_populates="asset", uselist=False)
    versions = relationship("DataVersion", back_populates="asset", cascade="all, delete-orphan")
```

**Step 4: 创建其他模型**

```python
# backend/app/models/metadata.py
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.db.database import Base


class MetadataSource(str, enum.Enum):
    SYSTEM = "system"
    VLM = "vlm"
    MANUAL = "manual"


class DataAssetMetadata(Base):
    __tablename__ = "data_asset_metadata"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("data_asset.id"), nullable=False, index=True)
    key = Column(String(100), nullable=False)
    value = Column(Text)
    source = Column(Enum(MetadataSource), default=MetadataSource.MANUAL)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    asset = relationship("DataAsset", back_populates="metadata")

    __table_args__ = (
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )
```

```python
# backend/app/models/vlm_analysis.py
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.db.database import Base


class AnalysisStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VLMAnalysis(Base):
    __tablename__ = "vlm_analysis"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("data_asset.id"), nullable=False, unique=True, index=True)
    scene = Column(String(500))
    lighting = Column(String(500))
    weather = Column(String(500))
    quality_score = Column(Integer)
    quality_issues = Column(JSON)
    custom_tags = Column(JSON)
    model_used = Column(String(100))
    model_response = Column(Text)
    status = Column(Enum(AnalysisStatus), default=AnalysisStatus.PENDING)
    error_message = Column(Text)
    analyzed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    asset = relationship("DataAsset", back_populates="vlm_analysis")
```

```python
# backend/app/models/data_version.py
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
```

```python
# backend/app/models/tag_library.py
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
```

```python
# backend/app/models/task_queue.py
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
```

**Step 5: Commit**

```bash
git add backend/
git commit -m "feat: add database models"
```

---

## 阶段二：认证模块

### Task 4: 创建认证 Schema 和依赖

**Files:**
- Create: `backend/app/schemas/token.py`
- Create: `backend/app/schemas/user.py`
- Create: `backend/app/core/security.py`
- Create: `backend/app/deps/auth.py`

**Step 1: 创建 Token Schema**

```python
# backend/app/schemas/token.py
from pydantic import BaseModel


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: str | None = None
    username: str | None = None
    role: str | None = None
```

**Step 2: 创建 User Schema**

```python
# backend/app/schemas/user.py
from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional
from app.models.user import UserRole


class UserBase(BaseModel):
    username: str
    email: EmailStr


class UserCreate(UserBase):
    password: str
    role: UserRole = UserRole.VIEWER


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    role: Optional[UserRole] = None


class UserResponse(UserBase):
    id: int
    role: UserRole
    created_at: datetime

    class Config:
        from_attributes = True
```

**Step 3: 创建安全模块**

```python
# backend/app/core/security.py
from datetime import datetime, timedelta
from typing import Any, Optional
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security2PasswordBearer

 import OAuthfrom app.core.config import settings
from app.db.database import get_db
from app.models.user import User
from sqlalchemy.orm import Session

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(subject: str, username: str, role: str, expires_delta: Optional[timedelta] = None) -> str:
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {
        "sub": subject,
        "username": username,
        "role": role,
        "exp": expire,
        "iat": datetime.utcnow(),
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")
    return encoded_jwt


def create_refresh_token(subject: str) -> str:
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode = {"sub": subject, "exp": expire, "iat": datetime.utcnow()}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")
    return encoded_jwt


def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
```

**Step 4: 创建认证依赖**

```python
# backend/app/deps/auth.py
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.db.database import get_db
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    payload = decode_token(token)
    user_id: str = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )

    user = db.query(User).filter(User.id == int(user_id)).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return user


def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    return current_user
```

**Step 5: Commit**

```bash
git add backend/
git commit -m "feat: add authentication schemas and dependencies"
```

---

### Task 5: 创建认证 API 路由

**Files:**
- Create: `backend/app/api/v1/auth.py`
- Modify: `backend/app/api/v1/__init__.py`

**Step 1: 创建认证路由**

```python
# backend/app/api/v1/auth.py
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.db.database import get_db
from app.models.user import User
from app.schemas.token import Token
from app.schemas.user import UserCreate, UserResponse
from app.deps.auth import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        subject=str(user.id),
        username=user.username,
        role=user.role.value,
    )
    refresh_token = create_refresh_token(subject=str(user.id))

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
    )


@router.post("/refresh", response_model=Token)
def refresh_token(
    refresh_token: str,
    db: Session = Depends(get_db),
):
    payload = decode_token(refresh_token)
    user_id: str = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    access_token = create_access_token(
        subject=str(user.id),
        username=user.username,
        role=user.role.value,
    )
    new_refresh_token = create_refresh_token(subject=str(user.id))

    return Token(
        access_token=access_token,
        refresh_token=new_refresh_token,
    )


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    user_create: UserCreate,
    db: Session = Depends(get_db),
):
    # Check if username exists
    existing_user = db.query(User).filter(User.username == user_create.username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered",
        )

    # Check if email exists
    existing_email = db.query(User).filter(User.email == user_create.email).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # Create user
    user = User(
        username=user_create.username,
        email=user_create.email,
        password_hash=get_password_hash(user_create.password),
        role=user_create.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return user


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
```

**Step 2: 更新 __init__.py**

```python
# backend/app/api/v1/__init__.py
from fastapi import APIRouter
from app.api.v1 import auth

api_router = APIRouter()
api_router.include_router(auth.router)
```

**Step 3: Commit**

```bash
git add backend/
git commit -m "feat: add authentication API routes"
```

---

## 阶段三：项目和数据资产模块

### Task 6: 创建项目和资产 CRUD

**Files:**
- Create: `backend/app/crud/project.py`
- Create: `backend/app/crud/data_asset.py`
- Create: `backend/app/schemas/project.py`
- Create: `backend/app/schemas/data_asset.py`

**Step 1: 创建 Project CRUD**

```python
# backend/app/crud/project.py
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectUpdate


def get_projects(db: Session, skip: int = 0, limit: int = 100) -> List[Project]:
    return db.query(Project).offset(skip).limit(limit).all()


def get_project(db: Session, project_id: int) -> Optional[Project]:
    return db.query(Project).filter(Project.id == project_id).first()


def create_project(db: Session, project: ProjectCreate, user_id: int) -> Project:
    db_project = Project(
        name=project.name,
        description=project.description,
        storage_path=project.storage_path,
        created_by=user_id,
    )
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project


def update_project(db: Session, project_id: int, project: ProjectUpdate) -> Optional[Project]:
    db_project = get_project(db, project_id)
    if not db_project:
        return None

    update_data = project.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_project, field, value)

    db.commit()
    db.refresh(db_project)
    return db_project


def delete_project(db: Session, project_id: int) -> bool:
    db_project = get_project(db, project_id)
    if not db_project:
        return False
    db.delete(db_project)
    db.commit()
    return True
```

**Step 2: 创建 DataAsset CRUD**

```python
# backend/app/crud/data_asset.py
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models.data_asset import DataAsset, AssetStatus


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
```

**Step 3: 创建 Schemas**

```python
# backend/app/schemas/project.py
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    storage_path: str


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    storage_path: Optional[str] = None


class ProjectResponse(ProjectBase):
    id: int
    created_by: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
```

```python
# backend/app/schemas/data_asset.py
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
```

**Step 4: Commit**

```bash
git add backend/
git commit -m "feat: add project and data asset CRUD"
```

---

### Task 7: 创建项目和资产 API

**Files:**
- Create: `backend/app/api/v1/projects.py`
- Create: `backend/app/api/v1/assets.py`
- Modify: `backend/app/api/v1/__init__.py`

**Step 1: 创建项目 API**

```python
# backend/app/api/v1/projects.py
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.crud import project as crud_project
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse
from app.deps.auth import get_current_user
from app.models.user import User

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=List[ProjectResponse])
def list_projects(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return crud_project.get_projects(db, skip=skip, limit=limit)


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    project: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return crud_project.create_project(db, project, user_id=current_user.id)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db_project = crud_project.get_project(db, project_id)
    if not db_project:
        raise HTTPException(status_code=404, detail="Project not found")
    return db_project


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    project: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db_project = crud_project.update_project(db, project_id, project)
    if not db_project:
        raise HTTPException(status_code=404, detail="Project not found")
    return db_project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    success = crud_project.delete_project(db, project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")
```

**Step 2: 创建资产 API**

```python
# backend/app/api/v1/assets.py
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.crud import data_asset as crud_asset
from app.schemas.data_asset import DataAssetCreate, DataAssetUpdate, DataAssetResponse
from app.deps.auth import get_current_user
from app.models.user import User
from app.models.data_asset import AssetStatus

router = APIRouter(prefix="/assets", tags=["assets"])


@router.get("", response_model=List[DataAssetResponse])
def list_assets(
    project_id: Optional[int] = None,
    status: Optional[AssetStatus] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return crud_asset.get_assets(db, project_id=project_id, status=status, skip=skip, limit=limit)


@router.post("", response_model=DataAssetResponse, status_code=status.HTTP_201_CREATED)
def create_asset(
    asset: DataAssetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Verify project exists
    from app.crud import project as crud_project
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
```

**Step 3: 更新 CRUD 添加缺失函数**

```python
# backend/app/crud/data_asset.py 添加
def create_asset(db: Session, asset: DataAssetCreate, user_id: int) -> DataAsset:
    from app.models.data_asset import DataAsset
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
```

**Step 4: Commit**

```bash
git add backend/
git commit -m "feat: add project and data asset API routes"
```

---

## 阶段四：VLM分析模块

### Task 8: VLM模型管理

**Files:**
- Create: `backend/app/services/vlm_manager.py`
- Create: `backend/app/crud/vlm_analysis.py`
- Create: `backend/app/schemas/vlm_analysis.py`

**Step 1: 创建 VLM 管理器**

```python
# backend/app/services/vlm_manager.py
from typing import Optional, List, Dict
import os
import subprocess
import requests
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
```

**Step 2: 创建 VLM Analysis CRUD**

```python
# backend/app/crud/vlm_analysis.py
from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime

from app.models.vlm_analysis import VLMAnalysis, AnalysisStatus
from app.schemas.vlm_analysis import VLMAnalysisCreate, VLMAnalysisUpdate


def get_analysis(db: Session, asset_id: int) -> Optional[VLMAnalysis]:
    return db.query(VLMAnalysis).filter(VLMAnalysis.asset_id == asset_id).first()


def create_analysis(db: Session, asset_id: int) -> VLMAnalysis:
    db_analysis = VLMAnalysis(
        asset_id=asset_id,
        status=AnalysisStatus.PENDING,
    )
    db.add(db_analysis)
    db.commit()
    db.refresh(db_analysis)
    return db_analysis


def update_analysis(
    db: Session,
    asset_id: int,
    analysis_update: VLMAnalysisUpdate,
) -> Optional[VLMAnalysis]:
    db_analysis = get_analysis(db, asset_id)
    if not db_analysis:
        return None

    update_data = analysis_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_analysis, field, value)

    if analysis_update.status == AnalysisStatus.COMPLETED:
        db_analysis.analyzed_at = datetime.utcnow()

    db.commit()
    db.refresh(db_analysis)
    return db_analysis
```

**Step 3: 创建 VLM Schema**

```python
# backend/app/schemas/vlm_analysis.py
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Dict, Any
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
```

**Step 4: Commit**

```bash
git add backend/
git commit -m "feat: add VLM analysis module"
```

---

### Task 9: VLM分析 API

**Files:**
- Create: `backend/app/api/v1/vlm.py`

**Step 1: 创建 VLM API**

```python
# backend/app/api/v1/vlm.py
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.crud import data_asset as crud_asset
from app.crud import vlm_analysis as crud_vlm
from app.schemas.vlm_analysis import VLMAnalysisResponse, VLMAnalysisUpdate
from app.deps.auth import get_current_user
from app.models.user import User
from app.models.vlm_analysis import AnalysisStatus
from app.services.vlm_manager import vlm_manager

router = APIRouter(prefix="/vlm", tags=["vlm"])


@router.post("/models", status_code=status.HTTP_201_CREATED)
def register_model(
    name: str,
    model_type: str,  # "local" or "api"
    endpoint: str = None,
    api_key: str = None,
    model_path: str = None,
    priority: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.services.vlm_manager import VLMModelConfig
    model = VLMModelConfig(
        name=name,
        type=model_type,
        endpoint=endpoint,
        api_key=api_key,
        model_path=model_path,
        priority=priority,
    )
    vlm_manager.register_model(model)
    return {"message": "Model registered", "name": name}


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
            {"status": "analyzed"},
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
```

**Step 2: 更新 __init__.py**

```python
# backend/app/api/v1/__init__.py
from fastapi import APIRouter
from app.api.v1 import auth, projects, assets, vlm

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(assets.router)
api_router.include_router(vlm.router)
```

**Step 3: Commit**

```bash
git add backend/
git commit -m "feat: add VLM analysis API"
```

---

## 阶段五：主应用入口

### Task 10: 创建 FastAPI 应用入口

**Files:**
- Create: `backend/app/main.py`

**Step 1: 创建主应用**

```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.v1 import api_router

app = FastAPI(
    title=settings.APP_NAME,
    openapi_url="/api/v1/openapi.json",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
def health_check():
    return {"status": "healthy"}
```

**Step 2: 创建 uvicorn 入口**

```python
# backend/app/__main__.py
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
```

**Step 3: Commit**

```bash
git add backend/
git commit -m "feat: add FastAPI application entry point"
```

---

## 阶段六：CLI 工具

### Task 11: 创建 CLI 工具

**Files:**
- Create: `backend/pyproject.toml` (update with CLI entry point)

**Step 1: 更新 pyproject.toml 添加 CLI**

```toml
[project.scripts]
cv-data = "app.cli:main"
```

**Step 2: 创建 CLI 模块**

```python
# backend/app/cli.py
import click
import requests
from pathlib import Path


API_BASE = "http://localhost:8000/api/v1"


@click.group()
def cli():
    """CV Data Platform CLI"""
    pass


@cli.group()
def auth():
    """Authentication commands"""
    pass


@auth.command()
@click.option("--server", default="http://localhost:8000", help="API server URL")
@click.option("--username", required=True, help="Username")
@click.option("--password", prompt=True, hide_input=True, help="Password")
def login(server: str, username: str, password: str):
    """Login to the platform"""
    response = requests.post(
        f"{server}/api/v1/auth/login",
        data={"username": username, "password": password},
    )
    if response.status_code == 200:
        data = response.json()
        click.echo(f"Login successful! Token: {data['access_token'][:20]}...")
    else:
        click.echo(f"Login failed: {response.text}")


@cli.group()
def project():
    """Project commands"""
    pass


@project.command("list")
def list_projects():
    """List all projects"""
    click.echo("Listing projects...")


@project.command("create")
@click.option("--name", required=True, help="Project name")
@click.option("--path", required=True, help="Storage path")
def create_project(name: str, path: str):
    """Create a new project"""
    click.echo(f"Creating project: {name}")


@cli.group()
def asset():
    """Asset commands"""
    pass


@asset.command("list")
@click.option("--project", help="Project name")
def list_assets(project: str):
    """List assets"""
    click.echo("Listing assets...")


@asset.command("upload")
@click.argument("path", type=click.Path(exists=True))
@click.option("--project", required=True, help="Project name")
def upload_asset(path: str, project: str):
    """Upload an asset"""
    click.echo(f"Uploading: {path}")


@cli.group()
def vlm():
    """VLM analysis commands"""
    pass


@vlm.command("models")
def list_models():
    """List available VLM models"""
    click.echo("Available VLM models...")


@vlm.command("analyze")
@click.argument("asset_id")
def analyze(asset_id: str):
    """Analyze an asset"""
    click.echo(f"Analyzing asset: {asset_id}")


def main():
    cli()


if __name__ == "__main__":
    main()
```

**Step 3: Commit**

```bash
git add backend/
git commit -m "feat: add CLI tool"
```

---

## 下一步

实现计划已完成。此计划涵盖：

1. **阶段一**：项目基础设施搭建
2. **阶段二**：认证模块
3. **阶段三**：项目和资产模块
4. **阶段四**：VLM分析模块
5. **阶段五**：主应用入口
6. **阶段六**：CLI工具

后续还需添加：
- 前端 React 应用（页面、组件）
- Pipeline 模块（数据导出、预处理）
- 标签库管理
- 用户管理界面

**Plan complete and saved to `docs/plans/2026-03-09-vlm-cv-data-platform-implementation-plan.md`.**

---

**Two execution options:**

1. **Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration

2. **Parallel Session (separate)** - Open new session with executing-plans, batch execution with checkpoints

Which approach?
