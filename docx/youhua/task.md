# 对话→知识沉淀功能 Tasks

## 文件清单

| 操作 | 文件 | 职责 |
|------|------|------|
| 新建 | `src/context.py` | SharedContext 数据类 |
| 新建 | `src/parsers/md.py` | MarkdownParser 实现 |
| 修改 | `src/parsers/__init__.py` | 注册 MarkdownParser |
| 修改 | `src/cli.py` | SharedContext 注入、/save 命令、_save_last_qa()、更新 /help |
| 修改 | `src/tools/knowledge_save.py` | 新增 mode 参数、shared_context 依赖注入 |
| 修改 | `src/prompt/builder.py` | SYSTEM_PROMPT 补充保存意图识别 |
| 修改 | `src/manager/store_manager.py` | ingest_directory 默认 pattern 加 *.md |
| 修改 | `src/tools/knowledge_ingest.py` | pattern 默认值描述加 *.md |
| 新建 | `saved_qa/` | 保存问答文件的目录（空目录，含 .gitkeep） |

---

## T1: 新建 SharedContext 数据类

**文件：** `src/context.py`
**依赖：** 无

**步骤：**
1. 创建 `src/context.py` 文件
2. 导入 `dataclass`
3. 定义 `SharedContext` 数据类：
   ```python
   @dataclass
   class SharedContext:
       """REPL 与工具层共享的运行时上下文"""
       last_question: str = ""
       last_answer: str = ""
   ```

**验证：** `python -c "from src.context import SharedContext; print('OK')"` 输出 OK

---

## T2: 新建 MarkdownParser

**文件：** `src/parsers/md.py`
**依赖：** 无

**步骤：**
1. 创建 `src/parsers/md.py` 文件
2. 导入 `BaseParser`、`ParseResult`、`MetadataExtractor`
3. 实现 `MarkdownParser` 类：
   - `supported_suffix()` 返回 `[".md"]`
   - `parse(filepath)` 方法：
     - 使用 `open(filepath, encoding="utf-8")` 读取全文
     - 调用 `MetadataExtractor.extract(filepath)` 提取元数据
     - 返回 `ParseResult(content=全文内容, metadata=元数据)`

**验证：** `python -c "from src.parsers.md import MarkdownParser; print('OK')"` 输出 OK

---

## T3: 注册 MarkdownParser 到 ParserFactory

**文件：** `src/parsers/__init__.py`
**依赖：** T2

**步骤：**
1. 在导入区添加 `from src.parsers.md import MarkdownParser`
2. 在 `_parsers` 字典中添加 `".md": MarkdownParser`

**验证：** `python -c "from src.parsers import ParserFactory; p = ParserFactory.get_parser('.md'); print(type(p).__name__)"` 输出 MarkdownParser

---

## T4: 改造 KnowledgeSaveTool 新增 mode 参数

**文件：** `src/tools/knowledge_save.py`
**依赖：** T1

**步骤：**
1. 导入 `SharedContext`
2. 修改构造函数，新增 `shared_context` 参数：
   ```python
   def __init__(self, store_manager: StoreManager, shared_context: SharedContext = None) -> None:
       super().__init__()
       self._store_manager = store_manager
       self._shared_context = shared_context
   ```
3. 更新 `description` 属性，说明 mode 参数用途
4. 在 `parameters` 中新增 `mode` 参数定义
5. 修改 `execute` 方法，新增 `mode` 参数：
   - `mode == "last_qa"` 且 `_shared_context` 存在且 `last_answer` 非空：
     - 从 `_shared_context` 取 question 和 answer
     - 生成 `f"# {question}\n\n{answer}"` 作为 content
     - filename 自动生成：`qa_{YYYYMMDD_HHMMSS}.md`
     - source 设为 `"qa"`
     - 调用 `ingest_text` 入库
   - `mode == "manual"` 或 fallback：走原有逻辑

**验证：** `python -c "from src.tools.knowledge_save import KnowledgeSaveTool; print('OK')"` 输出 OK

---

## T5: REPL 新增 SharedContext 注入和 _last_qa 缓存

**文件：** `src/cli.py`
**依赖：** T1

**步骤：**
1. 导入 `SharedContext`
2. 修改 `REPL.__init__`，新增 `shared_context` 参数：
   ```python
   def __init__(self, pipeline, store_manager, tool_registry, chat_config=None, shared_context=None):
       ...
       self.shared_context = shared_context or SharedContext()
       self._last_qa: tuple[str, str] | None = None
   ```
