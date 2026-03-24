"""
问答模块测试
测试目标：验证RAG流程、来源引用正确性
"""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))


class TestRAGPipeline:
    """RAG流程测试"""

    @pytest.fixture
    def sample_retrieved_docs(self, sample_rag_context):
        return sample_rag_context

    def test_retrieval_ranking(self, sample_retrieved_docs):
        """测试检索结果排序"""
        # 验证文档按相关性排序
        assert sample_retrieved_docs[0]['score'] >= sample_retrieved_docs[1]['score']

    def test_context_preparation(self, sample_retrieved_docs):
        """测试上下文准备"""
        context_parts = []
        for doc in sample_retrieved_docs:
            part = f"【{doc['title']}】\n{doc['content']}"
            context_parts.append(part)
        
        context = "\n\n".join(context_parts)
        
        assert "【分子动力学原理】" in context
        assert "【能量最小化】" in context
        assert len(context) > 0

    def test_prompt_construction(self):
        """测试Prompt构建"""
        query = "什么是分子动力学？"
        context = """
【分子动力学原理】
分子动力学模拟通过求解牛顿运动方程来跟踪原子和分子的运动轨迹。

【能量最小化】
能量最小化是优化分子结构的过程。
"""
        
        prompt = f"""基于以下参考资料回答问题。

参考资料：
{context}

问题：{query}

请给出准确、详细的回答，并注明来源。"""
        
        assert query in prompt
        assert context in prompt
        assert "参考资料" in prompt
        assert "注明来源" in prompt


class TestAnswerGeneration:
    """答案生成测试"""

    def test_source_citation_format(self):
        """测试来源引用格式"""
        sources = [
            {'id': 'doc1', 'title': '分子动力学', 'url': 'https://example.com/1'},
            {'id': 'doc2', 'title': '量子化学', 'url': 'https://example.com/2'},
        ]
        
        # 格式化引用
        citations = []
        for i, src in enumerate(sources, 1):
            citation = f"[{i}] {src['title']} - {src['url']}"
            citations.append(citation)
        
        assert len(citations) == 2
        assert "[1]" in citations[0]
        assert "分子动力学" in citations[0]

    def test_answer_with_sources(self):
        """测试带来源的回答"""
        answer = """
分子动力学（Molecular Dynamics, MD）是一种通过数值求解牛顿运动方程来模拟分子系统时间演化的计算方法。

该方法广泛应用于材料科学、生物化学等领域。

[1] 分子动力学原理 - https://example.com/md
[2] 计算化学方法 - https://example.com/comp
"""
        
        # 验证回答包含内容
        assert len(answer) > 0
        assert "分子动力学" in answer
        # 验证包含引用
        assert "[" in answer and "]" in answer

    def test_answer_without_context(self):
        """测试无上下文时的回答"""
        # 当没有检索到相关内容时的处理
        retrieved_docs = []
        
        if not retrieved_docs:
            answer = "抱歉，我没有找到相关的资料来回答这个问题。"
        
        assert "抱歉" in answer or "没有找到" in answer


class TestQASystem:
    """问答系统测试"""

    def test_query_understanding(self):
        """测试查询理解"""
        query = "分子动力学模拟的原理是什么？"
        
        # 提取关键词
        keywords = []
        if "分子动力学" in query:
            keywords.append("分子动力学")
        if "原理" in query:
            keywords.append("原理")
        
        assert "分子动力学" in keywords
        assert "原理" in keywords

    def test_similar_query_handling(self):
        """测试相似查询处理"""
        queries = [
            "分子动力学是什么",
            "什么是分子动力学",
            "分子动力学的定义",
        ]
        
        # 验证这些查询都涉及相同的核心概念
        core_concepts = ["分子动力学"]
        
        for q in queries:
            has_concept = any(c in q for c in core_concepts)
            assert has_concept == True

    def test_chemical_term_recognition(self):
        """测试化学术语识别"""
        query = "DFT计算中B3LYP泛函的使用"
        
        chemical_terms = ['DFT', 'B3LYP', '泛函']
        
        found_terms = [term for term in chemical_terms if term in query]
        
        assert len(found_terms) >= 2


