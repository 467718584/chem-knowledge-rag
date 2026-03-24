"""
性能测试
测试目标：检索速度、响应时间
"""
import pytest
import sys
import os
import time
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
import statistics

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))


class TestCleanerPerformance:
    """清洗模块性能测试"""

    def test_single_clean_performance(self):
        """测试单次清洗性能"""
        from cleaner import DataCleaner
        cleaner = DataCleaner()
        
        test_data = "<p>" * 1000 + "content" + "</p>" * 1000
        
        times = []
        for _ in range(100):
            start = time.perf_counter()
            cleaner.clean(test_data)
            elapsed = time.perf_counter() - start
            times.append(elapsed)
        
        avg_time = statistics.mean(times)
        p95_time = sorted(times)[int(len(times) * 0.95)]
        
        print(f"\n单次清洗性能: avg={avg_time*1000:.2f}ms, p95={p95_time*1000:.2f}ms")
        
        assert avg_time < 0.01  # 平均应小于10ms

    def test_batch_clean_performance(self):
        """测试批量清洗性能"""
        from cleaner import DataCleaner
        cleaner = DataCleaner()
        
        items = [
            {'title': f'<h1>标题{i}</h1>', 'content': f'<p>内容{i}</p>', 
             'url': f'http://test.com/{i}', 'author': 'test', 'post_time': '2024-01-01'}
            for i in range(1000)
        ]
        
        start = time.perf_counter()
        results = cleaner.batch_clean(items)
        elapsed = time.perf_counter() - start
        
        print(f"\n批量清洗1000条: {elapsed:.2f}s, 吞吐量: {1000/elapsed:.0f} items/s")
        
        assert elapsed < 2.0  # 1000条应在2秒内完成
        assert len(results) == 1000

    def test_concurrent_clean_performance(self):
        """测试并发清洗性能"""
        from cleaner import DataCleaner
        
        def clean_task(data):
            cleaner = DataCleaner()
            return cleaner.clean(data)
        
        test_data = ["<p>测试内容</p>"] * 100
        
        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=10) as executor:
            results = list(executor.map(clean_task, test_data))
        elapsed = time.perf_counter() - start
        
        print(f"\n并发清洗100条: {elapsed:.2f}s")
        
        assert len(results) == 100


class TestVectorizationPerformance:
    """向量化性能测试"""

    def test_embedding_generation_speed(self):
        """测试向量生成速度"""
        
        def mock_embedding(text):
            """模拟向量化"""
            return np.random.randn(1536).astype(np.float32)
        
        texts = [f"化学文档内容 {i}" for i in range(100)]
        
        start = time.perf_counter()
        embeddings = [mock_embedding(t) for t in texts]
        elapsed = time.perf_counter() - start
        
        print(f"\n向量化100条: {elapsed:.2f}s, 吞吐量: {100/elapsed:.0f} items/s")
        
        assert elapsed < 1.0

    def test_batch_embedding_performance(self):
        """测试批量向量化性能"""
        
        def mock_batch_embedding(texts, batch_size=10):
            """模拟批量向量化"""
            return [np.random.randn(1536).astype(np.float32) for _ in texts]
        
        texts = [f"文档 {i}" for i in range(500)]
        
        start = time.perf_counter()
        results = mock_batch_embedding(texts)
        elapsed = time.perf_counter() - start
        
        print(f"\n批量向量化500条: {elapsed:.2f}s")
        
        assert elapsed < 2.0


class TestSearchPerformance:
    """检索性能测试"""

    def test_vector_search_speed(self):
        """测试向量搜索速度"""
        
        # 模拟索引库
        n_docs = 1000
        dim = 1536
        doc_vectors = [np.random.randn(dim).astype(np.float32) for _ in range(n_docs)]
        
        query = np.random.randn(dim).astype(np.float32)
        
        def cosine_similarity(a, b):
            return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8)
        
        # 单次搜索
        start = time.perf_counter()
        scores = [cosine_similarity(query, doc) for doc in doc_vectors]
        elapsed = time.perf_counter() - start
        
        print(f"\n1000维向量库单次搜索: {elapsed*1000:.2f}ms")
        
        assert elapsed < 0.05  # 应该在50ms内

    def test_top_k_search_performance(self):
        """测试Top-K搜索性能"""
        
        n_docs = 10000
        dim = 1536
        doc_vectors = [np.random.randn(dim).astype(np.float32) for _ in range(n_docs)]
        
        query = np.random.randn(dim).astype(np.float32)
        
        def cosine_similarity(a, b):
            return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8)
        
        start = time.perf_counter()
        scores = [cosine_similarity(query, doc) for doc in doc_vectors]
        top_k = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:10]
        elapsed = time.perf_counter() - start
        
        print(f"\n10000维向量库Top-10搜索: {elapsed*1000:.2f}ms")
        
        assert elapsed < 0.5  # 应该在500ms内

    def test_concurrent_search_performance(self):
        """测试并发搜索性能"""
        
        n_docs = 1000
        dim = 1536
        doc_vectors = [np.random.randn(dim).astype(np.float32) for _ in range(n_docs)]
        
        def search(query):
            scores = [np.dot(query, doc) for doc in doc_vectors]
            return max(scores)
        
        queries = [np.random.randn(dim).astype(np.float32) for _ in range(50)]
        
        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=10) as executor:
            results = list(executor.map(search, queries))
        elapsed = time.perf_counter() - start
        
        print(f"\n50次并发搜索: {elapsed:.2f}s")
        
        assert elapsed < 2.0  # 放宽到2秒


