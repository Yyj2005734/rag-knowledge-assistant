# ReAct 推理框架 Checklist

> 每一项通过运行代码或观察行为来验证，聚焦系统行为。

## 实现完整性

- [ ] ReActEngine 已实现且可被调用（验证：`python -m py_compile src/pipeline/react.py`）
- [ ] ReactConfig 已实现（验证：检查字段 max_tool_calls、score_threshold、enable_react）
- [ ] ReActStep 已实现（验证：检查字段 thought、action、observation、is_answer、answer）
- [ ] ReAct 专用 System Prompt 已实现（验证：`python -m py_compile src/prompt/react_prompt.py`）

## 快速路径

- [ ] 本地检索 score >= 0.7 时直接走 RAGPipeline（验证：提问知识库内的问题，观察无 ⚙ 输出）
- [ ] 本地检索 score < 0.7 时进入 ReAct 循环（验证：提问知识库外的问题，观察有 Thought/Action 输出）

## ReAct 循环

- [ ] LLM 能自主决定调用工具（验证：提问知识库外的问题，观察 LLM 返回 tool_calls）
- [ ] 工具执行结果能喂回 LLM 继续推理（验证：观察 Observation 输出后 LLM 继续推理）
- [ ] 第 3 轮后强制输出 Answer（验证：构造复杂问题，观察 3 轮后强制停止）

## 工具调用显示

- [ ] Thought 显示为 `  💭 ...`（验证：观察终端输出）
- [ ] Action 显示为 `  ⚙ tool_name(args)`（验证：观察终端输出）
- [ ] Observation 成功显示为 `  ✓ tool_name  X.Xs`（验证：观察终端输出）
- [ ] Observation 失败显示为 `  ✗ tool_name  X.Xs  error`（验证：构造失败场景观察）

## 来源标注

- [ ] ReAct 路径的回答标注 `[来源: 网络搜索]`（验证：提问知识库外的问题，检查回答）
- [ ] 快速路径的回答标注 `[来源: filename · 块 N]`（验证：提问知识库内的问题，检查回答）

## 错误容错

- [ ] 工具调用失败时不终止推理链（验证：断网状态下提问，观察 LLM 继续推理）
- [ ] LLM 收到错误信息后回复"无法获取外部信息"（验证：断网状态下提问，观察回答）

## 配置

- [ ] config.yaml 新增 react 段（验证：加载配置检查字段）
- [ ] ReactConfig 从配置正确加载（验证：检查 max_tool_calls=3、score_threshold=0.7）

## 接口兼容

- [ ] ReActEngine.run() 接口与 RAGPipeline.run() 兼容（验证：REPL 替换后正常工作）
- [ ] REPL 无需修改代码即可使用 ReActEngine（验证：运行 REPL 测试问答）

## 端到端场景

- [ ] 场景 1：提问"Redis 有哪几种数据类型" → 快速路径直接回答，无工具调用
- [ ] 场景 2：提问"Python 3.13 有什么新特性" → ReAct 循环，调用 web_search，返回带来源的回答
- [ ] 场景 3：断网状态下提问知识库外的问题 → web_search 失败，LLM 回复"无法获取外部信息"
- [ ] 场景 4：REPL 替换为 ReActEngine 后，所有功能正常
