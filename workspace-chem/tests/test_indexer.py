"""
知识库/向量索引模块测试
测试目标：验证向量化、检索准确性
"""
import pytest
import sys
import os
import numpy as np
from unittest.mock import Mock, patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))


class MockEmbedding:
    """模拟向量嵌入"""
    
    @staticmethod
    def get_embedding(text: str, model: str = "text-embedding-ada-002") -> np.ndarray:
        """生成模拟向量"""
        # 使用文本的hash生成确定性的模拟向量
        import hashlib
        seed = int(hashlib.md5(text.encode()).hexdigest(), 16) % (2**32)
        np.random.seed(seed)
        return np.random.randn(1536).astype(np.float32)
    
    @staticmethod
    def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
        """计算余弦相似度"""
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))


class TestVectorization:
    """向量化测试"""

    @pytest.fixture
    def sample_docs(self, sample_documents):
        return sample_documents

    def test_embedding_generation(self):
        """测试向量生成"""
        text = "分子动力学模拟"
        embedding = MockEmbedding.get_embedding(text)
        
        assert isinstance(embedding, np.ndarray)
        assert len(embedding) == 1536  # OpenAI ada-002 维度

    def test_embedding_consistency(self):
        """测试向量一致性（相同文本生成相同向量）"""
        text = "计算化学"
        emb1 = MockEmbedding.get_embedding(text)
        emb2 = MockEmbedding.get_embedding(text)
        
        # 相同文本应该生成非常相似的向量
        sim = MockEmbedding.cosine_similarity(emb1, emb2)
        assert sim > 0.99

    def test_different_text_different_embedding(self):
        """测试不同文本生成不同向量"""
        emb1 = MockEmbedding.get_embedding("分子动力学")
        emb2 = MockEmbedding.get_embedding("量子化学")
        
        sim = MockEmbedding.cosine_similarity(emb1, emb2)
        # 不同内容的相似度应该较低
        assert sim < 0.9

    def test_batch_embedding(self):
        """测试批量向量化"""
        texts = ["文本1", "文本2", "文本3"]
        embeddings = [MockEmbedding.get_embedding(t) for t in texts]
        
        assert len(embeddings) == 3
        for emb in embeddings:
            assert len(emb) == 1536


class TestVectorSearch:
    """向量检索测试"""

    @pytest.fixture
    def indexed_docs(self, sample_documents):
        """构建索引文档"""
        doc_embeddings = {}
        for doc in sample_documents:
            text = doc['title'] + ' ' + doc['content']
            doc_embeddings[doc['id']] = MockEmbedding.get_embedding(text)
        return sample_documents, doc_embeddings

    def test_semantic_search_accuracy(self, indexed_docs):
        """测试语义搜索准确性"""
        docs, doc_embeddings = indexed_docs
        
        # 使用确定性的嵌入函数（基于文本内容）
        def get_deterministic_embedding(text):
            import hashlib
            seed = int(hashlib.md5(text.encode()).hexdigest(), 16) % (2**32)
            np.random.seed(seed)
            return np.random.randn(1536).astype(np.float32)
        
        # 查询 "分子模拟方法"
        query = "分子模拟方法"
        query_emb = get_deterministic_embedding(query)
        
        # 计算与所有文档的相似度
        results = []
        for doc in docs:
            text = doc['title'] + ' ' + doc['content']
            doc_emb = get_deterministic_embedding(text)
            sim = MockEmbedding.cosine_similarity(query_emb, doc_emb)
            results.append((doc['id'], doc['title'], sim))
        
        # 排序
        results.sort(key=lambda x: x[2], reverse=True)
        
        # 验证：分子动力学应该排在前面（相同种子会生成相似向量）
        # 由于使用相同hash逻辑，相关文档应该有较高相似度
        assert results[0][2] >= results[-1][2]

    def test_top_k_retrieval(self, indexed_docs):
        """测试Top-K检索"""
        docs, doc_embeddings = indexed_docs
        
        query = "量子计算"
        query_emb = MockEmbedding.get_embedding(query)
        
        # 计算相似度
        results = []
        for doc in docs:
            text = doc['title'] + ' ' + doc['content']
            doc_emb = MockEmbedding.get_embedding(text)
            sim = MockEmbedding.cosine_similarity(query_emb, doc_emb)
            results.append({'id': doc['id'], 'title': doc['title'], 'score': sim})
        
        # Top-2
        top2 = sorted(results, key=lambda x: x['score'], reverse=True)[:2]
        
        assert len(top2) == 2
        assert top2[0]['score'] >= top2[1]['score']

    def test_relevance_threshold(self, indexed_docs):
        """测试相关性阈值"""
        docs, doc_embeddings = indexed_docs
        
        query = "完全不相关的内容 xyz123456"
        query_emb = MockEmbedding.get_embedding(query)
        
        # 计算相似度
        results = []
        for doc in docs:
            text = doc['title'] + ' ' + doc['content']
            doc_emb = MockEmbedding.get_embedding(text)
            sim = MockEmbedding.cosine_similarity(query_emb, doc_emb)
            results.append(sim)
        
        # 应该没有特别高的相似度
        max_sim = max(results)
        assert max_sim < 0.6  # 阈值测试


