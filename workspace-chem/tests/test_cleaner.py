"""
数据清洗模块测试
测试目标：验证爬取完整性、数据清洗效果
"""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from cleaner import DataCleaner


class TestDataCleaner:
    """数据清洗器测试类"""

    @pytest.fixture
    def cleaner(self):
        """创建清洗器实例"""
        return DataCleaner()

    # ===== HTML清理测试 =====
    
    def test_clean_html_basic(self, cleaner):
        """测试基本HTML标签清理"""
        html = "<p>Hello World</p>"
        result = cleaner.clean_html(html)
        assert result == "Hello World"

    def test_clean_html_nested_tags(self, cleaner):
        """测试嵌套HTML标签清理"""
        html = "<div><p><span>嵌套内容</span></p></div>"
        result = cleaner.clean_html(html)
        assert result == "嵌套内容"

    def test_clean_html_script_and_style(self, cleaner):
        """测试移除script和style标签"""
        html = "<script>alert('xss')</script><style>.red{color:red}</style><p>正文</p>"
        result = cleaner.clean_html(html)
        assert "script" not in result.lower()
        assert "style" not in result.lower()
        assert "正文" in result

    def test_clean_html_empty(self, cleaner):
        """测试空内容"""
        assert cleaner.clean_html("") == ""
        assert cleaner.clean_html(None) == ""

    # ===== 广告识别测试 =====
    
    def test_is_ad_content_ad_keyword(self, cleaner):
        """测试广告关键词识别"""
        assert cleaner.is_ad_content("这是广告推广") == True
        assert cleaner.is_ad_content("赞助商内容") == True
        assert cleaner.is_ad_content("招聘信息") == True

    def test_is_ad_content_wechat(self, cleaner):
        """测试微信/QQ识别"""
        assert cleaner.is_ad_content("微信: wx123456") == True
        assert cleaner.is_ad_content("扫码添加微信") == True
        assert cleaner.is_ad_content("qq123456789") == True  # 小写qq开头

    def test_is_ad_content_url(self, cleaner):
        """测试URL识别"""
        assert cleaner.is_ad_content("点击查看 http://example.com") == True
        assert cleaner.is_ad_content("访问 www.test.com") == True

    def test_is_ad_content_normal(self, cleaner):
        """测试正常内容不被识别为广告"""
        assert cleaner.is_ad_content("分子动力学模拟") == False
        assert cleaner.is_ad_content("量子化学计算方法") == False

    def test_is_ad_content_empty(self, cleaner):
        """测试空内容"""
        assert cleaner.is_ad_content("") == False
        assert cleaner.is_ad_content(None) == False

    # ===== 广告内容移除测试 =====
    
    def test_remove_ad_content_lines(self, cleaner):
        """测试移除广告行"""
        text = "第一行\n广告推广\n第二行\n微信: wx123\n第三行"
        result = cleaner.remove_ad_content(text)
        assert "广告推广" not in result
        assert "微信: wx123" not in result
        assert "第一行" in result
        assert "第二行" in result
        assert "第三行" in result

    # ===== 完整清洗流程测试 =====
    
    def test_clean_full_pipeline(self, cleaner, sample_dirty_text):
        """测试完整清洗流程"""
        result = cleaner.clean(sample_dirty_text)
        # 验证HTML标签被移除
        assert "<" not in result
        assert ">" not in result
        # 验证广告内容被移除
        assert "广告" not in result
        assert "微信" not in result

    def test_clean_length_limit(self, cleaner):
        """测试长度限制"""
        long_text = "a" * 6000
        result = cleaner.clean(long_text)
        assert len(result) <= 5003  # 5000 + "..."

    def test_clean_empty_input(self, cleaner):
        """测试空输入"""
        assert cleaner.clean("") == ""
        assert cleaner.clean(None) == ""

    # ===== 批量清洗测试 =====
    
    def test_batch_clean_valid(self, cleaner, sample_dirty_items):
        """测试批量清洗有效数据"""
        result = cleaner.batch_clean(sample_dirty_items)
        # 验证返回的是列表
        assert isinstance(result, list)
        # 验证空内容被过滤
        for item in result:
            assert item['title'] or item['content']

    def test_batch_clean_output_format(self, cleaner, sample_dirty_items):
        """测试批量清洗输出格式"""
        result = cleaner.batch_clean(sample_dirty_items)
        if result:
            item = result[0]
            assert 'title' in item
            assert 'content' in item
            assert 'author' in item
            assert 'url' in item
            assert 'post_time' in item

    # ===== 边界条件测试 =====
    
    def test_clean_special_characters(self, cleaner):
        """测试特殊字符处理"""
        text = "<p>化学式: H₂O &amp; CO₂</p>"
        result = cleaner.clean(text)
        assert "H₂O" in result
        assert "CO₂" in result

    def test_clean_chinese_content(self, cleaner):
        """测试中文内容处理"""
        text = "<div>计算化学是化学与计算机科学的交叉学科</div>"
        result = cleaner.clean(text)
        assert "计算化学" in result
        assert "交叉学科" in result


class TestCleanerEdgeCases:
    """边界条件测试"""

    @pytest.fixture
    def cleaner(self):
        return DataCleaner()

    def test_malformed_html(self, cleaner):
        """测试畸形HTML"""
        text = "<p>未闭合的标签<div>嵌套错误"
        result = cleaner.clean_html(text)
        # 应该不抛出异常
        assert result is not None

    def test_only_html_tags(self, cleaner):
        """测试只有HTML标签"""
        text = "<div><span><p></p></span></div>"
        result = cleaner.clean(text)
        assert result == ""

    def test_unicode_content(self, cleaner):
        """测试Unicode内容"""
        text = "<p>化学元素: 🔬⚗️🧪</p>"
        result = cleaner.clean(text)
        assert "🔬" in result


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
