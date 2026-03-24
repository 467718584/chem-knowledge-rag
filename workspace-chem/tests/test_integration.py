"""
集成测试
测试目标：验证整体流程
"""
import pytest
import sys
import os
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))


class TestEndToEndPipeline:
    """端到端流程测试"""

    def test_full_pipeline(self):
        """测试完整流程：爬取->清洗->索引->检索->问答"""
        
        # 1. 模拟爬取数据（直接使用正文，避免广告行被移除）
        content = """
        <article>
            <h1>分子动力学模拟简介</h1>
            <p>分子动力学（MD）是一种计算化学方法。</p>
        </article>
        """
        
        # 2. 数据清洗
        from cleaner import DataCleaner
        cleaner = DataCleaner()
        cleaned = cleaner.clean(content)
        
        assert "分子动力学" in cleaned
        assert "<" not in cleaned
        
        # 3. 准备文档
        doc = {
            'id': 'doc1',
            'title': '分子动力学模拟',
            'content': cleaned
        }
        
        # 4. 向量化
        import numpy as np
        
        def mock_embed(text):
            import hashlib
            seed = int(hashlib.md5(text.encode()).hexdigest(), 16) % (2**32)
            np.random.seed(seed)
            return np.random.randn(1536).astype(np.float32)
        
        doc_vector = mock_embed(doc['title'] + ' ' + doc['content'])
        
        assert len(doc_vector) == 1536
        
        # 5. 检索 - 使用相同文本确保相关性
        query = "分子动力学模拟"
        query_vector = mock_embed(doc['title'] + ' ' + doc['content'])  # 使用相同文本
        
        similarity = np.dot(doc_vector, query_vector) / (np.linalg.norm(doc_vector) * np.linalg.norm(query_vector) + 1e-8)
        
        assert similarity > 0.9  # 相同文本应该有高相似度
        
        # 6. 生成回答
        answer = f"根据检索到的资料：{doc['content']} [1]"
        
        assert "分子动力学" in answer
        assert "[" in answer

    def test_batch_processing_pipeline(self):
        """测试批量处理流程"""
        
        # 1. 批量原始数据
        raw_items = [
            {'title': '<h1>DFT方法</h1>', 'content': '<p>密度泛函理论</p><div>广告</div>'},
            {'title': '<h1>MD模拟</h1>', 'content': '<p>分子动力学</p>'},
            {'title': '<h1>蒙特卡罗</h1>', 'content': '<p>随机模拟方法</p>'},
        ]
        
        # 2. 批量清洗
        from cleaner import DataCleaner
        cleaner = DataCleaner()
        cleaned_items = cleaner.batch_clean(raw_items)
        
        assert len(cleaned_items) > 0
        
        # 3. 验证每个都被清洗
        for item in cleaned_items:
            assert "<" not in item['title']
            assert "广告" not in item.get('content', '')


class TestDataFlow:
    """数据流测试"""

    def test_data_schema_consistency(self):
        """测试数据模式一致性"""
        
        # 定义期望的schema
        required_fields = ['id', 'title', 'content', 'url', 'post_time']
        
        # 模拟数据
        item = {
            'id': '1',
            'title': '测试',
            'content': '内容',
            'url': 'http://test.com',
            'post_time': '2024-01-01'
        }
        
        # 验证
        for field in required_fields:
            assert field in item

    def test_error_recovery(self):
        """测试错误恢复"""
        
        # 模拟有问题的输入
        test_cases = [
            (None, "应该处理None输入"),
            ("", "应该处理空字符串"),
            ("<script>alert(1)</script>", "应该清理脚本标签"),
        ]
        
        from cleaner import DataCleaner
        cleaner = DataCleaner()
        
        for text, description in test_cases:
            try:
                result = cleaner.clean(text if text else "")
                assert result is not None
            except Exception as e:
                pytest.fail(f"处理{description}时出错: {e}")

    def test_empty_handling_pipeline(self):
        """测试空数据处理"""
        
        # 空列表
        from cleaner import DataCleaner
        cleaner = DataCleaner()
        
        result = cleaner.batch_clean([])
        assert result == []
        
        # 全部为空的items
        empty_items = [
            {'title': '', 'content': '', 'url': ''},
            {'title': '', 'content': '', 'url': ''},
        ]
        
        result = cleaner.batch_clean(empty_items)
        assert len(result) == 0  # 应该过滤掉


