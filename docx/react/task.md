# ReAct 推理框架 Tasks

## 文件清单

| 操作 | 文件 | 职责 |
|------|------|------|
| 新建 | `src/pipeline/react.py` | ReActEngine、ReactConfig、ReActStep |
| 新建 | `src/prompt/react_prompt.py` | ReAct 专用 System Prompt |
| 修改 | `src/config/loader.py` | 新增 ReactConfig 数据类 |
| 修改 | `config/default.yaml` | 新增 react 配置段 |
| 修改 | `src/cli.py` | 接入 ReActEngine |

## T1: 配置扩展

**文件：** `src/config/loader.py`、`config/default.yaml`
**依赖：** 无
**步骤：**
1. 在 loader.py 新增 ReactConfig 数据类（max_tool_calls、score_threshold、enable_react）
2. 在 ConfigLoader 新增 get_react_config() 方法
3. 在 default.yaml 新增 react 段（max_tool_calls: 3、score_threshold: 0.7、enable_react: true）

**验证：** `python -m py_compile src/config/loader.py` 编译通过

## T2: ReAct 专用 System Prompt

**文件：** `src/prompt/react_prompt.py`
**依赖：** 无
**步骤：**
1. 定义 REACT_SYSTEM_PROMPT 常量
2. 定义 build_react_system_prompt(tool_names: list[str]) 函数
3. Prompt 内容包含：
   - 角色定义（ReAct 推理助手）
   - 推理格式约束（Thought/Action/Answer）
   - 工具调用规范
   - 错误处理指导

**验证：** `python -m py_compile src/prompt/react_prompt.py` 编译通过

## T3: ReAct 数据结构

**文件：** `src/pipeline/react.py`
**依赖：** 无
**步骤：**
1. 定义 ReactConfig 数据类
2. 定义 ReActStep 数据类（thought、action、action_input、observation、is_answer、answer）

**验证：** `python -m py_compile src/pipeline/react.py` 编译通过

## T4: ReActEngine 核心框架

**文件：** `src/pipeline/react.py`
**依赖：** T3
**步骤：**
1. 定义 ReActEngine 类
2. 实现 __init__() 方法：接收 pipeline、tool_registry、generator、config
3. 实现 run() 方法：对外接口，与 RAGPipeline 兼容
4. 实现 _check_quick_path() 方法：检查本地检索 score

**验证：** `python -m py_compile src/pipeline/react.py` 编译通过

## T5: ReAct 推理循环

**文件：** `src/pipeline/react.py`
**依赖：** T4
**步骤：**
1. 实现 _run_react_loop() 方法：Thought → Action → Observation 循环
2. 实现 _build_system_prompt() 方法：构建 ReAct 专用 Prompt
3. 实现 _parse_llm_response() 方法：解析 LLM 响应
4. 实现 _execute_tool() 方法：执行工具并返回结果

**验证：** `python -m py_compile src/pipeline/react.py` 编译通过

## T6: CLI 接入

**文件：** `src/cli.py`
**依赖：** T4、T5
**步骤：**
1. 在 REPL 初始化时创建 ToolRegistry 并注册工具
2. 创建 ReActEngine 实例
3. 替换 pipeline.run_structured() 为 react_engine.run()

**验证：** `python -m py_compile src/cli.py` 编译通过

## T7: 完整流程测试

**文件：** 无（运行验证）
**依赖：** T6
**步骤：**
1. 运行 REPL，提问知识库内的问题（快速路径）
2. 运行 REPL，提问知识库外的问题（ReAct 循环）
3. 观察终端输出是否符合预期

**验证：** 运行 `python -m rag`，提问两个问题，观察输出

## 执行顺序

```
T1 ─┬─→ T4 ─┬─→ T5 ─┬─→ T6 ─┬─→ T7
    │        │        │        │
T2 ─┘        │        │        │
    │        │        │        │
T3 ──────────┘        │        │
                      │        │
                      └────────┘
```
