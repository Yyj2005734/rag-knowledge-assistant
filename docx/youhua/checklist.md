# 对话→知识沉淀功能 Checklist

> 每一项通过运行代码或观察行为来验证，聚焦系统行为。

## 实现完整性

- [ ] **SharedContext 已实现**
  - 验证：`python -c "from src.context import SharedContext; ctx = SharedContext(); print(ctx.last_question, ctx.last_answer)"` 输出空字符串

- [ ] **MarkdownParser 已实现**
  - 验证：`python -c "from src.parsers.md import MarkdownParser; print('OK')"` 输出 OK

- [ ] **MarkdownParser 已注册**
  - 验证：`python -c "from src.parsers import ParserFactory; p = ParserFactory.get_parser('.md'); print(type(p).__name__)"` 输出 MarkdownParser

- [ ] **KnowledgeSaveTool 新增 mode 参数**
  - 验证：`python -c "from src.tools.knowledge_save import KnowledgeSaveTool; print(KnowledgeSaveTool.__init__.__code__.co_varnames)"` 包含 shared_context

- [ ] **REPL._last_qa 缓存已实现**
  - 验证：提问后检查 `repl._last_qa` 不为 None

- [ ] **REPL 与工具共享 SharedContext**
  - 验证：`python -c "from src.cli import REPL; import inspect; print('shared_context' in inspect.signature(REPL.__init__).parameters)"` 输出 True

- [ ] **/save 命令已实现**
  - 验证：执行 `/save`，命令被识别（不提示"未知命令"）

- [ ] **_save_last_qa() 方法已实现**
  - 验证：问答后执行 `/save`，在 `saved_qa/` 目录生成 `.md` 文件

- [ ] **/help 显示 /save 说明**
  - 验证：执行 `/help`，输出包含 `/save`

- [ ] **system prompt 补充保存意图识别**
  - 验证：检查 SYSTEM_PROMPT 包含"记住这个"相关规则

## 集成

- [ ] **/save 保存的文件自动入库**
  - 验证：问答后执行 `/save`，检查输出显示"已入库"或类似成功信息

- [ ] **知识库保存的文件自动入库**
  - 验证：LLM 调用 `knowledge_save(mode="last_qa")`，检查返回成功

- [ ] **入库后可检索**
  - 验证：保存问答后，提问相关问题，检索结果包含保存的内容

- [ ] **批量入库支持 .md**
  - 验证：`python -c "from src.manager.store_manager import StoreManager; import inspect; sig = inspect.signature(StoreManager.ingest_directory); print('*.md' in str(sig))"` 输出 True

## 编译与测试

- [ ] **所有模块可导入**
  - 验证：`python -c "from src.context import SharedContext; from src.parsers.md import MarkdownParser; from src.cli import REPL; from src.tools.knowledge_save import KnowledgeSaveTool; print('OK')"`

- [ ] **无语法错误**
  - 验证：`python -m py_compile src/context.py src/parsers/md.py src/cli.py src/tools/knowledge_save.py src/prompt/builder.py src/manager/store_manager.py src/tools/knowledge_ingest.py`

## 端到端场景

- [ ] **场景 1：/save 命令保存问答到知识库**
  1. 启动 REPL
  2. 提问："什么是机器学习？"
  3. 等待回答完成
  4. 执行 `/save`
  5. **预期结果：**
     - 显示保存成功信息（文件名、分块数、耗时）
     - `saved_qa/` 目录下生成 `qa_*.md` 文件
     - 文件内容包含完整的问答对
     - 文件自动入库，可通过检索找到

- [ ] **场景 2：自然语言触发保存问答**
  1. 启动 REPL
  2. 提问："什么是深度学习？"
  3. 等待回答完成
  4. 输入："记住这个"
  5. **预期结果：**
     - LLM 识别意图，调用 `knowledge_save` 工具（mode="last_qa"）
     - 工具从 SharedContext 获取问答并保存
     - 返回保存成功信息

- [ ] **场景 3：无保存内容时执行 /save**
  1. 启动 REPL
  2. 不提问，直接执行 `/save`
  3. **预期结果：** 显示"没有可保存的对话"提示

- [ ] **场景 4：解析 .md 文件**
  1. 创建测试文件 `test.md`，内容为"测试内容"
  2. 调用 `ParserFactory.get_parser(".md").parse(Path("test.md"))`
  3. **预期结果：** 返回包含"测试内容"的 ParseResult

- [ ] **场景 5：连续保存多次**
  1. 提问并回答
  2. 执行 `/save`
  3. 再次提问并回答
  4. 再次执行 `/save`
  5. **预期结果：** `saved_qa/` 目录下生成两个不同的 `.md` 文件（时间戳不同）

- [ ] **场景 6：SharedContext 共享验证**
  1. 提问并回答
  2. 检查 `repl.shared_context.last_question` 和 `repl.shared_context.last_answer`
  3. **预期结果：** SharedContext 中存储了最近一轮的问答内容