3. 在 `_ask` 方法中，`answer = "".join(answer_parts)` 之后添加：
   ```python
   self._last_qa = (question, answer)
   if self.shared_context:
       self.shared_context.last_question = question
       self.shared_context.last_answer = answer
   ```

**验证：** `python -c "from src.cli import REPL; print('OK')"` 输出 OK

---

## T6: 实现 /save 命令和 _save_last_qa() 方法

**文件：** `src/cli.py`
**依赖：** T5

**步骤：**
1. 在 `_handle_command` 中添加 `/save` 命令处理：
   ```python
   elif cmd == "/save":
       self._save_last_qa()
   ```
2. 实现 `_save_last_qa()` 方法：
   - 检查 `self._last_qa` 是否为 None，若为空则提示并返回
   - 取出 question 和 answer
   - 生成 Markdown 内容：`f"# {question}\n\n{answer}"`
   - 确定保存目录：`Path(__file__).parent.parent / "saved_qa"`
   - 确保目录存在：`save_dir.mkdir(exist_ok=True)`
   - 生成文件名：`qa_{datetime.now().strftime("%Y%m%d_%H%M%S")}.md`
   - 写入文件
   - 构建 manifest 并调用 `self.store_manager.ingest_if_changed(filepath, manifest)`
   - 打印保存结果：文件名、分块数、耗时

**验证：** 执行问答后运行 `/save`，在 `saved_qa/` 目录生成文件

---

## T7: 更新 /help 命令

**文件：** `src/cli.py`
**依赖：** 无

**步骤：**
1. 在 `/help` 命令的帮助文本中添加：`  /save   - 保存上一轮问答到知识库`

**验证：** 执行 `/help`，检查输出包含 `/save` 说明

---

## T8: 更新 system prompt 补充保存意图识别

**文件：** `src/prompt/builder.py`
**依赖：** 无

**步骤：**
1. 在 `SYSTEM_PROMPT` 的意图识别规则中新增：
   ```
   - 如果用户说"记住这个"、"保存到知识库"、"把这个存下来"等保存意图，调用 knowledge_save 工具（mode 设为 "last_qa"）
   ```
2. 在 `build_with_tools` 的用户消息注意部分新增：
   ```
   - 如果用户要求保存刚才的问答，调用 knowledge_save 工具（mode="last_qa"）
   ```

**验证：** 检查 SYSTEM_PROMPT 包含保存意图识别规则

---

## T9: 更新批量入库默认 pattern

**文件：** `src/manager/store_manager.py`
**依赖：** 无

**步骤：**
1. 在 `ingest_directory` 方法中，找到默认 pattern 参数
2. 将 `"*.docx|*.pdf"` 改为 `"*.docx|*.pdf|*.md"`

**验证：** 检查 `ingest_directory` 的默认参数包含 `*.md`

---

## T10: 更新 knowledge_ingest 工具描述

**文件：** `src/tools/knowledge_ingest.py`
**依赖：** 无

**步骤：**
1. 在 `parameters` 的 `pattern` 默认值描述中添加 `*.md`

**验证：** 检查工具描述包含 `*.md`

---

## T11: 创建 saved_qa 目录

**文件：** `saved_qa/`
**依赖：** 无

**步骤：**
1. 创建 `saved_qa/` 目录
2. 添加 `.gitkeep` 文件（保持空目录可被 git 追踪）

**验证：** 目录存在且包含 `.gitkeep`

---

## T12: 初始化时注入 SharedContext

**文件：** `src/cli.py` 或主入口文件
**依赖：** T1, T4, T5

**步骤：**
1. 在 REPL 初始化或 `_build_pipeline` 中创建 `SharedContext` 实例
2. 将 `shared_context` 传入 `KnowledgeSaveTool` 和 `REPL`

**验证：** 启动 REPL 后，工具和 REPL 共享同一个 SharedContext 实例

---

## 执行顺序

```
T1 (SharedContext) ──┬──→ T4 (KnowledgeSaveTool)
                     └──→ T5 (REPL 缓存) ──→ T6 (/save) ──→ T7 (/help)

T2 (MarkdownParser) ──→ T3 (注册)

T8 (system prompt) - 独立
T9 (ingest_directory) - 独立
T10 (knowledge_ingest) - 独立
T11 (saved_qa 目录) - 独立
T12 (初始化注入) - 最后执行
```

建议顺序：T1 → T2 → T3 → T4 → T5 → T6 → T7 → T8 → T9 → T10 → T11 → T12