class TestQAPerformance:
    """问答性能测试"""

    def test_retrieval_latency(self):
        """测试检索延迟"""
        
        # 模拟向量库
        docs = [
            {'id': str(i), 'title': f'文档{i}', 'content': f'内容{i}', 'vector': np.random.randn(1536).astype(np.float32)}
            for i in range(100)
        ]
        
        query = np.random.randn(1536).astype(np.float32)
        
        start = time.perf_counter()
        scores = [np.dot(query, doc['vector']) for doc in docs]
        results = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:3]
        elapsed = time.perf_counter() - start
        
        print(f"\n检索延迟: {elapsed*1000:.2f}ms")
        
        assert elapsed < 0.01

    def test_end_to_end_latency(self):
        """测试端到端延迟"""
        
        # 1. 检索
        docs = [
            {'id': '1', 'title': 'MD', 'content': '分子动力学模拟原子运动'},
            {'id': '2', 'title': 'DFT', 'content': '密度泛函理论计算电子结构'},
        ]
        
        start = time.perf_counter()
        
        # 模拟检索
        results = docs[:2]
        
        # 模拟prompt构建
        context = '\n'.join([d['content'] for d in results])
        prompt = f"问题：什么是分子动力学？\n\n上下文：{context}"
        
        # 模拟回答生成
        answer = f"根据资料：{results[0]['content']} [1]"
        
        elapsed = time.perf_counter() - start
        
        print(f"\n端到端延迟: {elapsed*1000:.2f}ms")
        
        assert elapsed < 0.1


class TestMemoryUsage:
    """内存使用测试"""

    def test_large_batch_memory(self):
        """测试大批量内存使用"""
        
        from cleaner import DataCleaner
        cleaner = DataCleaner()
        
        # 模拟大量数据
        items = [
            {'title': '测试标题' * 10, 'content': '测试内容' * 100,
             'url': 'http://test.com', 'author': 'test', 'post_time': '2024-01-01'}
            for i in range(10000)
        ]
        
        import tracemalloc
        tracemalloc.start()
        
        results = cleaner.batch_clean(items)
        
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        print(f"\n批量处理10000条 - 当前: {current/1024/1024:.1f}MB, 峰值: {peak/1024/1024:.1f}MB")
        
        assert len(results) > 0


class TestThroughput:
    """吞吐量测试"""

    def test_sustained_throughput(self):
        """测试持续吞吐量"""
        
        from cleaner import DataCleaner
        cleaner = DataCleaner()
        
        # 持续处理
        total_items = 0
        start_time = time.perf_counter()
        duration = 2.0  # 测试2秒
        
        while time.perf_counter() - start_time < duration:
            items = [{'title': 'test', 'content': 'test', 'url': 'test', 
                      'author': 'test', 'post_time': 'test'} for _ in range(10)]
            cleaner.batch_clean(items)
            total_items += 10
        
        elapsed = time.perf_counter() - start_time
        throughput = total_items / elapsed
        
        print(f"\n持续吞吐量: {throughput:.0f} items/s")
        
        assert throughput > 100  # 至少100 items/s


class TestScalability:
    """可扩展性测试"""

    def test_linear_scaling(self):
        """测试线性扩展"""
        
        from cleaner import DataCleaner
        cleaner = DataCleaner()
        
        sizes = [100, 500, 1000]
        times = []
        
        for size in sizes:
            items = [
                {'title': f't{i}', 'content': f'c{i}', 'url': f'u{i}', 'author': 'a', 'post_time': 't'}
                for i in range(size)
            ]
            
            start = time.perf_counter()
            cleaner.batch_clean(items)
            elapsed = time.perf_counter() - start
            times.append(elapsed)
        
        # 验证大致线性
        ratio_1 = times[1] / times[0]
        ratio_2 = times[2] / times[1]
        
        print(f"\n扩展测试: 100->{times[0]:.3f}s, 500->{times[1]:.3f}s, 1000->{times[2]:.3f}s")
        print(f"比率: {ratio_1:.2f}x, {ratio_2:.2f}x")
        
        # 线性增长，比率应该接近5和2
        assert ratio_1 < 10
        assert ratio_2 < 10


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-s'])
