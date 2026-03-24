"""
计算化学知识库问答系统 - AI模块

导出主要的类和函数
"""

from .prompt_template import (
    SYSTEM_PROMPT,
    format_question,
    format_context,
    format_answer,
    get_prompt_with_role,
    FAISS_CONFIG
)

from .rag_answer import (
    FAISSRetriever,
    LLMCaller,
    RAGPipeline
)

__all__ = [
    "SYSTEM_PROMPT",
    "format_question", 
    "format_context",
    "format_answer",
    "get_prompt_with_role",
    "FAISS_CONFIG",
    "FAISSRetriever",
    "LLMCaller",
    "RAGPipeline"
]
