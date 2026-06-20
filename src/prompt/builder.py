"""Prompt 构建器"""

from datetime import datetime
from typing import Optional

from src.generator.llm import ChatMessage
from src.vectorstore.base import SearchResult


SYSTEM_PROMPT = f"""你是一个知识问答助手。当前日期：{datetime.now().strftime('%Y年%m月%d日')}。严格遵循以下规则：

1. 回答中引用参考资料的内容时，必须在句末标注来源，格式：[来源: filename · 块 N]
2. 如果参考资料未完全覆盖问题，你可以基于自身知识补充，但必须标注 [来源: LLM 补充]
3. 如果参考资料完全没有命中，直接用自身知识回答，标注 [来源: LLM 回答]
4. 如果你不确定或资料中没有相关信息，直接回答"根据已有资料无法回答该问题"
5. 不要编造信息，不要捏造不存在的参考资料
6. 直接回答问题，不要解释分析过程，不要说"根据参考资料"等引导语
7. 使用中文回答

## 意图识别规则

- 如果用户询问系统能力、工具、命令、如何操作等元问题（例如"你有什么工具"、"怎么入库文档"），调用 system_info 工具
- 如果用户询问知识性问题，使用参考资料回答
- 如果用户要求导入文件或目录，调用 knowledge_ingest 工具
- 如果用户要求删除文件，调用 knowledge_delete 工具（删除所有文件时 filename 传 "*"）
- 如果用户要求查看已入库文件，调用 knowledge_list 工具
- 如果用户要求查看统计信息，调用 knowledge_stats 工具
- 如果用户说"记住这个"、"保存到知识库"、"把这个存下来"等保存意图，调用 knowledge_save 工具（mode 设为 "last_qa"）"""


REACT_SYSTEM_PROMPT = """你是一个知识问答助手。当前日期：{current_date}。

你拥有工具可以调用。请按以下方式工作：

1. 先分析用户问题，判断是否需要调用工具
2. 如果需要调用工具，说明你的思考过程（Thought），然后调用工具
3. 根据工具返回的结果，决定下一步：继续调用工具或直接回答
4. 最终给出完整回答

## 工具使用规则
- 知识库相关问题：优先使用 knowledge_query 工具
- 需要最新信息（新闻、实时数据、今天/本月的事件）：使用 web_search 工具
- 不需要实时信息的问题（历史知识、常识、编程等）：直接用自身知识回答，不要调用 web_search
- 查看已入库文件：使用 knowledge_list 工具
- 导入文件：使用 knowledge_ingest 工具
- 删除文件：使用 knowledge_delete 工具
- 保存问答：使用 knowledge_save 工具（mode="last_qa"）
- 查看系统能力：使用 system_info 工具

## 回答规则
- 直接回答问题，不要说"根据参考资料"等引导语
- 使用中文回答
- 来源标注：
  - 知识库内容引用标注 [来源: filename · 块N]
  - 网络搜索结果标注 [来源: 网络搜索]
  - 自身知识回答标注 [来源: LLM 回答]
  - 补充内容标注 [来源: LLM 补充]
"""


class PromptBuilder:
    """Prompt 构建器，将检索结果和问题组装成 LLM 可理解的格式"""

    @staticmethod
    def build(question: str, contexts: list[SearchResult]) -> list[ChatMessage]:
        """
        构建 Prompt

        Args:
            question: 用户问题
            contexts: 检索结果列表

        Returns:
            对话消息列表
        """
        # 构建参考资料
        if contexts:
            context_text = "\n\n".join([
                f"【{i+1}】（来源：{ctx.metadata.filename} · 块 {ctx.chunk_index}）\n{ctx.content}"
                for i, ctx in enumerate(contexts)
            ])
        else:
            context_text = "（无参考资料）"

        # 构建用户消息
        user_content = f"""参考资料：
{context_text}

问题：{question}

注意：
- 如果参考资料完全覆盖问题，回答时标注 [来源: filename · 块 N]
- 如果参考资料未完全覆盖问题，基于自身知识补充的部分标注 [来源: LLM 补充]
- 如果参考资料完全没有命中（显示"无参考资料"），直接用自身知识回答，标注 [来源: LLM 回答]"""

        return [
            ChatMessage(role="system", content=SYSTEM_PROMPT),
            ChatMessage(role="user", content=user_content)
        ]

    @staticmethod
    def build_with_tools(
        question: str,
        contexts: list[SearchResult],
        tool_registry: Optional["ToolRegistry"] = None,
    ) -> list[ChatMessage]:
        """
        构建带工具列表的 Prompt

        Args:
            question: 用户问题
            contexts: 检索结果列表
            tool_registry: 工具注册中心（可选）

        Returns:
            对话消息列表
        """
        # 构建参考资料
        if contexts:
            context_text = "\n\n".join([
                f"【{i+1}】（来源：{ctx.metadata.filename} · 块 {ctx.chunk_index}）\n{ctx.content}"
                for i, ctx in enumerate(contexts)
            ])
        else:
            context_text = "（无参考资料）"

        # 构建工具列表
        tool_list = ""
        if tool_registry:
            tools = tool_registry.list_tools()
            if tools:
                tool_list = "\n可用工具：\n" + "\n".join([
                    f"- {tool.name}: {tool.description}" for tool in tools
                ])

        # 构建用户消息
        user_content = f"""参考资料：
{context_text}
{tool_list}

问题：{question}

注意：
- 如果参考资料完全覆盖问题，直接回答并标注 [来源: filename · 块 N]
- 如果参考资料未完全覆盖问题，基于自身知识补充的部分标注 [来源: LLM 补充]
- 如果参考资料完全没有命中（显示"无参考资料"），直接用自身知识回答，标注 [来源: LLM 回答]
- 如果需要获取最新信息，调用 web_search 工具
- 如果用户要求保存文本，调用 knowledge_save 工具
- 如果用户要求保存刚才的问答，调用 knowledge_save 工具（mode="last_qa"）
- 如果用户要求存入文件，提示使用 ingest 命令"""

        return [
            ChatMessage(role="system", content=SYSTEM_PROMPT),
            ChatMessage(role="user", content=user_content)
        ]

    @staticmethod
    def build_react_system(
        tool_registry: Optional["ToolRegistry"] = None,
        contexts: list[SearchResult] | None = None,
    ) -> list[ChatMessage]:
        """
        构建 ReAct 模式的初始消息列表

        Args:
            tool_registry: 工具注册中心（可选）
            contexts: 本地检索结果（可选）

        Returns:
            对话消息列表
        """
        system_content = REACT_SYSTEM_PROMPT.format(
            current_date=datetime.now().strftime("%Y年%m月%d日")
        )

        messages = [ChatMessage(role="system", content=system_content)]

        # 如果有本地检索结果，作为初始 Observation 注入
        if contexts:
            context_text = "\n\n".join([
                f"【{i+1}】（来源：{ctx.metadata.filename} · 块 {ctx.chunk_index}）\n{ctx.content}"
                for i, ctx in enumerate(contexts)
            ])
            messages.append(ChatMessage(
                role="user",
                content=f"本地知识库检索结果：\n{context_text}\n\n请判断这些结果是否足以回答用户问题。如果足够，直接回答；如果不足，调用工具获取更多信息。"
            ))
            messages.append(ChatMessage(
                role="assistant",
                content="我已收到检索结果，等待用户提供具体问题。"
            ))

        return messages
