"""
FAISS 语义检索模块 - FAISS Semantic Search
计算化学知识库问答系统

功能：
1. 加载FAISS索引进行语义检索
2. 实现检索结果排序和过滤
3. 提供多种检索策略
"""

import os
import json
import numpy as np
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
import faiss

# 配置路径
BASE_DIR = "/home/zzy/.openclaw/workspace/workspace-chem"
INDEX_DIR = os.path.join(BASE_DIR, "data", "index")


class SemanticSearcher:
    """语义检索器"""
    
    def __init__(
        self,
        model_name: str = "BAAI/bge-small-zh-v1.5",
        index_name: str = "chem_kb",
        min_score: float = 0.3,  # 最低相似度阈值
        rerank: bool = True  # 是否启用重排序
    ):
        """
        初始化检索器
        
        Args:
            model_name: embedding模型名称
            index_name: 索引名称
            min_score: 最低相似度分数
            rerank: 是否启用重排序
        """
        self.model_name = model_name
        self.index_name = index_name
        self.min_score = min_score
        self.rerank = rerank
        
        # 加载模型
        print(f"加载检索模型: {model_name}")
        self.model = SentenceTransformer(model_name)
        
        # 加载索引
        self.index = None
        self.metadata = []
        self.index_config = {}
        
        self._load_index()
    
    def _load_index(self):
        """加载索引和元数据"""
        index_path = os.path.join(INDEX_DIR, f"{self.index_name}.index")
        metadata_path = os.path.join(INDEX_DIR, f"{self.index_name}_metadata.json")
        
        if not os.path.exists(index_path):
            print(f"警告: 索引文件不存在 - {index_path}")
            return
        
        # 加载FAISS索引
        self.index = faiss.read_index(index_path)
        
        # 加载元数据
        with open(metadata_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            self.metadata = data.get('metadata', [])
            self.index_config = data
        
        print(f"索引加载完成: {self.index.ntotal} 个向量")
    
    def encode_query(self, query: str) -> np.ndarray:
        """编码查询文本"""
        embedding = self.model.encode(
            [query],
            normalize_embeddings=True
        )
        return embedding.astype('float32')
    
    def search(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
        return_scores: bool = True
    ) -> List[Dict[str, Any]]:
        """
        语义检索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            filters: 过滤条件 (如 {'source': 'gaussian_software'})
            return_scores: 是否返回分数
            
        Returns:
            检索结果列表
        """
        if self.index is None:
            print("错误: 索引未加载")
            return []
        
        # 编码查询
        query_embedding = self.encode_query(query)
        
        # 搜索（多取一些结果用于过滤）
        search_k = max(top_k * 3, 20)
        scores, indices = self.index.search(query_embedding, search_k)
        
        # 处理结果
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.metadata):
                continue
            
            # 基础过滤
            if score < self.min_score:
                continue
            
            result = self.metadata[idx].copy()
            result['score'] = float(score)
            
            # 应用过滤条件
            if filters:
                if not self._apply_filters(result, filters):
                    continue
            
            results.append(result)
            
            if len(results) >= top_k:
                break
        
        # 重排序（可选）
        if self.rerank and results:
            results = self._rerank(query, results)
        
        return results
    
    def _apply_filters(self, result: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        """应用过滤条件"""
        for key, value in filters.items():
            if key not in result:
                return False
            if isinstance(value, list):
                if result[key] not in value:
                    return False
            elif result[key] != value:
                return False
        return True
    
    def _rerank(self, query: str, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        简单重排序 - 基于关键词匹配
        
        Args:
            query: 原始查询
            results: 检索结果
            
        Returns:
            重排序后的结果
        """
        # 提取查询关键词
        query_terms = set(query.lower().split())
        
        for result in results:
            content = result.get('content', '').lower()
            content_terms = set(content.split())
            
            # 计算关键词重叠
            overlap = len(query_terms & content_terms)
            bonus = overlap * 0.05  # 每个匹配关键词加0.05
            
            result['score'] = result['score'] + bonus
        
        # 按分数排序
        results.sort(key=lambda x: x['score'], reverse=True)
        return results
    
    def search_by_source(
        self,
        query: str,
        sources: List[str],
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        按来源过滤检索
        
        Args:
            query: 查询文本
            sources: 来源列表
            top_k: 返回结果数量
            
        Returns:
            检索结果列表
        """
        return self.search(query, top_k, filters={'source': sources})
    
    def get_similar_chunks(
        self,
        chunk_id: str,
        top_k: int = 3
    ) -> List[Dict[str, Any]]:
        """
        查找相似文本块
        
        Args:
            chunk_id: 文本块ID
            top_k: 返回结果数量
            
        Returns:
            相似文本块列表
        """
        # 找到原始块
        original = None
        for meta in self.metadata:
            if meta.get('chunk_id') == chunk_id:
                original = meta
                break
        
        if not original:
            return []
        
        # 使用内容作为查询
        query = original.get('content', '')
        return self.search(query, top_k + 1)  # 多取一条排除自己


class SearchResultFormatter:
    """检索结果格式化器"""
    
    @staticmethod
    def format_result(result: Dict[str, Any], show_content: bool = True) -> str:
        """格式化单个结果"""
        lines = [
            f"📄 Chunk ID: {result.get('chunk_id', 'N/A')}",
            f"📌 来源: {result.get('source', 'N/A')}",
            f"📊 相似度: {result.get('score', 0):.4f}",
        ]
        
        if show_content:
            content = result.get('content', '')
            if content:
                lines.append(f"📝 内容: {content[:200]}...")
        
        return '\n'.join(lines)
    
    @staticmethod
    def format_results(results: List[Dict[str, Any]], show_content: bool = True) -> str:
        """格式化结果列表"""
        if not results:
            return "未找到相关结果"
        
        lines = [f"找到 {len(results)} 个相关结果:\n"]
        
        for i, result in enumerate(results, 1):
            lines.append(f"\n--- 结果 {i} ---")
            lines.append(SearchResultFormatter.format_result(result, show_content))
        
        return '\n'.join(lines)


def search_demo():
    """演示检索功能"""
    # 初始化检索器
    searcher = SemanticSearcher(
        index_name="chem_kb_demo",
        min_score=0.2,
        rerank=True
    )
    
    # 测试查询
    test_queries = [
        "分子动力学模拟",
        "量子化学计算方法",
        "Gaussian软件"
    ]
    
    print("\n" + "="*50)
    print("语义检索演示")
    print("="*50)
    
    for query in test_queries:
        print(f"\n查询: {query}")
        print("-" * 30)
        
        results = searcher.search(query, top_k=3)
        print(SearchResultFormatter.format_results(results, show_content=True))
    
    # 测试过滤
    print("\n" + "="*50)
    print("来源过滤演示")
    print("="*50)
    
    results = searcher.search("计算方法", top_k=5)
    print(SearchResultFormatter.format_results(results))


if __name__ == "__main__":
    search_demo()
