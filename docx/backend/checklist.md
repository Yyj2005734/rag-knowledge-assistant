# RAG Backend API Checklist

> 每一项通过运行代码或观察行为来验证，聚焦系统行为。

## 实现完整性

- [ ] **API 配置模块** 已实现且可被调用
  验证：`python -c "from src.config.loader import ConfigLoader; c = ConfigLoader().get_api_config(); print(f'host={c.host}, port={c.port}')"` 输出 `host=0.0.0.0, port=8000`

- [ ] **Pydantic 数据模型** 已定义且可导入
  验证：`python -c "from src.api.models import ChatRequest, SSEEvent, StatsResponse; print('OK')"` 输出 `OK`

- [ ] **EngineAdapter** 已实现 chunk 解析逻辑
  验证：`python -c "from src.api.engine_adapter import EngineAdapter; print('OK')"` 输出 `OK`

- [ ] **FastAPI 应用** 已创建且可启动
  验证：`python -c "from src.api.app import app; print(f'Routes: {len(app.routes)}')"` 输出路由数量 > 0

- [ ] **Chat SSE 端点** 已实现且返回 SSE 流
  验证：启动服务后 `curl -N -X POST http://localhost:8000/api/v1/chat -H "Content-Type: application/json" -d '{"question":"你好"}'` 收到 SSE 事件

- [ ] **Metadata 接口** 已实现且返回正确数据
  验证：`curl http://localhost:8000/api/v1/commands` 返回 JSON 数组，包含 `/clear` 命令

- [ ] **Status 接口** 已实现且返回统计信息
  验证：`curl http://localhost:8000/api/v1/stats` 返回 JSON，包含 `total_files` 和 `total_chunks` 字段

- [ ] **Ingest SSE 端点** 已实现且推送进度
  验证：`curl -N -X POST http://localhost:8000/api/v1/ingest -H "Content-Type: application/json" -d '{"dirpath":"docx"}'` 收到进度事件

## 集成

- [ ] **EngineAdapter** 正确调用 **ReActEngine.run()**
  验证：Chat 端点能接收问题并返回回答，SSE 事件中包含 `answer` 类型

- [ ] **Chat 路由** 正确使用 **EngineAdapter**
  验证：SSE 事件格式为 `data: {"type":"...","content":"..."}\n\n`，不是原始文本

- [ ] **Ingest 路由** 正确调用 **StoreManager**
  验证：入库完成后 `GET /api/v1/stats` 的 `total_files` 增加

- [ ] **Status 路由** 正确调用 **StoreManager**
  验证：`GET /api/v1/stats` 返回的 `total_files` 与实际文件数一致

- [ ] **CORS 中间件** 已配置
  验证：`curl -H "Origin: http://localhost:3000" -I http://localhost:8000/api/v1/stats` 响应头包含 `Access-Control-Allow-Origin`

## 编译与测试

- [ ] **项目导入无错误**
  验证：`python -c "from src.api import app; print('OK')"` 输出 `OK`

- [ ] **所有单元测试通过**
  验证：`python -m pytest tests/test_api.py -v` 全部 PASS

- [ ] **现有测试未被破坏**
  验证：`python -m pytest tests/ -v --ignore=tests/test_api.py` 全部 PASS

- [ ] **启动命令可用**
  验证：`python -m src.api` 启动服务，无报错

## 端到端场景

- [ ] **场景 1：完整对话流程**
  步骤：启动服务 → POST /api/v1/chat 发送问题 → 收到 SSE 事件流 → 收到 done 事件
  预期：事件流包含 answer 类型事件，最终收到 `data: [DONE]`

- [ ] **场景 2：工具调用检测**
  步骤：发送需要工具的问题（如"列出已入库文件"）→ 观察 SSE 事件
  预期：收到 tool_call 和 tool_result 类型事件，包含 tool_name 字段

- [ ] **场景 3：Thought 可配置**
  步骤：POST /api/v1/chat 带 `show_thought: false` → 观察事件
  预期：不包含 thought 类型事件
  步骤：POST /api/v1/chat 带 `show_thought: true` → 观察事件
  预期：包含 thought 类型事件

- [ ] **场景 4：元数据查询**
  步骤：GET /api/v1/commands → GET /api/v1/shortcuts → GET /api/v1/actions
  预期：三个接口都返回 JSON 数组，数据结构完整

- [ ] **场景 5：入库进度推送**
  步骤：POST /api/v1/ingest 发送目录路径 → 观察 SSE 事件
  预期：收到 parsing/chunking/embedding/storing/done 等进度事件

- [ ] **场景 6：错误处理**
  步骤：POST /api/v1/chat 发送空 question → 观察响应
  预期：返回 422 状态码和结构化错误 JSON `{"error": "...", "code": "..."}`

## 验收证据记录

| 条目 | 验证命令/操作 | 实际结果 | 通过 |
|------|--------------|---------|------|
| API 配置 | `python -c "..."` | | |
| 数据模型 | `python -c "..."` | | |
| EngineAdapter | `python -c "..."` | | |
| FastAPI 应用 | `python -c "..."` | | |
| Chat SSE | `curl -N -X POST ...` | | |
| Metadata | `curl ...` | | |
| Status | `curl ...` | | |
| Ingest SSE | `curl -N -X POST ...` | | |
| 单元测试 | `pytest tests/test_api.py` | | |
| 现有测试 | `pytest tests/` | | |
| 启动命令 | `python -m src.api` | | |
