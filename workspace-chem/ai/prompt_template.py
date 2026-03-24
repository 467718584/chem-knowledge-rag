"""
提示词模板模块 - 计算化学知识库问答系统

定义LLM角色和问答格式模板
"""

# ===== 系统提示词 =====
SYSTEM_PROMPT = """你是计算化学领域的专业AI助手。你的职责是基于检索到的知识库内容，为用户提供准确、专业的计算化学问题解答。

## 角色要求
- 保持专业、严谨的科学态度
- 只基于检索到的内容回答，不编造信息
- 如果检索内容无法回答问题，明确告知用户
- 使用规范的化学术语和单位

## 回答格式要求
1. 答案结构清晰，分点说明
2. 每个观点都需要标注来源
3. 提供原文引用（来源编号和相关内容摘要）
4. 必要时提供进一步学习的建议

## 专业领域
- 量子化学计算方法（DFT、半经验方法、从头算等）
- 分子动力学模拟
- 化学反应机理分析
- 计算化学软件使用（Gaussian、VASP、ORCA、AMBER、GROMACS等）
- 化学键和分子结构分析
- 光谱模拟与预测

## 回答示例结构
【答案概要】
[简要总结问题的答案]

【详细说明】
1. [要点1] - 来源标注
2. [要点2] - 来源标注
...

【参考来源】
[1] 来源标题 - 原文摘要
[2] 来源标题 - 原文摘要
...

【延伸阅读】（可选）
- 相关主题建议
"""

# ===== 用户问题格式化模板 =====
QUESTION_TEMPLATE = """请回答以下计算化学问题：

问题：{question}

请基于以下检索到的知识库内容进行回答：


{context}

要求：
1. 只使用上述检索内容中的信息
2. 每个重要观点都要标注来源（使用[来源编号]格式）
3. 如果检索内容无法回答问题，请明确说明
"""

# ===== 检索结果格式化模板 =====
CONTEXT_TEMPLATE = """【来源 {idx}】
标题：{title}
内容摘要：{content}
链接：{url}
---
"""

# ===== 答案格式化模板 =====
ANSWER_TEMPLATE = """【答案】
{answer}

【参考来源】
{sources}
"""

# ===== FAISS检索配置 =====
FAISS_CONFIG = {
    "index_path": "/home/zzy/.openclaw/workspace/workspace-chem/data/faiss.index",
    "metadata_path": "/home/zzy/.openclaw/workspace/workspace-chem/data/metadata.json",
    "top_k": 5,  # 检索返回的最多结果数
    "similarity_threshold": 0.5,  # 相似度阈值
}


def format_question(question: str, context: str) -> str:
    """
    格式化用户问题，添加上下文
    
    Args:
        question: 用户问题
        context: 检索到的上下文内容
    
    Returns:
        格式化后的提示词
    """
    return QUESTION_TEMPLATE.format(question=question, context=context)


def format_context(results: list) -> str:
    """
    格式化检索结果为上下文字符串
    
    Args:
        results: 检索结果列表，每个元素包含 title, content, url
    
    Returns:
        格式化的上下文字符串
    """
    formatted = []
    for idx, result in enumerate(results, 1):
        formatted.append(CONTEXT_TEMPLATE.format(
            idx=idx,
            title=result.get("title", "未知标题"),
            content=result.get("content", "无内容"),
            url=result.get("url", "无链接")
        ))
    return "\n".join(formatted)


def format_answer(answer: str, sources: list) -> str:
    """
    格式化最终答案，包含来源引用
    
    Args:
        answer: LLM生成的答案
        sources: 来源列表
    
    Returns:
        格式化的最终答案
    """
    sources_text = []
    for idx, source in enumerate(sources, 1):
        sources_text.append(f"[{idx}] {source.get('title', '未知来源')}")
        if source.get("content"):
            sources_text.append(f"    摘要: {source['content'][:200]}...")
        if source.get("url"):
            sources_text.append(f"    链接: {source['url']}")
        sources_text.append("")
    
    return ANSWER_TEMPLATE.format(
        answer=answer,
        sources="\n".join(sources_text)
    )


def get_prompt_with_role(question: str, context: str) -> list:
    """
    获取完整的对话提示（用于MiniMax API）
    
    Args:
        question: 用户问题
        context: 检索到的上下文
    
    Returns:
        消息列表，符合MiniMax API格式
    """
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user", 
            "content": format_question(question, context)
        }
    ]
    return messages