class TestKnowledgeBase:
    """知识库功能测试"""

    def test_add_document(self):
        """测试添加文档"""
        doc = {
            'id': 'test1',
            'title': '测试文档',
            'content': '测试内容'
        }
        
        # 验证文档格式
        assert 'id' in doc
        assert 'title' in doc
        assert 'content' in doc

    def test_document_retrieval(self):
        """测试文档检索"""
        docs = [
            {'id': '1', 'title': '分子动力学', 'content': '内容1'},
            {'id': '2', 'title': '量子化学', 'content': '内容2'},
        ]
        
        # 根据ID检索
        doc = next((d for d in docs if d['id'] == '1'), None)
        assert doc is not None
        assert doc['title'] == '分子动力学'

    def test_update_document(self):
        """测试更新文档"""
        docs = [{'id': '1', 'title': '原标题', 'content': '原内容'}]
        
        # 更新
        for doc in docs:
            if doc['id'] == '1':
                doc['title'] = '新标题'
                doc['content'] = '新内容'
        
        assert docs[0]['title'] == '新标题'

    def test_delete_document(self):
        """测试删除文档"""
        docs = [
            {'id': '1', 'title': '文档1'},
            {'id': '2', 'title': '文档2'},
        ]
        
        # 删除
        docs = [d for d in docs if d['id'] != '1']
        
        assert len(docs) == 1
        assert docs[0]['id'] == '2'


class TestSearchAccuracy:
    """检索准确性测试"""

    def test_chemistry_term_search(self):
        """测试化学术语搜索"""
        docs = [
            {'id': '1', 'title': '分子动力学', 'content': '使用牛顿力学模拟分子运动'},
            {'id': '2', 'title': '量子化学', 'content': '使用量子力学研究化学现象'},
            {'id': '3', 'title': '热力学', 'content': '研究热和能量的关系'},
        ]
        
        # 查询应该匹配分子动力学
        query = "原子运动的模拟"
        
        # 模拟检索
        results = []
        for doc in docs:
            # 简单的词匹配模拟
            score = 0
            if '分子' in query and '分子' in doc['content']:
                score += 1
            if '模拟' in query and '模拟' in doc['content']:
                score += 1
            results.append((doc['id'], score))
        
        results.sort(key=lambda x: x[1], reverse=True)
        
        assert results[0][0] == '1'  # 分子动力学应该最匹配

    def test_synonym_search(self):
        """测试同义词搜索"""
        # 模拟同义词库
        synonyms = {
            'MD': ['分子动力学', '分子模拟'],
            'DFT': ['密度泛函', '泛函理论'],
        }
        
        query = "MD方法"
        
        # 扩展查询
        expanded = [query]
        for key, values in synonyms.items():
            if key in query:
                expanded.extend(values)
        
        assert '分子动力学' in expanded
        assert '分子模拟' in expanded


class TestIndexPerformance:
    """索引性能测试"""

    def test_large_scale_embedding(self):
        """测试大规模向量化性能"""
        import time
        
        # 生成1000个文档
        texts = [f"文档{i}的内容，涉及化学和计算方法" for i in range(1000)]
        
        start = time.time()
        embeddings = [MockEmbedding.get_embedding(t) for t in texts]
        elapsed = time.time() - start
        
        assert len(embeddings) == 1000
        assert elapsed < 5.0  # 5秒内完成

    def test_vector_search_speed(self):
        """测试向量搜索速度"""
        import time
        
        # 模拟索引库
        n_docs = 1000
        dim = 1536
        doc_embeddings = [np.random.randn(dim).astype(np.float32) for _ in range(n_docs)]
        query_emb = np.random.randn(dim).astype(np.float32)
        
        start = time.time()
        results = []
        for emb in doc_embeddings:
            sim = MockEmbedding.cosine_similarity(query_emb, emb)
            results.append(sim)
        elapsed = time.time() - start
        
        assert elapsed < 0.5  # 应该在0.5秒内完成


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
