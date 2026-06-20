# 工具模块（Tools）Tasks

## 文件清单

| 操作 | 文件 | 职责 |
|------|------|------|
| 新建 | `src/tools/__init__.py` | 导出所有工具类 |
| 新建 | `src/tools/base.py` | BaseTool 抽象基类 + ToolResult 数据结构 |
| 新建 | `src/tools/registry.py` | ToolRegistry 工具注册中心 |
| 新建 | `src/tools/knowledge_query.py` | KnowledgeQueryTool |
| 新建 | `src/tools/knowledge_save.py` | KnowledgeSaveTool |
| 新建 | `src/tools/web_search.py` | WebSearchTool |
| 修改 | `src/manager/store_manager.py` | 新增 ingest_text() 方法 |
| 修改 | `src/config/loader.py` | 新增 TavilyConfig、ToolsConfig |
| 修改 | `config/default.yaml` | 新增 tavily、tools 配置段 |

## T1: 基础数据结构

**文件：** `src/tools/base.py`
**依赖：** 无
**步骤：**
1. 定义 ToolResult 数据类，包含 success、output、error、metadata、elapsed 字段
2. 定义 BaseTool 抽象基类，包含 name、description、parameters 抽象属性
3. 定义 execute() 抽象方法
4. 实现 run() 包装方法：自动计时、调用 _print_calling/_print_success/_print_error
5. 实现 _print_calling()：打印 `  ⚙ tool_name(args...)`
6. 实现 _print_success()：打印 `  ✓ tool_name  X.Xs`
7. 实现 _print_error()：打印 `  ✗ tool_name  X.Xs  error_msg`

**验证：** `python -m py_compile src/tools/base.py` 编译通过

## T2: 工具注册中心

**文件：** `src/tools/registry.py`
**依赖：** T1
**步骤：**
1. 定义 ToolRegistry 类，初始化 _tools 字典
2. 实现 register(tool)：注册工具到 _tools
3. 实现 get(name)：按名获取工具
4. 实现 list_tools()：返回所有工具列表
5. 实现 to_function_schema()：将工具列表转换为 OpenAI tools 格式

**验证：** `python -m py_compile src/tools/registry.py` 编译通过

## T3: 配置扩展

**文件：** `src/config/loader.py`、`config/default.yaml`
**依赖：** 无
**步骤：**
1. 在 loader.py 新增 TavilyConfig 数据类（api_key、max_results、search_depth）
2. 在 loader.py 新增 ToolsConfig 数据类（rerank_threshold、enable_web_search）
3. 在 ConfigLoader 新增 get_tavily_config() 方法
4. 在 ConfigLoader 新增 get_tools_config() 方法
5. 在 default.yaml 新增 tavily 段（api_key: ""、max_results: 10、search_depth: "basic"）
6. 在 default.yaml 新增 tools 段（rerank_threshold: 0.3、enable_web_search: true）

**验证：** `python -m py_compile src/config/loader.py` 编译通过

## T4: StoreManager 新增 ingest_text()

**文件：** `src/manager/store_manager.py`
**依赖：** 无
**步骤：**
1. 新增 ingest_text(content, filename, source) 方法
2. 创建 DocumentMeta，filepath 设为 `__auto_saved__/{filename}`
3. 调用 _chunker.chunk() 分块
4. 调用 _embedding.embed_batch() 向量化
5. 调用 _hybrid_retriever.add() 写入双索引
6. 返回入库结果统计

**验证：** `python -m py_compile src/manager/store_manager.py` 编译通过

## T5: KnowledgeQueryTool

**文件：** `src/tools/knowledge_query.py`
**依赖：** T1、T4
**步骤：**
1. 定义 KnowledgeQueryTool 类，继承 BaseTool
2. 实现 name = "knowledge_query"
3. 实现 description 和 parameters 属性
4. 实现 execute(question, top_k=5) 方法：
   - 调用 StoreManager.query()
   - 拼接参考资料文本 + 来源列表
   - 返回 ToolResult

**验证：** `python -m py_compile src/tools/knowledge_query.py` 编译通过

## T6: KnowledgeSaveTool

**文件：** `src/tools/knowledge_save.py`
**依赖：** T1、T4
**步骤：**
1. 定义 KnowledgeSaveTool 类，继承 BaseTool
2. 实现 name = "knowledge_save"
3. 实现 description 和 parameters 属性
4. 实现 execute(content, filename, source="manual") 方法：
   - 调用 StoreManager.ingest_text()
   - 返回 ToolResult

**验证：** `python -m py_compile src/tools/knowledge_save.py` 编译通过

## T7: WebSearchTool

**文件：** `src/tools/web_search.py`
**依赖：** T1、T3
**步骤：**
1. 定义 WebSearchTool 类，继承 BaseTool
2. 实现 name = "web_search"
3. 实现 description 和 parameters 属性
4. 实现 execute(query, max_results=5) 方法：
   - 检查 API key 是否配置
   - 调用 Tavily Search API（HTTP POST）
   - 可选：Reranker 过滤低分结果
   - 拼接 title + url + snippet 返回
   - 返回 ToolResult

**验证：** `python -m py_compile src/tools/web_search.py` 编译通过

## T8: 工具模块导出

**文件：** `src/tools/__init__.py`
**依赖：** T1-T7
**步骤：**
1. 导出 BaseTool、ToolResult
2. 导出 ToolRegistry
3. 导出 KnowledgeQueryTool、KnowledgeSaveTool、WebSearchTool

**验证：** `python -c "from src.tools import ToolRegistry, KnowledgeQueryTool"` 导入成功

## 执行顺序

```
T1 ─┬─→ T5
    ├─→ T6
T2 ─┘
T3 ────→ T7
T4 ────→ T5、T6
T8（最后）
```
