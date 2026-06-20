# ReAct 推理框架 Spec

## 背景
当前 RAG 系统只能被动回答知识库中的内容，知识库没有的问题无法回答。需要给系统装上 ReAct 推理引擎，让 LLM 从"被动回答"变成"边想边做"——知识库有的直接答，没有的自己决定调哪个工具去找答案。

## 目标
- 实现 ReAct 推理引擎，支持 Thought → Action → Observation → Answer 循环
- 快速路径：知识库有高置信度结果时直接回答，不进入 ReAct 循环
- LLM 通过 function calling 协议自主决定调用工具
- 工具调用过程在终端实时显示
- 与现有 RAGPipeline 接口兼容，上层 REPL 无需改动

## 功能需求

### F1: ReAct 推理引擎
接收用户问题 + 工具池，驱动 LLM 进行 Thought → Action → Observation 循环，直到 LLM 给出最终 Answer 或达到最大轮数。

### F2: LLM 对接
使用 OpenAI 兼容的 function calling 协议，将 ToolRegistry.to_function_schema() 注入 LLM 请求的 tools 参数，LLM 返回 tool_calls 时引擎解析并执行。

### F3: 推理循环流程
用户提问 → 先走本地知识库检索（快速路径）→ 有高置信度结果直接回答 → 结果不足或无结果时进入 ReAct 循环 → LLM 自主决定调工具 → 执行工具拿到结果 → 喂回 LLM 继续推理 → 直到给出 Answer。

### F4: 快速路径判断
本地检索返回的 top-1 结果 score >= 0.7 时视为"有足够答案"，跳过 ReAct 直接走现有 RAGPipeline 回答，避免简单问题也走工具调用浪费时间。

### F5: 最大轮数限制
config 中 `max_tool_calls` 默认 3，达到上限后强制 LLM 基于已有信息给出回答，不再调工具。

### F6: 工具调用显示
每一步在终端用 dim 样式输出：
- Thought: `  💭 知识库没有相关内容，需要联网搜索`
- Action: `  ⚙ web_search(query="...")`
- Observation 成功: `  ✓ web_search  1.5s`
- Observation 失败: `  ✗ web_search  0.3s  Connection timeout`

### F7: ReAct 专用 System Prompt
约束 LLM 的推理格式，要求 Thought/Action 用固定标签输出，防止推理链跑飞，明确告知可用工具列表和调用规范。

### F8: 错误容错
单个工具调用失败时不终止整个推理链，将错误信息作为 Observation 喂回 LLM，让它决定是重试还是换工具还是直接回答。

### F9: 接口兼容
ReActEngine 包装 RAGPipeline，对外暴露同样的 `run(question) -> Generator[str]` 接口，上层 REPL 代码无需改动，只需把 pipeline 替换成 react_engine。

## 非功能需求

### N1: 兼容性
与现有 RAGPipeline 接口完全兼容，REPL 代码无需修改。

### N2: 性能
快速路径避免简单问题进入 ReAct 循环，减少不必要的工具调用和延迟。

### N3: 可配置性
快速路径阈值、最大轮数、总开关等参数可通过 config.yaml 配置。

### N4: 错误处理
工具调用失败时优雅降级，不中断整个问答流程。

## 不做的事
- 工具调用结果缓存
- 并行工具调用
- 推理链持久化回放
- 工具权限控制
- 回答质量自动评估

## 验收标准

### AC1: ReAct 推理引擎
- LLM 能自主决定调用工具
- 支持多轮工具调用（搜一次不够可以再搜再答）
- 第 3 轮后强制停止推理并基于已有结果回答

### AC2: 快速路径
- 本地检索 score >= 0.7 时直接走 RAGPipeline 回答
- 不触发工具调用，终端无 ⚙ 输出

### AC3: ReAct 触发
- 本地检索 score < 0.7 时进入 ReAct 循环
- 终端依次显示 Thought → ⚙ tool → ✓ tool → Answer

### AC4: 来源标注
- ReAct 路径的回答标注 `[来源: 网络搜索]`
- 快速路径的回答标注 `[来源: filename · 块 N]`

### AC5: 工具失败容错
- web_search 调用失败时显示 `✗ web_search`
- LLM 收到错误信息后回复"无法获取外部信息"而非崩溃

### AC6: 最大轮数
- 第 3 轮工具调用后强制输出 Answer，不再继续调用

### AC7: 接口兼容
- REPL 中将 RAGPipeline 替换为 ReActEngine，现有 ask 流程正常工作
- 无需改 REPL 代码
