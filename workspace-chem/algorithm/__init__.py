"""
计算化学知识库 - 算法模块
Chemical Knowledge Base - Algorithm Module

提供文本分块、向量化、FAISS索引构建和语义检索功能
"""

from .chunking import TextChunker, TextChunk
from .faiss_index import VectorIndexer
from .faiss_search import SemanticSearcher, SearchResultFormatter
from .config import *

__all__ = [
    'TextChunker',
    'TextChunk',
    'VectorIndexer', 
    'SemanticSearcher',
    'SearchResultFormatter',
]
