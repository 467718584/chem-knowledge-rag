"""
数据清洗模块 - 处理HTML标签和广告内容
"""
import re
from typing import List, Dict


class DataCleaner:
    """数据清洗器"""
    
    # 广告关键词模式
    AD_KEYWORDS = [
        r'广告', r'推广', r'赞助', r'招聘', r'求职', r'兼职',
        r'vx\d+', r'微信', r'qq\d+', r'扫码', r'免费领',
        r'点击查看', r'了解更多', r'http[s]?://', r'www\.',
        r'QQ[：:\s]\d+',  # 添加QQ匹配
    ]
    
    # 需要移除的HTML标签
    HTML_TAGS = re.compile(r'<[^>]+>')
    
    # 多余空白字符
    WHITESPACE = re.compile(r'\s+')
    
    def __init__(self):
        self.ad_pattern = re.compile('|'.join(self.AD_KEYWORDS), re.IGNORECASE)
    
    def clean_html(self, text: str) -> str:
        """移除HTML标签"""
        if not text:
            return ""
        text = self.HTML_TAGS.sub('', text)
        text = self.WHITESPACE.sub(' ', text)
        return text.strip()
    
    def is_ad_content(self, text: str) -> bool:
        """判断是否为广告内容"""
        if not text:
            return False
        return bool(self.ad_pattern.search(text))
    
    def remove_ad_content(self, text: str) -> str:
        """移除广告内容"""
        if not text:
            return ""
        # 移除包含广告的行
        lines = text.split('\n')
        cleaned_lines = [line for line in lines if not self.is_ad_content(line)]
        return '\n'.join(cleaned_lines)
    
    def clean(self, text: str) -> str:
        """完整清洗流程"""
        if not text:
            return ""
        # 1. 移除HTML标签
        text = self.clean_html(text)
        # 2. 移除广告内容
        text = self.remove_ad_content(text)
        # 3. 去除首尾空白
        text = text.strip()
        # 4. 限制长度
        if len(text) > 5000:
            text = text[:5000] + "..."
        return text
    
    def batch_clean(self, items: List[Dict]) -> List[Dict]:
        """批量清洗"""
        cleaned = []
        for item in items:
            cleaned_item = {
                'title': self.clean(item.get('title', '')),
                'content': self.clean(item.get('content', '')),
                'author': item.get('author', ''),
                'url': item.get('url', ''),
                'post_time': item.get('post_time', ''),
            }
            # 只保留有效内容
            if cleaned_item['title'] or cleaned_item['content']:
                cleaned.append(cleaned_item)
        return cleaned


if __name__ == '__main__':
    cleaner = DataCleaner()
    test_html = "<p>这是测试<b>内容</b></p>"
    print(cleaner.clean_html(test_html))
