# 第五章 Checklist：CLI 入口与增量入库

> 每一项通过运行代码或观察行为来验证，聚焦系统行为。

## 实现完整性

- [ ] **ManifestManager 可正常读写 manifest.json**
  - 验证：运行 `python -c "from src.manifest import ManifestManager; mm = ManifestManager('.rag/test.json'); print('OK')"`，输出 `OK`

- [ ] **ManifestManager MD5 计算正确**
  - 验证：运行 `python -c "from src.manifest import ManifestManager; mm = ManifestManager(); print(mm.compute_md5('docx/test_redis.docx'))"`，输出 32 位十六进制字符串

- [ ] **StoreManager.ingest_if_changed() 可正常调用**
  - 验证：运行 `python -c "from src.manager.store_manager import StoreManager; from src.manifest import ManifestManager; sm = StoreManager(); mm = ManifestManager(); print(sm.ingest_if_changed('docx/test_redis.docx', mm))"`，输出包含 status 字段

- [ ] **RAGPipeline.run_structured() 返回 RAGResult**
  - 验证：运行 `python -c "from src.pipeline.rag import RAGPipeline, RAGResult; print('RAGResult 定义正确')"`，无报错

- [ ] **CLI 入口可正常启动**
  - 验证：运行 `python -m rag --help`，显示帮助信息

- [ ] **REPL 可正常启动**
  - 验证：运行 `python -m rag`，显示欢迎信息和提示符

## 集成

- [ ] **ingest 命令可批量入库目录**
  - 验证：运行 `python -m rag ingest ./docx/test`，输出成功文件数和块数

- [ ] **ingest 命令支持增量入库**
  - 验证：连续运行两次 `python -m rag ingest ./docx/test`，第二次输出 "跳过 X 个文件"

- [ ] **ask 命令返回回答和来源**
  - 验证：运行 `python -m rag ask "Redis 是什么"`，输出回答和来源引用

- [ ] **list 命令列出已入库文件**
  - 验证：运行 `python -m rag list`，输出文件列表

- [ ] **stats 命令显示统计信息**
  - 验证：运行 `python -m rag stats`，输出块数、文件数等统计

- [ ] **delete 命令删除指定文件**
  - 验证：运行 `python -m rag delete test_redis.docx`，stats 中块数减少

- [ ] **REPL 中 /sources 命令列出文件**
  - 验证：在 REPL 中输入 `/sources`，输出文件列表

- [ ] **REPL 中 /stats 命令显示统计**
  - 验证：在 REPL 中输入 `/stats`，输出统计信息

- [ ] **REPL 中 /clear 命令清空历史**
  - 验证：在 REPL 中输入 `/clear`，下一轮问答不带上历史上下文

- [ ] **REPL 中 /help 命令显示帮助**
  - 验证：在 REPL 中输入 `/help`，输出可用命令列表

- [ ] **REPL 中 /quit 命令退出**
  - 验证：在 REPL 中输入 `/quit`，程序正常退出

## 编译与测试

- [ ] **所有模块导入无报错**
  - 验证：运行 `python -c "from src.manifest import ManifestManager; from src.cli import REPL; from src import __main__"`，无 ImportError

- [ ] **manifest.json 格式正确**
  - 验证：运行 `python -m rag ingest ./docx/test` 后，检查 `.rag/manifest.json` 文件内容为合法 JSON

## 端到端场景

- [ ] **场景 1：首次入库 → 查询 → 删除 → 验证**
  - 操作步骤：
    1. 运行 `python -m rag stats`，记录初始块数
    2. 运行 `python -m rag ingest ./docx/test`，确认成功
    3. 运行 `python -m rag stats`，确认块数增加
    4. 运行 `python -m rag ask "Redis 和 Memcached 有什么区别？"`，确认有回答和来源
    5. 运行 `python -m rag delete test_redis.docx`，确认删除成功
    6. 运行 `python -m rag stats`，确认块数减少
  - 预期：整个流程无报错，数据一致

- [ ] **场景 2：增量入库幂等性**
  - 操作步骤：
    1. 运行 `python -m rag ingest ./docx/test`，记录结果
    2. 再次运行 `python -m rag ingest ./docx/test`
    3. 观察第二次输出是否为 "跳过 X 个文件"
    4. 运行 `python -m rag stats`，确认块数不变
  - 预期：重复入库不产生重复数据

- [ ] **场景 3：交互式 REPL 连续对话**
  - 操作步骤：
    1. 运行 `python -m rag`
    2. 输入第一个问题 "什么是 Docker？"
    3. 观察回答和来源引用
    4. 输入第二个问题 "它和虚拟机有什么区别？"
    5. 观察回答是否带上上下文
    6. 输入 `/quit` 退出
  - 预期：第二轮回答能理解"它"指代 Docker

- [ ] **场景 4：Ctrl+C 优雅退出**
  - 操作步骤：
    1. 运行 `python -m rag`
    2. 在提示符处按 Ctrl+C
    3. 观察退出行为
  - 预期：程序正常退出，无 traceback 报错

- [ ] **场景 5：文件修改后增量更新**
  - 操作步骤：
    1. 运行 `python -m rag ingest ./docx/test`，记录 test_redis.docx 的块数
    2. 手动修改 `docx/test/test_redis.docx` 文件内容（添加一段文字）
    3. 运行 `python -m rag ingest ./docx/test`
    4. 观察 test_redis.docx 是否被重新入库（status: success）
    5. 运行 `python -m rag stats`，确认块数变化
  - 预期：修改的文件重新入库，未修改的文件跳过
