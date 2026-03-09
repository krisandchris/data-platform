# VLM CV数据治理平台 - 设计方案

**版本**: 1.0
**日期**: 2026-03-09
**状态**: 已确认

---

## 一、技术选型

| 组件 | 选择 | 说明 |
|------|------|------|
| 前端 | React | Web管理后台 |
| 后端 | Python (FastAPI) | API服务 |
| 数据库 | MySQL | 主数据库 |
| 缓存 | Redis | 任务队列、会话缓存 |
| 存储 | 本地/NAS | 文件存储 |
| 部署 | 私有化 | 内网部署 |
| 界面 | Web后台 + CLI | 多终端支持 |

---

## 二、系统架构

### 2.1 整体架构

```
┌─────────────────────────────────────────────────────────────────┐
│                     Web管理后台 (React)                          │
│   数据资产管理 | 标注管理 | Pipeline配置 | VLM分析 | 统计分析     │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   API网关层 (FastAPI)                            │
│            认证鉴权 | 请求路由 | 限流 | 日志                       │
└─────────────────────────────────────────────────────────────────┘
                              │
          ┌───────────────────┼───────────────────┐
          ▼                   ▼                   ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  资产管理模块    │ │  Pipeline模块   │ │  VLM分析模块    │
│  - 元数据管理   │ │  - 数据导出     │ │  - 分析任务     │
│  - 版本控制     │ │  - 预处理       │ │  - 模型管理    │
│  - 目录检索     │ │  - 校验         │ │  - 标签映射    │
└─────────────────┘ └─────────────────┘ └─────────────────┘
          │                   │                   │
          └───────────────────┼───────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      数据访问层 (SQLAlchemy)                      │
└─────────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
        ┌─────────┐    ┌──────────┐    ┌──────────┐
        │  MySQL  │    │  Redis   │    │  文件存储 │
        │         │    │  任务队列 │    │ (本地/NAS)│
        └─────────┘    └──────────┘    └──────────┘
                              │
                              ▼
                   ┌──────────────────┐
                   │   VLM分析引擎    │
                   │  ┌────────────┐  │
                   │  │ 本地模型   │──┼──▶ LLaVA/Qwen-VL
                   │  │ (优先)     │  │
                   │  └────────────┘  │
                   │  ┌────────────┐  │
                   │  │ API模型    │──┼──▶ GPT-4V/Qwen-VL API
                   │  │ (回退)     │  │
                   │  └────────────┘  │
                   └──────────────────┘
```

### 2.2 模块说明

| 模块 | 功能 |
|------|------|
| **资产管理模块** | 元数据管理、版本控制、目录检索、权限控制 |
| **Pipeline模块** | 数据导出、预处理、校验、Pipeline编排 |
| **VLM分析模块** | 分析任务、模型管理（本地优先+API回退）、标签映射 |
| **系统模块** | 用户权限、审计日志、系统配置 |

---

## 三、数据模型

### 3.1 实体关系

```
┌─────────────────┐       ┌─────────────────┐
│     User        │       │   DataAsset     │
│  ─────────────  │       │  ─────────────  │
│  id (PK)        │       │  id (PK)        │
│  username       │       │  file_name      │
│  email          │──────▶│  file_path      │
│  password_hash  │       │  file_size      │
│  role           │       │  file_type      │
│  created_at     │       │  md5            │
└─────────────────┘       │  project_id (FK)│
                          │  uploader_id(FK)│
                          │  status         │
                          │  created_at     │
                          │  updated_at     │
                          └────────┬────────┘
                                   │
          ┌────────────────────────┼────────────────────────┐
          ▼                        ▼                        ▼
┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│ DataAssetMetadata│     │  VLMAnalysis    │       │  DataVersion    │
│  ─────────────  │       │  ─────────────  │       │  ─────────────  │
│  id (PK)        │       │  id (PK)        │       │  id (PK)        │
│  asset_id (FK)  │◀───── │  asset_id (FK)  │       │  asset_id (FK)  │
│  key            │       │  scene          │       │  version_num    │
│  value          │       │  lighting       │       │  file_path      │
│  source         │       │  weather        │       │  file_hash      │
│  created_at     │       │  quality_score  │       │  created_by(FK) │
└─────────────────┘       │  quality_issues │       │  created_at     │
                          │  custom_tags    │       │  comment       │
                          │  model_used     │       └─────────────────┘
                          │  analyzed_at    │
                          │  status         │
                          └─────────────────┘
```

