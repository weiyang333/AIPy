# ALSys 使用说明（Python 版）

> 本文档面向开发/测试同学，覆盖 `环境部署`、`模块说明`、`使用示例`。说明以后端为主，同时提供必要的前端启动与联调信息。

---

## 1. 项目简介

ALSys 是一套测试用例管理系统，主要能力包括：

- 项目管理（创建、修改、删除、详情）
- 用例管理（新建、编辑、删除、目录组织）
- 用例上传（XMind 上传解析并落库）
- AI 生成用例（工作流生成 + Agent 修订）
- 系统日志（记录关键接口操作审计信息）

---

## 2. 技术栈与目录结构

### 2.1 技术栈

- 后端：Django 5.x、Django REST Framework、PyMySQL、JWT、AOP 风格审计装饰器
- 前端：Vue 3、Vite、TypeScript、Element Plus、Pinia、Axios
- 三方服务：阿里云 OSS、Coze（AI 能力）

### 2.2 目录结构

```text
CaseCreate/
├─ backPy/                  # Django 后端
│  ├─ apps/                 # 业务模块（views/common/models）
│  ├─ casemanager_py/       # Django 主配置（settings/urls/wsgi）
│  ├─ requirements.txt      # Python 依赖
│  └─ manage.py
├─ frontend/                # Vue3 前端
│  ├─ src/views/            # 页面
│  ├─ src/api/              # 接口请求封装
│  └─ src/router/           # 路由
└─ Readme.md
```

---

## 3. 环境部署

### 3.1 运行环境要求

- Python 3.10+（建议 3.10/3.11）
- pip 23+
- Node.js 18+（建议 18/20）
- MySQL 8.x

### 3.2 数据库准备

1. 新建数据库（示例）：

```sql
CREATE DATABASE case_manager DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

2. 使用初始化脚本建表（示例）：

```bash
mysql -u root -p case_manager < db/init.sql
```

初始化脚本会创建核心表：`ai_chat_session`、`sys_operation_log`、`sys_user`、`test_case`、`test_folder`、`test_project`、`test_project_user`。

### 3.3 后端配置

配置文件：`backPy/casemanager_py/settings.py`

重点配置项：

- 数据库连接：`DATABASES`
- JWT：`JWT_SECRET`（或对应配置变量）
- Coze：`COZE_API_KEY`、工作流/Agent 地址与 ID
- OSS：`ALIYUN_OSS_*`

建议使用环境变量注入敏感信息，例如：

```bash
JWT_SECRET=your_jwt_secret
COZI_API_KEY=your_ai_api_key
ALIYUN_ACCESSKEY_ID=xxx
ALIYUN_ACCESSKEY_SECRET=xxx
ALIYUN_OSS_ENDPOINT=xxx
ALIYUN_OSS_BUCKET_NAME=xxx
DATABASE_PASSWORD=xxx
```

### 3.4 启动后端

在 `backPy/` 目录执行：

```bash
pip install -r requirements.txt
python manage.py runserver 0.0.0.0:8000
```

默认端口：`8000`

### 3.5 启动前端

在 `frontend/` 目录执行：

```bash
npm install
npm run dev
```

默认访问：`http://localhost:5173`

前端开发环境接口基地址在：`frontend/.env.development`

---

## 4. 模块说明（后端重点）

### 4.1 鉴权控制

项目采用 JWT 进行权限校验，接口通过中间件/装饰器完成用户身份解析。

核心代码：

- `backPy/apps/common/jwt_auth.py`
- `backPy/apps/common/authz.py`
- `backPy/apps/views/auth_views.py`

### 4.2 项目管理模块

核心接口（示例）：

- `POST /api/project/create`：创建项目
- `PUT /api/project/update`：修改项目
- `DELETE /api/project/delete/{projectId}`：删除项目
- `GET /api/project/list`：分页查询

设计目标是根据不同项目提供独立工作空间，并通过项目-用户关系控制操作权限（是否为项目成员/负责人）。

核心代码：`backPy/apps/views/project_views.py`

### 4.3 用例管理/上传模块

- 用例编辑：`PUT /api/case/update`
- XMind 上传：`POST /api/case/upload/xmind`
  - 上传后解析内容、写入 OSS、落库 `test_case`

用例文件选择脑图格式（XMind）而非传统表格，主要是为了提升结构化表达与维护效率，更适配敏捷迭代场景。

核心代码：

- `backPy/apps/views/case_views.py`
- `backPy/apps/common/xmind_utils.py`
- `backPy/apps/views/oss_views.py`

### 4.4 AI 生成模块

该模块使用 Coze 提供 AI 能力，拆分为“生成”和“修订”两个链路：

- `POST /api/case/ai/chat`：工作流模式生成
- `POST /api/case/ai/chat/stream`：Agent 流式修订（SSE）

设计目的：

- 生成链路强调结构完整性
- 修订链路强调交互效率与可追溯会话
- 通过会话上下文降低重复输入成本，并支持“采用”结果落库

核心代码：

- `backPy/apps/views/ai_views.py`
- `backPy/apps/common/coze_utils.py`

### 4.5 系统日志模块（审计）

关键能力：

- 记录“谁在什么时间调用了哪个接口，以及接口用途”
- 记录成功/失败状态与错误信息
- 审计日志落库：`sys_operation_log`
- 查询接口：`GET /api/system/log/list`
- 前端页面：左侧菜单 `系统日志`

记录范围包括：

1. 项目修改相关（新增/修改/删除，含项目 ID）
2. 编辑项目文件内容（`/api/case/update`，含文件名）
3. 用例上传（含用例名、上传路径、项目 ID）
4. AI 生成用例（工作流与 Agent 两种接口）

核心代码：

- `backPy/apps/common/audit_log.py`
- `backPy/apps/views/log_views.py`

---

## 5. 常见问题

### 5.1 后端启动报错 `No schema scripts found`

这是 Java 版配置中的初始化脚本路径问题（`classpath:db/init.sql`）常见错误，Python 版通常通过手动执行 `db/init.sql` 或 Django 迁移来初始化数据库。

### 5.2 AI 接口调用失败

重点检查：

- `COZI_API_KEY` 是否配置
- Coze 工作流 ID / Bot ID 是否正确
- 服务端是否可访问外网 API

### 5.3 OSS 上传失败

重点检查：

- `ALIYUN_OSS_ENDPOINT`、`ALIYUN_ACCESSKEY_ID`、`ALIYUN_ACCESSKEY_SECRET`
- Bucket 权限与对象前缀配置

---

## 6. Todo

- 完善日志管理模块（检索、筛选、导出）
- 完善用例优先级与状态流转
- 拓展 RAG 检索能力
