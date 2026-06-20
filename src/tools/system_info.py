"""系统信息工具"""

from src.tools.base import BaseTool, ToolResult


class SystemInfoTool(BaseTool):
    """查询系统自身能力、可用命令、工具列表"""

    @property
    def name(self) -> str:
        return "system_info"

    @property
    def description(self) -> str:
        return "查询系统自身能力、可用命令、工具列表"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {},
            "required": []
        }

    def execute(self) -> ToolResult:
        """返回系统帮助信息"""
        help_text = """## REPL 命令列表

| 命令 | 说明 |
|------|------|
| /clear | 清空对话历史 |
| /sources | 查看已入库的文件列表 |
| /refs | 查看当前对话的参考来源 |
| /stats | 查看系统统计信息 |
| /help | 显示帮助信息 |
| /quit | 退出系统 |

## 可用工具

| 工具 | 说明 |
|------|------|
| web_search | 联网搜索，获取互联网上的最新信息 |
| knowledge_query | 查询知识库中的相关内容 |
| knowledge_save | 将文本内容保存到知识库 |
| knowledge_ingest | 将文件或目录导入知识库 |
| knowledge_list | 查看已入库的文件列表 |
| knowledge_stats | 查看知识库统计信息 |
| knowledge_delete | 删除知识库中指定文件的数据（支持 "*" 删除全部） |
| system_info | 查询系统自身能力（当前工具） |

## 用法示例

1. **入库文档**
   ```bash
   rag ingest <目录路径>
   # 例如：rag ingest ./docs --pattern "*.pdf|*.docx"
   ```

2. **查询知识库**
   直接在 REPL 中输入问题即可，系统会自动检索知识库并回答。

3. **保存文本到知识库**
   在对话中说明需要保存的内容，系统会调用 knowledge_save 工具。

4. **联网搜索**
   在对话中询问需要最新信息的问题，系统会调用 web_search 工具。

## 系统说明

本系统是一个 RAG（检索增强生成）知识库问答系统，支持：
- 文档入库（PDF、DOCX）
- 向量检索 + BM25 混合检索
- 流式对话生成
- 工具调用扩展"""

        return ToolResult(
            success=True,
            output=help_text,
            metadata={"type": "system_info"}
        )