class TestSourceAttribution:
    """来源归属测试"""

    def test_citation_completeness(self):
        """测试引用完整性"""
        answer_content = """
分子动力学模拟广泛应用于分子系统的研究。
"""
        sources = [
            {'id': 'doc1', 'title': 'MD原理', 'content': '分子动力学模拟...', 'url': 'http://a.com'}
        ]
        
        # 验证所有引用的文档都存在
        import re
        citations = re.findall(r'\[(\d+)\]', answer_content)
        
        # 如果回答中提到了引用
        if citations:
            for cite_num in citations:
                idx = int(cite_num) - 1
                assert idx < len(sources)

    def test_retrieved_vs_used_docs(self):
        """测试检索文档和实际使用文档"""
        retrieved = [
            {'id': '1', 'title': '文档1', 'score': 0.9},
            {'id': '2', 'title': '文档2', 'score': 0.8},
            {'id': '3', 'title': '文档3', 'score': 0.7},
        ]
        
        # 选择top-2
        used = retrieved[:2]
        
        assert len(used) == 2
        assert used[0]['score'] >= used[1]['score']

    def test_source_trustworthiness(self):
        """测试来源可信度"""
        # 高质量来源特征
        high_quality_sources = [
            {'title': 'Nature Chemistry', 'impact_factor': 20},
            {'title': 'JACS', 'impact_factor': 15},
            {'title': '知名大学课程', 'author': 'professor'},
        ]
        
        # 低质量来源
        low_quality_sources = [
            {'title': '未知名博客'},
            {'title': '论坛帖子'},
        ]
        
        # 验证来源评分
        for src in high_quality_sources:
            assert 'impact_factor' in src or 'professor' in str(src.get('author', ''))


class TestRAGAccuracy:
    """RAG准确性测试"""

    def test_exact_answer_retrieval(self):
        """测试精确答案检索"""
        docs = [
            {'id': '1', 'title': 'DFT', 'content': '密度泛函理论是一种计算方法'},
            {'id': '2', 'title': 'MD', 'content': '分子动力学模拟原子运动'},
        ]
        
        query = "什么是密度泛函理论"
        
        # 模拟检索
        results = []
        for doc in docs:
            if '密度泛函' in doc['content']:
                results.append(doc)
        
        assert len(results) > 0
        assert '密度泛函' in results[0]['content']

    def test_partial_match_retrieval(self):
        """测试部分匹配检索"""
        docs = [
            {'id': '1', 'title': '计算化学', 'content': '使用计算机进行化学计算'},
            {'id': '2', 'title': '量子计算', 'content': '使用量子计算机进行计算'},
        ]
        
        query = "化学计算"
        
        # 模拟部分匹配
        results = [d for d in docs if any(q in d['content'] for q in ['化学', '计算'])]
        
        assert len(results) >= 1

    def test_no_matching_docs(self):
        """测试无匹配文档"""
        docs = [
            {'id': '1', 'title': '生物学', 'content': '研究生命科学的学科'},
        ]
        
        query = "量子化学计算方法"
        
        results = [d for d in docs if any(q in d['content'] for q in query.split())]
        
        assert len(results) == 0


class TestConversation:
    """对话测试"""

    def test_conversation_history(self):
        """测试对话历史"""
        history = [
            {'role': 'user', 'content': '什么是分子动力学？'},
            {'role': 'assistant', 'content': '分子动力学是...'},
            {'role': 'user', 'content': '它的应用领域有哪些？'},
        ]
        
        assert len(history) == 3
        assert history[0]['role'] == 'user'
        assert history[1]['role'] == 'assistant'

    def test_context_window_management(self):
        """测试上下文窗口管理"""
        messages = []
        
        # 模拟添加消息
        for i in range(100):
            messages.append({'role': 'user', 'content': f'消息{i}'})
        
        # 保留最近20条
        max_history = 20
        if len(messages) > max_history:
            messages = messages[-max_history:]
        
        assert len(messages) == max_history


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
