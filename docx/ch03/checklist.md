# RAG 问答系统 Checklist

> 每一项通过运行代码或观察行为来验证，聚焦系统行为。

## 实现完整性

- [ ] **LLMConfig 配置** — 能正确读取 config.yaml 的 llm 段（验证：Python 中调用 `ConfigLoader().get_llm_config()` 返回正确值）
- [ ] **环境变量覆盖** — 设置 `LLM_API_KEY` 环境变量后，配置优先使用环境变量（验证：设置环境变量后读取配置，api_key 为环境变量值）
- [ ] **LLMGenerator** — 能调用 LLM API 生成回答（验证：调用 `generate()` 方法，返回流式响应）
- [ ] **PromptBuilder** — 能根据问题和上下文构建 Prompt（验证：传入测试数据，生成的 messages 结构正确）
- [ ] **RAGPipeline** — 能串联检索和生成（验证：调用 `run()` 方法，返回完整回答）
- [ ] **CLI ask 命令** — `python scripts/verify.py ask "问题"` 能输出回答（验证：运行命令，观察输出）

## 集成

- [ ] **RAGPipeline 正确调用 StoreManager** — 检索结果被正确传入 PromptBuilder（验证：运行 ask 命令，回答基于检索内容）
- [ ] **RAGPipeline 正确调用 LLMGenerator** — Prompt 被正确传入 LLM（验证：运行 ask 命令，LLM 返回回答）
- [ ] **现有功能不受影响** — ingest、query、list 等命令正常工作（验证：运行 `python scripts/verify.py stats`，正常输出）

## 编译与测试

- [ ] **模块导入无错误** — 所有新模块能正常导入（验证：`python -c "from src.generator import LLMGenerator"` 等）
- [ ] **现有测试通过** — 不破坏已有功能（验证：运行现有测试，全部通过）

## 端到端场景

- [ ] **场景 1：正常问答** — 运行 `python scripts/verify.py ask "什么是项目流程"` → 输出基于文档的回答，流式打印
- [ ] **场景 2：API 不可用** — 配置错误的 API Key，运行 ask 命令 → 给出清晰错误提示，不崩溃
- [ ] **场景 3：无相关文档** — 询问文档中没有的内容 → LLM 基于上下文回答，说明信息不足
