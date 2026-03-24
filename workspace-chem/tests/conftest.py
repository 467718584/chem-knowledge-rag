"""
测试配置和共享fixtures
"""
import pytest
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))


@pytest.fixture
def sample_html_content():
    """示例HTML内容"""
    return """
    <html>
    <head><title>测试页面</title></head>
    <body>
        <h1>计算化学文章</h1>
        <p>本文介绍<b>分子动力学</b>模拟方法</p>
        <script>alert('广告')</script>
        <div class="ad">这是广告内容</div>
    </body>
    </html>
    """


@pytest.fixture
def sample_dirty_text():
    """包含广告和特殊字符的脏文本"""
    return """
    <p>欢迎访问我们的网站！</p>
    <div class="advertisement">广告推广：限时优惠</div>
    <p>以下是正文内容：计算化学是化学的一个分支...</p>
    <a href="http://example.com">了解更多</a>
    <div>微信: wx123456</div>
    """


@pytest.fixture
def sample_cleaned_data():
    """清洗后的示例数据"""
    return {
        'title': '分子动力学模拟简介',
        'content': '分子动力学是一种计算化学方法，用于模拟原子和分子的物理运动。',
        'author': '张三',
        'url': 'https://example.com/article/123',
        'post_time': '2024-01-15'
    }


@pytest.fixture
def sample_dirty_items():
    """批量脏数据"""
    return [
        {
            'title': '<h1>量子化学基础</h1>',
            'content': '<p>量子化学是<span style="color:red">重要</span>的学科</p><div class="ad">广告</div>',
            'author': '李四',
            'url': 'https://example.com/1',
            'post_time': '2024-01-10'
        },
        {
            'title': '计算方法',
            'content': '<script>alert(1)</script><p>本文介绍DFT方法</p>',
            'author': '',
            'url': 'https://example.com/2',
            'post_time': ''
        },
        {
            'title': '',
            'content': '',
            'author': '王五',
            'url': 'https://example.com/3',
            'post_time': '2024-01-12'
        }
    ]


@pytest.fixture
def sample_query():
    """测试查询"""
    return "分子动力学模拟的原理是什么？"


@pytest.fixture
def sample_documents():
    """示例文档列表（用于向量化和检索测试）"""
    return [
        {
            'id': 'doc1',
            'title': '分子动力学模拟简介',
            'content': '分子动力学（Molecular Dynamics, MD）是一种通过数值求解牛顿运动方程来模拟分子系统时间演化的计算方法。'
        },
        {
            'id': 'doc2',
            'title': '量子化学基础',
            'content': '量子化学是应用量子力学原理研究化学现象的学科，主要研究分子的电子结构、键合方式等。'
        },
        {
            'id': 'doc3',
            'title': 'DFT计算方法',
            'content': '密度泛函理论（DFT）是一种计算电子结构的量子力学方法，在材料科学和化学领域广泛应用。'
        },
        {
            'id': 'doc4',
            'title': '蒙特卡罗方法',
            'content': '蒙特卡罗方法是一种基于随机抽样的计算方法，常用于统计力学和分子模拟领域。'
        },
        {
            'id': 'doc5',
            'title': '分子对接技术',
            'content': '分子对接是预测小分子与蛋白质结合模式的技术，在药物设计中非常重要。'
        }
    ]


@pytest.fixture
def sample_rag_context():
    """RAG测试用的上下文"""
    return [
        {
            'id': 'doc1',
            'title': '分子动力学原理',
            'content': '分子动力学模拟通过求解牛顿运动方程来跟踪原子和分子的运动轨迹。',
            'score': 0.95
        },
        {
            'id': 'doc2',
            'title': '能量最小化',
            'content': '能量最小化是优化分子结构的过程，常用方法包括最速下降法和共轭梯度法。',
            'score': 0.85
        }
    ]