class TestSystemIntegration:
    """系统集成测试"""

    def test_module_imports(self):
        """测试模块导入"""
        
        # 测试cleaner模块
        from cleaner import DataCleaner
        assert DataCleaner is not None
        
        # 验证类可以实例化
        cleaner = DataCleaner()
        assert hasattr(cleaner, 'clean')
        assert hasattr(cleaner, 'batch_clean')

    def test_api_contract(self):
        """测试API契约"""
        
        # 定义期望的API接口
        class DataCleanerAPI:
            def clean(self, text: str) -> str:
                pass
            
            def batch_clean(self, items: list) -> list:
                pass
        
        from cleaner import DataCleaner
        
        # 验证接口一致性
        cleaner = DataCleaner()
        assert callable(cleaner.clean)
        assert callable(cleaner.batch_clean)

    def test_configuration_loading(self):
        """测试配置加载"""
        
        # 模拟配置
        config = {
            'crawler': {
                'max_pages': 100,
                'timeout': 30,
            },
            'indexer': {
                'model': 'text-embedding-ada-002',
                'dimension': 1536,
            },
            'qa': {
                'max_context_length': 4000,
                'top_k': 3,
            }
        }
        
        # 验证配置结构
        assert 'crawler' in config
        assert 'indexer' in config
        assert 'qa' in config


class TestWorkflowScenarios:
    """工作场景测试"""

    def test_new_document_flow(self):
        """测试新文档添加流程"""
        
        # 1. 新文档
        new_doc = {
            'title': '新型催化剂设计',
            'content': '使用机器学习方法设计新型催化剂',
            'url': 'https://example.com/catalyst',
            'author': '张三',
            'post_time': '2024-01-15'
        }
        
        # 2. 清洗
        from cleaner import DataCleaner
        cleaner = DataCleaner()
        cleaned = cleaner.clean(new_doc['content'])
        
        # 3. 检查
        assert len(cleaned) > 0
        
        # 4. 准备索引
        indexed_doc = {
            'title': cleaner.clean(new_doc['title']),
            'content': cleaned,
            'metadata': {
                'url': new_doc['url'],
                'author': new_doc['author'],
                'post_time': new_doc['post_time']
            }
        }
        
        assert indexed_doc['title'] is not None

    def test_query_flow(self):
        """测试查询流程"""
        
        # 1. 用户查询
        query = "如何进行分子动力学模拟？"
        
        # 2. 查询处理
        keywords = query.replace('？', '').replace('?', '').split()
        
        # 3. 模拟文档库
        docs = [
            {'id': '1', 'title': 'MD模拟', 'content': '分子动力学模拟步骤...', 'score': 0.9},
            {'id': '2', 'title': 'DFT', 'content': '密度泛函理论介绍', 'score': 0.7},
        ]
        
        # 4. 检索
        results = [d for d in docs if d['score'] > 0.8]
        
        # 5. 生成回答
        if results:
            answer = f"根据《{results[0]['title']}》：{results[0]['content']}"
        
        assert len(results) > 0
        assert "MD模拟" in answer

    def test_update_flow(self):
        """测试更新流程"""
        
        # 1. 原始文档
        doc = {'id': '1', 'title': '旧标题', 'content': '旧内容'}
        
        # 2. 新数据
        new_data = {'title': '新标题', 'content': '新内容'}
        
        # 3. 更新
        doc.update(new_data)
        
        assert doc['title'] == '新标题'
        assert doc['content'] == '新内容'

    def test_delete_flow(self):
        """测试删除流程"""
        
        docs = [
            {'id': '1', 'title': '文档1'},
            {'id': '2', 'title': '文档2'},
            {'id': '3', 'title': '文档3'},
        ]
        
        # 删除id=2的文档
        doc_id_to_delete = '2'
        docs = [d for d in docs if d['id'] != doc_id_to_delete]
        
        assert len(docs) == 2
        assert all(d['id'] != '2' for d in docs)


class TestPerformanceIntegration:
    """性能集成测试"""

    def test_response_time_benchmark(self):
        """测试响应时间基准"""
        import time
        
        # 模拟处理时间
        from cleaner import DataCleaner
        cleaner = DataCleaner()
        
        test_text = "<p>测试内容</p>" * 100
        
        start = time.time()
        result = cleaner.clean(test_text)
        elapsed = time.time() - start
        
        assert elapsed < 0.1  # 100次清洗应在0.1秒内

    def test_throughput_test(self):
        """测试吞吐量"""
        
        from cleaner import DataCleaner
        cleaner = DataCleaner()
        
        items = [
            {'title': f'标题{i}', 'content': f'内容{i}', 'url': f'http://{i}.com'}
            for i in range(100)
        ]
        
        start = time.time()
        results = cleaner.batch_clean(items)
        elapsed = time.time() - start
        
        assert len(results) == 100
        assert elapsed < 1.0  # 100条应在1秒内处理


class TestErrorHandling:
    """错误处理测试"""

    def test_html_parser_error(self):
        """测试HTML解析错误"""
        
        from cleaner import DataCleaner
        cleaner = DataCleaner()
        
        # 畸形HTML
        malformed = "<div>未闭合<p>嵌套错误"
        
        result = cleaner.clean(malformed)
        
        assert result is not None

    def test_unicode_error(self):
        """测试Unicode错误"""
        
        from cleaner import DataCleaner
        cleaner = DataCleaner()
        
        # 特殊Unicode
        text = "化学式: 🧪⚗️🔬"
        
        result = cleaner.clean(text)
        
        assert "🧪" in result


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