### 3.2 核心表结构

```sql
-- 用户表
CREATE TABLE user (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'manager', 'engineer', 'viewer') DEFAULT 'viewer',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 项目表
CREATE TABLE project (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    storage_path VARCHAR(500) NOT NULL,
    created_by INT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES user(id)
);

-- 数据资产表
CREATE TABLE data_asset (
    id INT PRIMARY KEY AUTO_INCREMENT,
    file_name VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_size BIGINT NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    md5 VARCHAR(32),
    project_id INT NOT NULL,
    uploader_id INT NOT NULL,
    status ENUM('uploading', 'uploaded', 'analyzing', 'analyzed', 'error') DEFAULT 'uploaded',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES project(id),
    FOREIGN KEY (uploader_id) REFERENCES user(id)
);

-- 元数据表 (Key-Value)
CREATE TABLE data_asset_metadata (
    id INT PRIMARY KEY AUTO_INCREMENT,
    asset_id INT NOT NULL,
    `key` VARCHAR(100) NOT NULL,
    value TEXT,
    source ENUM('system', 'vlm', 'manual') DEFAULT 'manual',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (asset_id) REFERENCES data_asset(id),
    UNIQUE KEY uk_asset_key (asset_id, `key`)
);

-- VLM分析结果表
CREATE TABLE vlm_analysis (
    id INT PRIMARY KEY AUTO_INCREMENT,
    asset_id INT NOT NULL UNIQUE,
    scene VARCHAR(500),
    lighting VARCHAR(500),
    weather VARCHAR(500),
    quality_score INT,
    quality_issues JSON,
    custom_tags JSON,
    model_used VARCHAR(100),
    model_response TEXT,
    status ENUM('pending', 'processing', 'completed', 'failed') DEFAULT 'pending',
    error_message TEXT,
    analyzed_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (asset_id) REFERENCES data_asset(id)
);

-- 数据版本表
CREATE TABLE data_version (
    id INT PRIMARY KEY AUTO_INCREMENT,
    asset_id INT NOT NULL,
    version_num INT NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_hash VARCHAR(32) NOT NULL,
    file_size BIGINT NOT NULL,
    created_by INT NOT NULL,
    comment VARCHAR(500),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (asset_id) REFERENCES data_asset(id),
    FOREIGN KEY (created_by) REFERENCES user(id),
    UNIQUE KEY uk_asset_version (asset_id, version_num)
);

-- 标签库表
CREATE TABLE tag_library (
    id INT PRIMARY KEY AUTO_INCREMENT,
    category VARCHAR(50) NOT NULL,
    name VARCHAR(100) NOT NULL,
    values JSON NOT NULL,
    description VARCHAR(500),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_category_name (category, name)
);

-- 任务队列表
CREATE TABLE task_queue (
    id INT PRIMARY KEY AUTO_INCREMENT,
    task_type ENUM('vlm_analysis', 'export', 'preprocess') NOT NULL,
    target_id INT NOT NULL,
    target_type ENUM('asset', 'project', 'dataset') NOT NULL,
    params JSON,
    status ENUM('pending', 'running', 'completed', 'failed') DEFAULT 'pending',
    result JSON,
    error_message TEXT,
    started_at DATETIME,
    completed_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 四、认证模块

### 4.1 认证方式：JWT Token

| 组件 | 说明 |
|------|------|
| **Access Token** | 有效期 24小时，用于API调用 |
| **Refresh Token** | 有效期 7天，用于续期 |
| **密码加密** | bcrypt |

### 4.2 密码要求

| 规则 | 说明 |
|------|------|
| 最小长度 | 8位 |
| 加密 | bcrypt hash 存储 |
| 首次登录 | 管理员创建用户时设置初始密码 |

### 4.3 Token Payload

```json
{
  "sub": "user_id",
  "username": "zhangsan",
  "role": "engineer",
  "exp": 1709999999,
  "iat": 1709913599
}
```

---

## 五、API接口

### 5.1 认证模块

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/v1/auth/login | 用户登录 |
| POST | /api/v1/auth/logout | 用户登出 |
| POST | /api/v1/auth/refresh | 刷新Token |
| GET | /api/v1/auth/me | 当前用户信息 |

### 5.2 用户模块

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/users | 用户列表 |
| POST | /api/v1/users | 创建用户 |
| GET | /api/v1/users/{id} | 用户详情 |
| PUT | /api/v1/users/{id} | 更新用户 |
| DELETE | /api/v1/users/{id} | 删除用户 |

### 5.3 项目模块

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/projects | 项目列表 |
| POST | /api/v1/projects | 创建项目 |
| GET | /api/v1/projects/{id} | 项目详情 |
| PUT | /api/v1/projects/{id} | 更新项目 |
| DELETE | /api/v1/projects/{id} | 删除项目 |
| GET | /api/v1/projects/{id}/stats | 项目统计 |

### 5.4 数据资产模块

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/assets | 资产列表（支持分页、筛选） |
| POST | /api/v1/assets | 上传资产 |
| GET | /api/v1/assets/{id} | 资产详情 |
| PUT | /api/v1/assets/{id} | 更新资产 |
| DELETE | /api/v1/assets/{id} | 删除资产 |
| GET | /api/v1/assets/{id}/versions | 版本历史 |
| POST | /api/v1/assets/{id}/versions | 创建新版本 |
| GET | /api/v1/assets/{id}/metadata | 获取元数据 |
| PUT | /api/v1/assets/{id}/metadata | 批量更新元数据 |
| GET | /api/v1/assets/{id}/download | 下载原文件 |
| GET | /api/v1/assets/{id}/thumbnail | 获取缩略图 |

### 5.5 VLM分析模块

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/vlm/models | 可用模型列表 |
| POST | /api/v1/vlm/models | 注册模型 |
| POST | /api/v1/vlm/analyze | 发起分析任务 |
| GET | /api/v1/vlm/tasks/{id} | 查询分析结果 |
| POST | /api/v1/vlm/analyze/batch | 批量分析 |

### 5.6 Pipeline模块

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/pipeline/templates | 预定义模板 |
| POST | /api/v1/pipeline/run | 执行Pipeline |
| GET | /api/v1/pipeline/tasks/{id} | 任务状态 |
| GET | /api/v1/pipeline/tasks | 任务列表 |

### 5.7 标签库模块

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/tags | 标签列表 |
| POST | /api/v1/tags | 创建标签 |
| PUT | /api/v1/tags/{id} | 更新标签 |
| DELETE | /api/v1/tags/{id} | 删除标签 |

---

## 六、VLM分析模块

### 6.1 分析方式

- **触发方式**: 手动触发
- **模型优先级**: 本地模型优先，API作为回退
- **支持模型**: LLaVA, Qwen-VL (本地) / GPT-4V, Qwen-VL API (远程)

### 6.2 分析维度

| 维度 | 说明 |
|------|------|
| 场景(scene) | 室内/室外/城市/自然/工业等 |
| 光照(lighting) | 强光/弱光/逆光/夜景/阴天/晴天等 |
| 天气(weather) | 晴天/雨天/雪天/雾天等 |
| 质量(quality) | 模糊/过曝/噪点/分辨率评估 |
| 自定义(custom) | 业务特定标签 |

### 6.3 分析输出结构

```json
{
  "image_id": "img_001",
  "vlm_analysis": {
    "scene": ["室内", "办公室"],
    "lighting": ["自然光", "均匀"],
    "weather": null,
    "quality": {
      "score": 85,
      "issues": ["轻微模糊"]
    },
    "custom": {
      "object_count": 3,
      "has_person": true,
      "business_tag": "会议场景"
    }
  },
  "analyzed_at": "2026-03-09T10:00:00Z",
  "model_used": "qwen_vl_local"
}
```

---

## 七、Web界面结构

### 7.1 页面清单

| 页面 | 功能 |
|------|------|
| 仪表盘 | 数据概览、任务统计、最近操作 |
| 项目管理 | 创建/编辑/删除项目、成员管理 |
| 数据资产 | 上传/浏览/检索/下载、批量操作 |
| 资产详情 | 预览、元数据编辑、VLM分析、历史版本 |
| VLM分析 | 模型配置、手动触发、结果查看 |
| Pipeline | 模板管理、任务执行、结果导出 |
| 标签管理 | 标签库配置、标签映射 |
| 用户管理 | 用户CRUD、角色权限 |
| 系统设置 | 存储配置、日志审计 |

### 7.2 布局

```
┌─────────────────────────────────────────────────────────────────┐
│  Logo   数据治理平台          用户头像 ▼                        │
├────────┬────────────────────────────────────────────────────────┤
│        │                                                        │
│ 项目   │  ┌─────────────────────────────────────────────────┐  │
│ 列表   │  │  面包屑: 项目A > 数据资产                         │  │
│        │  ├─────────────────────────────────────────────────┤  │
│ + 新建 │  │  操作栏: [上传] [批量分析] [导出] [筛选] [搜索]   │  │
│        │  ├─────────────────────────────────────────────────┤  │
│ ────── │  │         数据资产列表 (网格/列表视图)              │  │
│ 项目A  │  │  ┌────┐ ┌────┐ ┌────┐ ┌────┐ ┌────┐             │  │
│ 项目B  │  │  │    │ │    │ │    │ │    │ │    │             │  │
│ 项目C  │  │  │图1 │ │图2 │ │图3 │ │图4 │ │图5 │             │  │
│        │  │  │    │ │    │ │    │ │    │ │    │             │  │
│ ────── │  │  └────┘ └────┘ └────┘ └────┘ └────┘             │  │
│ 标签   │  │  场景:室内  场景:室内  场景:室外  ...              │  │
│ 管理   │  │                                                 │  │
│        │  └─────────────────────────────────────────────────┘  │
│ VLM    │                                                        │
│ 模型   │  ┌─────────────────────────────────────────────────┐  │
│        │  │  分页: < 1 2 3 ... 100 >  每页: [50 ▼]           │  │
│ 任务   │  └─────────────────────────────────────────────────┘  │
│ 中心   │                                                        │
└────────┴────────────────────────────────────────────────────────┘
```

---

## 八、CLI命令设计

```bash
# 安装
pip install cv-data-cli

# 登录
cv auth login --server http://localhost:8000 --username admin

# 项目操作
cv project list                           # 列出项目
cv project create --name "项目A" --path /data/project_a  # 创建项目

# 资产操作
cv asset upload /path/to/images/         # 上传目录
cv asset list --project 项目A            # 列出资产
cv asset search --tag scene=室内         # 标签搜索
cv asset download img_001 --output ./    # 下载资产

# VLM分析
cv vlm models                            # 列出可用模型
cv vlm analyze img_001                   # 分析单图
cv vlm analyze --batch ./images/         # 批量分析

# Pipeline
cv pipeline list                         # 列出可用模板
cv pipeline run export --project 项目A   # 执行导出
cv pipeline run preprocess --project 项目A --template resize  # 预处理

# 元数据
cv meta get img_001                       # 获取元数据
cv meta set img_001 scene=室内 lighting=自然光  # 设置元数据
```

---

## 九、下一步

进入实现规划阶段，创建详细的实现计划。
