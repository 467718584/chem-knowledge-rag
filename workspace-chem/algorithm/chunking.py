"""
文本分块模块 - Text Chunking
计算化学知识库问答系统

分块策略：
1. 按段落分块（优先）
2. 按固定长度分块（512字符）
3. 保留段落结构和元信息
"""

import re
from typing import List, Dict, Any
from dataclasses import dataclass


@dataclass
class TextChunk:
    """文本块数据结构"""
    chunk_id: str
    content: str
    source: str  # 来源文档
    position: int  # 在原文中的位置
    char_count: int  # 字符数


class TextChunker:
    """文本分块器"""
    
    def __init__(self, chunk_size: int = 512, overlap: int = 50):
        """
        初始化分块器
        
        Args:
            chunk_size: 块最大字符数
            overlap: 块之间重叠字符数
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def split_by_paragraph(self, text: str) -> List[str]:
        """按段落分割文本"""
        # 分割段落（支持多种换行符）
        paragraphs = re.split(r'\n\s*\n', text.strip())
        return [p.strip() for p in paragraphs if p.strip()]
    
    def split_by_fixed_length(self, text: str) -> List[str]:
        """按固定长度分割文本"""
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = min(start + self.chunk_size, text_len)
            
            # 尝试在句子边界处分割
            if end < text_len:
                # 向前查找最后一个句号、逗号或空格
                last_punct = max(
                    text.rfind('。', start, end),
                    text.rfind('，', start, end),
                    text.rfind('；', start, end),
                    text.rfind('.', start, end),
                    text.rfind(',', start, end),
                    text.rfind(' ', start, end)
                )
                if last_punct > start + self.chunk_size // 2:
                    end = last_punct + 1
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - self.overlap if end < text_len else end
        
        return chunks
    
    def chunk_text(self, text: str, source: str = "unknown") -> List[TextChunk]:
        """
        对文本进行分块
        
        策略：
        1. 先按段落分割
        2. 如果段落过长，再按固定长度分割
        
        Args:
            text: 待分块文本
            source: 来源标识
            
        Returns:
            文本块列表
        """
        chunks = []
        chunk_id = 0
        position = 0
        
        # 先按段落分割
        paragraphs = self.split_by_paragraph(text)
        
        for para in paragraphs:
            # 如果段落长度小于阈值，直接作为一个块
            if len(para) <= self.chunk_size:
                chunks.append(TextChunk(
                    chunk_id=f"chunk_{source}_{chunk_id}",
                    content=para,
                    source=source,
                    position=position,
                    char_count=len(para)
                ))
                chunk_id += 1
                position += len(para)
            else:
                # 段落过长，按固定长度分割
                sub_chunks = self.split_by_fixed_length(para)
                for sub in sub_chunks:
                    chunks.append(TextChunk(
                        chunk_id=f"chunk_{source}_{chunk_id}",
                        content=sub,
                        source=source,
                        position=position,
                        char_count=len(sub)
                    ))
                    chunk_id += 1
                    position += len(sub)
        
        return chunks
    
    def chunk_documents(self, documents: List[Dict[str, Any]]) -> List[TextChunk]:
        """
        批量处理文档
        
        Args:
            documents: 文档列表，每项包含 'content' 和 'source' 字段
            
        Returns:
            文本块列表
        """
        all_chunks = []
        
        for doc in documents:
            content = doc.get('content', '')
            source = doc.get('source', doc.get('id', 'unknown'))
            
            if content:
                chunks = self.chunk_text(content, source)
                all_chunks.extend(chunks)
        
        return all_chunks


def demo():
    """演示分块功能"""
    sample_text = """
第一段内容：这是计算化学知识库的第一部分。我们讨论分子动力学模拟的基本原理。

第二段内容：分子动力学（Molecular Dynamics, MD）是一种计算方法，用于模拟原子和分子在给定温度和时间下的物理运动。这种方法广泛应用于化学、物理、生物和材料科学领域。

第三段内容：在分子动力学模拟中，牛顿运动方程被数值积分以产生原子轨迹。常用的积分算法包括Verlet算法、Velocity Verlet算法和Leap-frog算法。模拟的时间步长通常为1-2飞秒（10^-15秒），以确保数值稳定性同时保持计算效率。
"""
    
    chunker = TextChunker(chunk_size=200, overlap=30)
    chunks = chunker.chunk_text(sample_text, source="demo")
    
    print(f"分块结果：共 {len(chunks)} 个块\n")
    for i, chunk in enumerate(chunks):
        print(f"--- 块 {i+1} ---")
        print(f"ID: {chunk.chunk_id}")
        print(f"来源: {chunk.source}")
        print(f"字符数: {chunk.char_count}")
        print(f"内容: {chunk.content[:100]}...")
        print()


if __name__ == "__main__":
    demo()
