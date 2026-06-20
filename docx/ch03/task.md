# RAG 问答系统 Tasks

## 文件清单

| 操作 | 文件 | 职责 |
|------|------|------|
| 新建 | `src/generator/__init__.py` | 模块初始化 |
| 新建 | `src/generator/llm.py` | LLMGenerator、LLMConfig |
| 新建 | `src/pipeline/__init__.py` | 模块初始化 |
| 新建 | `src/pipeline/rag.py` | RAGPipeline |
| 新建 | `src/prompt/__init__.py` | 模块初始化 |
| 新建 | `src/prompt/builder.py` | PromptBuilder |
| 修改 | `src/config/loader.py` | 新增 get_llm_config() |
| 修改 | `config/default.yaml` | 新增 llm 配置段 |
| 修改 | `scripts/verify.py` | 新增 ask 命令 |

## T1: LLM 配置支持

**文件：** `src/config/loader.py`、`config/default.yaml`
**依赖：** 无
**步骤：**
1. 在 `config/default.yaml` 新增 `llm` 配置段：
   ```yaml
   llm:
     base_url: "https://api.deepseek.com"
     model: "deepseek-chat"
     api_key: ""
     max_tokens: 2048
   ```
2. 在 `src/config/loader.py` 新增 `LLMConfig` 数据类
3. 在 `ConfigLoader` 新增 `get_llm_config()` 方法，支持环境变量 `LLM_API_KEY` 覆盖

**验证：** 在 Python 中调用 `ConfigLoader().get_llm_config()`，能正确读取配置

## T2: LLM 生成器模块

**文件：** `src/generator/__init__.py`、`src/generator/llm.py`
**依赖：** T1
**步骤：**
1. 创建 `src/generator/__init__.py`
2. 在 `src/generator/llm.py` 实现 `LLMGenerator` 类：
   - `__init__` 接收 `LLMConfig`，初始化 openai Client
   - `generate()` 方法接收 messages，返回流式响应的 Generator
3. 处理 API 错误，给出清晰提示

**验证：** 编写简单测试脚本，调用 `LLMGenerator` 生成回答

## T3: Prompt 构建模块

**文件：** `src/prompt/__init__.py`、`src/prompt/builder.py`
**依赖：** 无
**步骤：**
1. 创建 `src/prompt/__init__.py`
2. 在 `src/prompt/builder.py` 实现 `PromptBuilder` 类：
   - `build()` 静态方法接收 question 和 contexts
   - 返回 `list[ChatMessage]`，包含 system 角色和用户问题

**验证：** 编写简单测试，传入问题和上下文，验证生成的 messages 结构

## T4: RAGPipeline 编排模块

**文件：** `src/pipeline/__init__.py`、`src/pipeline/rag.py`
**依赖：** T1、T2、T3
**步骤：**
1. 创建 `src/pipeline/__init__.py`
2. 在 `src/pipeline/rag.py` 实现 `RAGPipeline` 类：
   - `__init__` 接收 `StoreManager` 和 `LLMGenerator`
   - `run()` 方法：检索 → 构建 Prompt → 流式生成
   - 返回 Generator，逐 token yield

**验证：** 编写简单测试，传入问题，验证能返回生成结果

## T5: CLI ask 命令

**文件：** `scripts/verify.py`
**依赖：** T1、T4
**步骤：**
1. 在 `verify.py` 新增 `cmd_ask()` 函数
2. 解析参数：问题文本（必需）、top_k（可选，默认 5）
3. 初始化 StoreManager、LLMGenerator、RAGPipeline
4. 调用 `pipeline.run()`，流式打印回答
5. 将 `ask` 添加到 COMMANDS 字典

**验证：** 运行 `python scripts/verify.py ask "测试问题"`，能输出回答

## 执行顺序

```
T1 → T2
     ↓
T3 ──→ T4 → T5
```
