# 工具模块（Tools）Checklist

> 每一项通过运行代码或观察行为来验证，聚焦系统行为。

## 实现完整性

- [ ] BaseTool 已实现且可被继承（验证：`python -m py_compile src/tools/base.py`）
- [ ] ToolResult 包含 success、output、error、metadata、elapsed 字段（验证：创建实例检查字段）
- [ ] ToolRegistry 已实现且可注册/获取/列出工具（验证：`python -c "from src.tools.registry import ToolRegistry"`）
- [ ] KnowledgeQueryTool 已实现（验证：`python -m py_compile src/tools/knowledge_query.py`）
- [ ] KnowledgeSaveTool 已实现（验证：`python -m py_compile src/tools/knowledge_save.py`）
- [ ] WebSearchTool 已实现（验证：`python -m py_compile src/tools/web_search.py`）

## 工具注册

- [ ] ToolRegistry.list_tools() 返回 3 个工具（验证：注册后调用 list_tools() 检查长度）
- [ ] to_function_schema() 输出符合 OpenAI tools 格式（验证：检查 JSON 结构包含 type、function、name、description、parameters）

## KnowledgeQueryTool

- [ ] execute(question="Redis 有哪几种数据类型") 返回 success=True（验证：运行脚本检查返回值）
- [ ] 返回结果包含参考资料文本和来源列表（验证：检查 output 包含 `[来源:` 标注）

## KnowledgeSaveTool

- [ ] execute(content="测试内容", filename="test.md") 返回 success=True（验证：运行脚本检查返回值）
- [ ] 入库后可通过 KnowledgeQueryTool 查询到（验证：先 save 再 query，检查返回结果）

## WebSearchTool

- [ ] execute(query="Python 3.13 新特性") 返回搜索结果（验证：运行脚本检查返回值）
- [ ] API key 未配置时返回明确错误信息（验证：清空 api_key 后调用，检查 success=False 和 error 字段）
- [ ] 返回结果包含 title、url、snippet（验证：检查 output 格式）

## Reranker 过滤

- [ ] 搜索结果数量 <= max_results（验证：检查返回列表长度）
- [ ] 每条结果的 score >= 阈值（验证：检查 metadata 中的 score 字段）

## 工具独立性

- [ ] 单独 import src.tools.registry 不触发 ReAct 或 LLM 相关 import（验证：import 前检查 sys.modules 无相关模块）

## 工具调用显示

- [ ] 调用时显示 `  ⚙ tool_name(...)`（验证：运行工具观察终端输出）
- [ ] 成功显示 `  ✓ tool_name  X.Xs`（验证：运行工具观察终端输出）
- [ ] 失败显示 `  ✗ tool_name  X.Xs  error_msg`（验证：构造失败场景观察终端输出）

## 配置

- [ ] config.yaml 新增 tavily 段（验证：加载配置检查字段）
- [ ] config.yaml 新增 tools 段（验证：加载配置检查字段）

## 端到端场景

- [ ] 场景 1：注册工具 → 列出工具 → 导出 schema → 验证格式正确
- [ ] 场景 2：KnowledgeSaveTool 入库 → KnowledgeQueryTool 查询 → 验证能检索到
- [ ] 场景 3：WebSearchTool 搜索 → Reranker 过滤 → 验证结果质量
