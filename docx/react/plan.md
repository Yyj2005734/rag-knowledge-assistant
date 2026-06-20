# ReAct 推理框架 Plan

## 架构概览

```
用户问题
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│                   ReActEngine                            │
│  1. 快速路径检查（本地检索 score >= 0.7）                   │
│  2. 如果快速路径命中 → 直接走 RAGPipeline                 │
│  3. 否则进入 ReAct 循环                                   │
│     - 构建 messages + tools                              │
│     - 调用 LLM                                           │
│     - 解析 tool_calls → 执行工具 → 喂回 Observation       │
│     - 重复直到 Answer 或达到最大轮数                       │
└─────────────────────────────────────────────────────────┘
           │                    │
           ▼                    ▼
┌─────────────────┐  ┌─────────────────┐
│  RAGPipeline    │  │  ToolRegistry   │
│  （现有流程）     │  │  （工具池）       │
└─────────────────┘  └─────────────────┘
```

## 核心数据结构

### ReactConfig
```python
@dataclass
class ReactConfig:
    """ReAct 配置"""
    max_tool_calls: int = 3          # 最大工具调用轮数
    score_threshold: float = 0.7     # 快速路径置信度阈值
    enable_react: bool = True        # 总开关
```

### ReActStep
```python
@dataclass
class ReActStep:
    """ReAct 推理步骤"""
    thought: str | None = None       # LLM 的思考
    action: str | None = None        # 工具名
    action_input: dict | None = None # 工具参数
    observation: str | None = None   # 工具执行结果
    is_answer: bool = False          # 是否为最终回答
    answer: str | None = None        # 最终回答内容
```

### ReActEngine（类）
```python
class ReActEngine:
    """ReAct 推理引擎"""

    def __init__(
        self,
        pipeline: RAGPipeline,
        tool_registry: ToolRegistry,
        generator: LLMGenerator,
        config: ReactConfig
    ):
        ...

    def run(self, question: str) -> Generator[str, None, None]:
        """执行 ReAct 问答，暴露与 RAGPipeline 相同的接口"""
        ...

    def _check_quick_path(self, question: str) -> tuple[bool, str | None]:
        """快速路径检查：本地检索 score >= 0.7 时直接回答"""
        ...

    def _run_react_loop(self, question: str) -> Generator[str, None, None]:
        """ReAct 推理循环"""
        ...

    def _build_system_prompt(self) -> str:
        """构建 ReAct 专用 System Prompt"""
        ...

    def _parse_llm_response(self, response: str) -> ReActStep:
        """解析 LLM 响应，提取 Thought/Action/Answer"""
        ...

    def _execute_tool(self, action: str, action_input: dict) -> str:
        """执行工具并返回结果"""
        ...
```

## 模块设计

### ReActEngine
**职责：** ReAct 推理引擎，包装 RAGPipeline，提供相同接口
**对外接口：** `run(question) -> Generator[str]`
**依赖：** RAGPipeline、ToolRegistry、LLMGenerator、ReactConfig

### ReactConfig
**职责：** ReAct 配置数据类
**对外接口：** 数据类字段
**依赖：** 无

## 模块交互

```
1. 用户提问 → ReActEngine.run()
2. ReActEngine 调用 pipeline.store_manager.query() 获取本地检索结果
3. 检查 top-1 score >= 0.7？
   - 是 → 走 pipeline.run() 快速路径，返回回答
   - 否 → 进入 ReAct 循环
4. ReAct 循环：
   a. 构建 messages（system + user + history）
   b. 调用 generator.generate(messages, tools=tool_schemas)
   c. 解析 LLM 响应：
      - 如果是 Answer → 输出回答，结束循环
      - 如果是 Action → 执行工具，获取 Observation，继续循环
   d. 检查轮数是否达到 max_tool_calls
      - 是 → 强制 LLM 输出 Answer
      - 否 → 继续循环
5. 流式输出回答
```

## 文件组织

```
src/
├── pipeline/
│   └── react.py          — ReActEngine、ReactConfig、ReActStep
├── prompt/
│   └── react_prompt.py   — ReAct 专用 System Prompt
└── ...
```

## 技术决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| 快速路径判断 | 使用现有 RAGPipeline 的检索结果 | 不重复检索，复用现有流程 |
| function calling | 使用 OpenAI 兼容协议 | DeepSeek 和 mimo 都支持 |
| 推理格式 | Thought/Action/Answer 固定标签 | 约束 LLM 输出，防止跑飞 |
| 接口兼容 | 包装 RAGPipeline，相同 run() 接口 | REPL 无需改动 |
| 错误容错 | 将错误作为 Observation 喂回 LLM | LLM 自主决定下一步 |
| 配置管理 | 新增 ReactConfig 数据类 | 集中管理配置 |
