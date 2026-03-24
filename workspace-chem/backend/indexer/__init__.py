"""
FAISS索引构建模块 - 文本向量化和存储
"""
import os
import json
import pickle
import numpy as np
from typing import List, Dict, Tuple, Optional
import logging

logger = logging.getLogger(__name__)

# 尝试导入faiss
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    logger.warning("faiss not available, using numpy-based fallback")

# 尝试导入sentence-transformers
try:
    from sentence_transformers import SentenceTransformer
    ST_AVAILABLE = True
except ImportError:
    ST_AVAILABLE = False
    logger.warning("sentence-transformers not available")


class VectorStore:
    """向量存储管理"""
    
    def __init__(self, index_dir: str = None, model_name: str = "bge-small-zh-v1.5"):
        self.index_dir = index_dir or "/home/zzy/.openclaw/workspace/workspace-chem/data/vector_store"
        os.makedirs(self.index_dir, exist_ok=True)
        
        self.model_name = model_name
        self.model = None
        self.index = None
        self.documents = []  # 存储原始文本
        self.metadata = []   # 存储元数据
        
        self._load_model()
    
    def _load_model(self):
        """加载嵌入模型"""
        if ST_AVAILABLE:
            logger.info(f"Loading model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            self.dimension = self.model.get_sentence_embedding_dimension()
            logger.info(f"Model loaded, dimension: {self.dimension}")
        else:
            # 使用随机向量作为fallback
            self.dimension = 512
            logger.warning("Using random vectors as fallback")
    
    def _encode(self, texts: List[str]) -> np.ndarray:
        """文本向量化"""
        if self.model:
            embeddings = self.model.encode(texts, show_progress_bar=True)
            return embeddings
        else:
            # fallback: 随机向量
            return np.random.randn(len(texts), self.dimension).astype('float32')
    
    def build_index(self, documents: List[Dict]) -> str:
        """构建FAISS索引"""
        # 准备文本
        texts = []
        meta = []
        
        for doc in documents:
            # 合并标题和内容
            text = f"{doc.get('title', '')} {doc.get('content', '')}".strip()
            if not text:
                continue
            
            texts.append(text)
            meta.append({
                'title': doc.get('title', ''),
                'url': doc.get('url', ''),
                'author': doc.get('author', ''),
            })
            
            # 处理回复
            for reply in doc.get('replies', []):
                reply_text = reply.get('content', '')
                if reply_text:
                    texts.append(reply_text)
                    meta.append({
                        'title': f"Re: {doc.get('title', '')}",
                        'url': doc.get('url', ''),
                        'author': reply.get('author', ''),
                        'is_reply': True
                    })
        
        logger.info(f"Building index for {len(texts)} documents")
        
        # 向量化
        embeddings = self._encode(texts)
        
        # 构建FAISS索引
        if FAISS_AVAILABLE:
            # 使用IndexFlatIP (内积) 或 IndexFlatL2 (欧氏距离)
            # 先归一化再用内积等价于余弦相似度
            embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
            self.index = faiss.IndexFlatIP(embeddings.shape[1])
            self.index.add(embeddings)
        else:
            # numpy fallback
            self.index = embeddings
        
        self.documents = texts
        self.metadata = meta
        
        # 保存索引
        return self.save_index()
    
    def save_index(self, index_name: str = "knowledge.index") -> str:
        """保存索引到文件"""
        index_path = os.path.join(self.index_dir, index_name)
        
        if FAISS_AVAILABLE and self.index:
            faiss.write_index(self.index, index_path)
        
        # 保存文档和元数据
        docs_path = os.path.join(self.index_dir, "documents.pkl")
        with open(docs_path, 'wb') as f:
            pickle.dump({
                'documents': self.documents,
                'metadata': self.metadata,
                'model_name': self.model_name
            }, f)
        
        logger.info(f"Index saved to {index_path}")
        return index_path
    
    def load_index(self, index_name: str = "knowledge.index") -> bool:
        """加载索引"""
        index_path = os.path.join(self.index_dir, index_name)
        
        if not os.path.exists(index_path):
            logger.warning(f"Index not found: {index_path}")
            return False
        
        if FAISS_AVAILABLE:
            self.index = faiss.read_index(index_path)
        
        docs_path = os.path.join(self.index_dir, "documents.pkl")
        if os.path.exists(docs_path):
            with open(docs_path, 'rb') as f:
                data = pickle.load(f)
                self.documents = data.get('documents', [])
                self.metadata = data.get('metadata', [])
                self.model_name = data.get('model_name', self.model_name)
        
        logger.info(f"Index loaded: {len(self.documents)} documents")
        return True
    
    def search(self, query: str, top_k: int = 5) -> List[Dict]:
        """搜索相似文档"""
        if not self.index or not self.documents:
            logger.warning("Index not loaded")
            return []
        
        # 向量化查询
        query_vec = self._encode([query])
        
        if FAISS_AVAILABLE:
            query_vec = query_vec / np.linalg.norm(query_vec, axis=1, keepdims=True)
            distances, indices = self.index.search(query_vec, top_k)
        else:
            # numpy fallback: 计算余弦相似度
            similarities = np.dot(self.index, query_vec.T).flatten()
            indices = np.argsort(similarities)[-top_k:][::-1]
            distances = similarities[indices]
        
        results = []
        for idx, dist in zip(indices[0], distances[0]):
            if idx < len(self.documents):
                results.append({
                    'text': self.documents[idx],
                    'metadata': self.metadata[idx],
                    'score': float(dist)
                })
        
        return results
    
    def get_stats(self) -> Dict:
        """获取索引统计信息"""
        return {
            'document_count': len(self.documents),
            'dimension': self.dimension,
            'model': self.model_name,
            'index_type': 'faiss' if FAISS_AVAILABLE else 'numpy'
        }


if __name__ == '__main__':
    store = VectorStore()
    # 测试
    test_docs = [
        {'title': 'Gaussian使用教程', 'content': '如何用Gaussian进行几何优化'},
        {'title': 'DFT计算方法', 'content': '密度泛函理论的基组选择'},
    ]
    store.build_index(test_docs)
    results = store.search("如何优化几何结构")
    print(results)
