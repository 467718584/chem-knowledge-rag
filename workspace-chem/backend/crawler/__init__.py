"""
Keinsci论坛爬虫 - bbs.keinsci.com 帖子爬取
"""
import re
import json
import time
import logging
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse, parse_qs
import requests
from bs4 import BeautifulSoup
import warnings

# 禁用不安全的请求警告
warnings.filterwarnings('ignore', message='Unverified HTTPS request')

logger = logging.getLogger(__name__)


class KeinsciCrawler:
    """Keinsci论坛爬虫"""
    
    BASE_URL = "http://bbs.keinsci.com/"
    FORUM_URL = "http://bbs.keinsci.com/forum.php"
    
    # 已知的版块列表（从HTML分析得到）
    KNOWN_FORUMS = [
        {'name': '培训班相关 (Workshop)', 'url': 'http://bbs.keinsci.com/forum-43-1.html', 'threads': 235, 'posts': 2523},
        {'name': '量子化学 (Quantum Chemistry)', 'url': 'http://bbs.keinsci.com/forum-103-1.html', 'threads': 19002, 'posts': 156339},
        {'name': '波函数分析与Multiwfn', 'url': 'http://bbs.keinsci.com/forum-112-1.html', 'threads': 4267, 'posts': 25380},
        {'name': '分子模拟 (Molecular Modeling)', 'url': 'http://bbs.keinsci.com/forum-104-1.html', 'threads': 13563, 'posts': 69724},
        {'name': '第一性原理 (First-principles)', 'url': 'http://bbs.keinsci.com/forum-105-1.html', 'threads': 6553, 'posts': 41706},
        {'name': '综合科技讨论', 'url': 'http://bbs.keinsci.com/forum-106-1.html', 'threads': 1424, 'posts': 7173},
        {'name': '公社大厅 (Commune Hall)', 'url': 'http://bbs.keinsci.com/forum-102-1.html', 'threads': 99, 'posts': 1033},
    ]
    
    def __init__(
        self, 
        delay: float = 1.5,
        timeout: int = 30,
        max_retries: int = 5
    ):
        """
        初始化爬虫
        
        Args:
            delay: 请求间隔(秒)
            timeout: 请求超时(秒)
            max_retries: 最大重试次数
        """
        self.delay = delay
        self.timeout = timeout
        self.max_retries = max_retries
        
        # 会话
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        # 输出目录
        self.output_dir = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts"
        import os
        os.makedirs(self.output_dir, exist_ok=True)
    
    def _request(self, url: str, retries: int = 0) -> Optional[BeautifulSoup]:
        """
        发送请求并解析
        
        Args:
            url: 目标URL
            retries: 当前重试次数
            
        Returns:
            BeautifulSoup对象，失败返回None
        """
        try:
            response = self.session.get(url, timeout=self.timeout, verify=False)
            response.encoding = 'gbk'  # Discuz论坛使用GBK编码
            return BeautifulSoup(response.text, 'lxml')
        except Exception as e:
            logger.warning(f"请求失败 ({url}): {e}")
            if retries < self.max_retries:
                wait_time = min(2 ** retries, 10)  # 最多等待10秒
                logger.info(f"等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)
                return self._request(url, retries + 1)
            return None
    
    def get_forum_list(self) -> List[Dict]:
        """
        获取论坛版块列表
        
        Returns:
            版块列表
        """
        # 尝试从网站获取，如果失败则使用已知版块
        soup = self._request(self.FORUM_URL)
        
        if soup:
            forums = []
            # 尝试解析所有包含forum-链接的h2
            all_links = soup.select('h2 a[href*="forum-"], div.fl_h a[href*="forum-"]')
            
            for link in all_links:
                name = link.get_text(strip=True)
                link_href = link.get('href', '')
                
                # 跳过已知的非版块链接
                if 'mod=' in link_href or not link_href:
                    continue
                
                # 检查是否已存在
                if not any(f['url'] == link_href for f in forums):
                    forums.append({
                        'name': name,
                        'url': urljoin(self.BASE_URL, link_href),
                        'threads': 0,
                        'posts': 0,
                    })
            
            if forums:
                return forums
        
        # 使用已知版块列表
        logger.info("使用已知版块列表")
        return self.KNOWN_FORUMS.copy()
    
    def get_thread_list(self, forum_url: str, max_pages: int = 10) -> List[Dict]:
        """
        获取论坛版块中的帖子列表
        
        Args:
            forum_url: 版块URL
            max_pages: 最大页数
            
        Returns:
            帖子列表
        """
        threads = []
        page = 1
        
        while page <= max_pages:
            # 构建分页URL
            if page == 1:
                page_url = forum_url
            else:
                if '?' in forum_url:
                    page_url = f"{forum_url}&page={page}"
                else:
                    page_url = f"{forum_url}?page={page}"
            
            soup = self._request(page_url)
            if not soup:
                break
            
            # 查找帖子列表 - 尝试多种选择器
            thread_list = soup.select('tbody[id^="normalthread_"]')
            if not thread_list:
                # 尝试其他选择器
                thread_list = soup.select('th.new, th.old')
            
            if not thread_list:
                break
            
            for thread in thread_list:
                # 提取标题和链接
                if thread.name == 'th':
                    title_elem = thread.select_one('a.xst')
                else:
                    title_elem = thread.select_one('a.xst')
                
                if not title_elem:
                    continue
                
                title = title_elem.get_text(strip=True)
                link = title_elem.get('href', '')
                
                # 提取作者
                author = "未知"
                parent = thread.parent if thread.name == 'th' else thread
                author_elem = parent.select_one('cite a, td.by a')
                if author_elem:
                    author = author_elem.get_text(strip=True)
                
                # 提取查看数
                views_text = "0"
                views_elem = parent.select_one('td.num em')
                if views_elem:
                    views_text = views_elem.get_text(strip=True)
                
                # 构建完整URL
                full_url = urljoin(self.BASE_URL, link)
                
                threads.append({
                    'title': title,
                    'url': full_url,
                    'author': author,
                    'views': views_text,
                })
            
            logger.info(f"第 {page} 页: 获取 {len(thread_list)} 个帖子")
            
            # 检查是否有下一页
            next_btn = soup.select_one('a.nxt')
            if not next_btn:
                # 检查是否有更多页
                page_links = soup.select('div.pg a')
                has_more = any('page=' in a.get('href', '') for a in page_links)
                if not has_more:
                    break
            
            page += 1
            time.sleep(self.delay)  # 礼貌爬取
        
        return threads
    
    def get_thread_content(self, thread_url: str) -> Dict:
        """
        获取帖子详细内容
        
        Args:
            thread_url: 帖子URL
            
        Returns:
            帖子详情字典
        """
        soup = self._request(thread_url)
        if not soup:
            return None
        
        # 获取标题
        title_elem = soup.select_one('h1.ts span')
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        # 获取帖子内容
        posts = []
        post_list = soup.select('div[id^="post_"]')
        
        for post in post_list:
            # 作者信息
            author_elem = post.select_one('div.authi a.xw1')
            author = author_elem.get_text(strip=True) if author_elem else "未知"
            
            # 发帖时间
            time_elem = post.select_one('div.authi em')
            post_time = time_elem.get_text(strip=True) if time_elem else ""
            
            # 楼层内容
            content_elem = post.select_one('td.t_f')
            content = ""
            if content_elem:
                # 获取纯文本内容
                content = content_elem.get_text(separator=' ', strip=True)
                # 移除表情等
                content = re.sub(r'\[.*?\]', '', content)
                content = content.strip()
            
            if content:
                posts.append({
                    'author': author,
                    'time': post_time,
                    'content': content,
                })
        
        return {
            'title': title,
            'url': thread_url,
            'posts': posts,
        }
    
    def crawl_forum(self, forum_url: str, max_pages: int = 10, max_threads: int = 50) -> List[Dict]:
        """
        爬取整个论坛版块
        
        Args:
            forum_url: 版块URL
            max_pages: 最大爬取页数
            max_threads: 最大爬取帖子数
            
        Returns:
            所有帖子详情
        """
        # 获取帖子列表
        thread_list = self.get_thread_list(forum_url, max_pages)
        
        if max_threads:
            thread_list = thread_list[:max_threads]
        
        logger.info(f"开始爬取 {len(thread_list)} 个帖子...")
        
        all_posts = []
        for i, thread in enumerate(thread_list):
            logger.info(f"爬取帖子 [{i+1}/{len(thread_list)}]: {thread['title'][:30]}...")
            
            detail = self.get_thread_content(thread['url'])
            if detail and detail['posts']:
                # 合并标题到第一个帖子
                detail['posts'][0]['title'] = detail['title']
                detail['posts'][0]['thread_url'] = detail['url']
                all_posts.extend(detail['posts'])
            else:
                # 如果没有获取到内容，也保存基本信息
                all_posts.append({
                    'title': thread['title'],
                    'thread_url': thread['url'],
                    'author': thread['author'],
                    'content': '',
                    'time': '',
                })
            
            time.sleep(self.delay)
        
        return all_posts
    
    def crawl_all(self, max_pages: int = 3, max_threads_per_forum: int = 20) -> List[Dict]:
        """
        爬取全站数据
        
        Args:
            max_pages: 每个版块最大页数
            max_threads_per_forum: 每个版块最大帖子数
            
        Returns:
            所有帖子列表
        """
        # 获取版块列表
        forums = self.get_forum_list()
        
        logger.info(f"开始爬取 {len(forums)} 个版块...")
        
        all_posts = []
        for forum in forums:
            logger.info(f"爬取版块: {forum['name']}")
            
            posts = self.crawl_forum(
                forum['url'], 
                max_pages=max_pages,
                max_threads=max_threads_per_forum
            )
            
            # 添加版块信息
            for post in posts:
                post['forum'] = forum['name']
            
            all_posts.extend(posts)
            
            logger.info(f"版块 {forum['name']} 爬取完成，获取 {len(posts)} 条帖子")
            time.sleep(self.delay)
        
        logger.info(f"全站爬取完成，总共获取 {len(all_posts)} 条帖子")
        return all_posts
    
    def save_posts(self, posts: List[Dict], filename: str = "posts.json"):
        """
        保存帖子到文件
        
        Args:
            posts: 帖子列表
            filename: 文件名
        """
        filepath = f"{self.output_dir}/{filename}"
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(posts, f, ensure_ascii=False, indent=2)
        logger.info(f"已保存 {len(posts)} 条帖子到 {filepath}")


# 兼容旧接口
class Crawler(KeinsciCrawler):
    """兼容旧接口"""
    pass


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    
    crawler = KeinsciCrawler(delay=1.0)
    
    # 测试获取帖子列表
    forum_url = 'http://bbs.keinsci.com/forum-103-1.html'
    threads = crawler.get_thread_list(forum_url, max_pages=2)
    print(f"\\n获取到 {len(threads)} 个帖子:")
    for t in threads[:5]:
        print(f"  - {t['title'][:40]}")
