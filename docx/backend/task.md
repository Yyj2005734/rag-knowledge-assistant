# RAG Backend API Tasks

## 文件清单

| 操作 | 文件 | 职责 |
|------|------|------|
| 新建 | `src/api/__init__.py` | 模块初始化 |
| 新建 | `src/api/__main__.py` | 启动入口 |
| 新建 | `src/api/app.py` | FastAPI 应用、CORS、路由注册 |
| 新建 | `src/api/config.py` | APIConfig 数据类 |
| 新建 | `src/api/models.py` | Pydantic 请求/响应模型 |
| 新建 | `src/api/engine_adapter.py` | ReAct 引擎适配器 |
| 新建 | `src/api/routes/__init__.py` | 路由聚合导出 |
| 新建 | `src/api/routes/chat.py` | Chat SSE 端点 |
| 新建 | `src/api/routes/ingest.py` | 入库 SSE 端点 |
| 新建 | `src/api/routes/metadata.py` | 元数据接口 |
| 新建 | `src/api/routes/status.py` | 状态查询接口 |
| 修改 | `config/default.yaml` | 新增 api 配置段 |
| 修改 | `src/config/loader.py` | 新增 APIConfig 和 get_api_config() |
| 新建 | `tests/test_api.py` | API 单元测试 |

## T1: API 配置模块

**文件：** `src/api/config.py`, `config/default.yaml`, `src/config/loader.py`
**依赖：** 无
**步骤：**
1. 在 `config/default.yaml` 末尾新增 api 配置段：
   ```yaml
   api:
     host: "0.0.0.0"
     port: 8000
     cors_origins:
       - "http://localhost:*"
   ```
2. 在 `src/config/loader.py` 中新增 `APIConfig` dataclass：
   ```python
   @dataclass
   class APIConfig:
       host: str = "0.0.0.0"
       port: int = 8000
       cors_origins: list[str] = field(default_factory=lambda: ["http://localhost:*"])
   ```
3. 在 `ConfigLoader` 类中新增 `get_api_config()` 方法
4. 创建 `src/api/__init__.py`（空文件）

**验证：** `python -c "from src.config.loader import ConfigLoader; print(ConfigLoader().get_api_config())"`

## T2: Pydantic 数据模型

**文件：** `src/api/models.py`
**依赖：** T1
**步骤：**
1. 创建 `src/api/models.py`
2. 定义 `ChatRequest` 模型（question, history, show_thought）
3. 定义 `IngestRequest` 模型（dirpath, file_content, filename, pattern）
4. 定义 `CommandInfo`、`ParamInfo` 模型
5. 定义 `ShortcutInfo` 模型
6. 定义 `ActionInfo` 模型
7. 定义 `StatsResponse` 模型
8. 定义 `FileItem` 模型
9. 定义 `ErrorResponse` 模型
10. 定义 `SSEEvent` dataclass

**验证：** `python -c "from src.api.models import ChatRequest, SSEEvent; print('OK')"`

## T3: EngineAdapter 适配器

**文件：** `src/api/engine_adapter.py`
**依赖：** T2
**步骤：**
1. 创建 `src/api/engine_adapter.py`
2. 定义 `EngineAdapter` 类，接收 `ReActEngine` 实例
3. 实现 `run_stream()` 方法，调用 `engine.run()` 并解析 chunk
4. 实现 chunk 解析逻辑：
   - 匹配 `⚙ tool_name(params)` → tool_call 事件
   - 匹配 `✓ tool_name Xs` / `✗ tool_name Xs error` → tool_result 事件
   - 匹配 `\n` 开头的空行 → 分隔符，跳过
   - 其他文本 → 根据 show_thought 参数决定是 thought 还是 answer
5. 实现异常处理，捕获异常生成 error 事件
6. 实现结束标记，生成 done 事件

**验证：** `python -c "from src.api.engine_adapter import EngineAdapter; print('OK')"`

## T4: FastAPI 应用入口

**文件：** `src/api/app.py`, `src/api/__main__.py`
**依赖：** T1
**步骤：**
1. 创建 `src/api/app.py`
2. 初始化 FastAPI 应用实例
3. 配置 CORS 中间件（从 APIConfig 读取 origins）
4. 创建 `src/api/__main__.py`
5. 实现 uvicorn 启动逻辑（从 ConfigLoader 读取 host/port）

**验证：** `python -c "from src.api.app import app; print(app.title)"`

## T5: Chat 路由

**文件：** `src/api/routes/__init__.py`, `src/api/routes/chat.py`
**依赖：** T2, T3, T4
**步骤：**
1. 创建 `src/api/routes/__init__.py`（空文件）
2. 创建 `src/api/routes/chat.py`
3. 实现 `POST /api/v1/chat` 端点
4. 使用 `EventSourceResponse` 包装 SSE 流
5. 在 `app.py` 中注册路由

**验证：** `python -c "from src.api.routes.chat import router; print(router.prefix)"`

## T6: Metadata 路由

**文件：** `src/api/routes/metadata.py`
**依赖：** T4
**步骤：**
1. 创建 `src/api/routes/metadata.py`
2. 实现 `GET /api/v1/commands` 端点（返回 REPL 命令列表）
3. 实现 `GET /api/v1/shortcuts` 端点（返回快捷键配置）
4. 实现 `GET /api/v1/actions` 端点（返回动作列表）
5. 在 `app.py` 中注册路由

**验证：** `curl http://localhost:8000/api/v1/commands`

## T7: Status 路由

**文件：** `src/api/routes/status.py`
**依赖：** T4
**步骤：**
1. 创建 `src/api/routes/status.py`
2. 实现 `GET /api/v1/stats` 端点（调用 StoreManager.stats()）
3. 实现 `GET /api/v1/files` 端点（调用 StoreManager.list_files()）
4. 在 `app.py` 中注册路由

**验证：** `curl http://localhost:8000/api/v1/stats`

## T8: Ingest 路由

**文件：** `src/api/routes/ingest.py`
**依赖：** T2, T4
**步骤：**
1. 创建 `src/api/routes/ingest.py`
2. 实现 `POST /api/v1/ingest` 端点
3. 使用 `EventSourceResponse` 包装进度流
4. 实现入库进度事件（parsing/chunking/embedding/storing/done/error）
5. 在 `app.py` 中注册路由

**验证：** `python -c "from src.api.routes.ingest import router; print('OK')"`

## T9: 单元测试

**文件：** `tests/test_api.py`
**依赖：** T1-T8
**步骤：**
1. 创建 `tests/test_api.py`
2. 编写 `test_api_config` 测试配置加载
3. 编写 `test_models` 测试数据模型
4. 编写 `test_engine_adapter` 测试适配器解析
5. 编写 `test_chat_endpoint` 测试 Chat 端点
6. 编写 `test_metadata_endpoints` 测试元数据接口
7. 编写 `test_status_endpoints` 测试状态接口
8. 编写 `test_ingest_endpoint` 测试入库端点

**验证：** `python -m pytest tests/test_api.py -v`

## 执行顺序

```
T1 → T2 → T3
        ↘
T4 → T5 → T6
        ↘
T7 → T8 → T9
```

T1（配置）先行，T2（模型）和 T4（应用）可并行，T3（适配器）依赖 T2，T5-T8（路由）依赖 T4，T9（测试）最后。
