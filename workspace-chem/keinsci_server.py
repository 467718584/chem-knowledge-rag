#!/usr/bin/env python3
"""
在云服务器上运行此脚本爬取科因网
需要先上传到服务器并安装依赖
"""
import requests
from bs4 import BeautifulSoup
import json
import time
import re
import os
import sys

OUTPUT_FILE = "/tmp/keinsci_articles.json"

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
}

def get_with_cloudflare_bypass(url, session=None):
    """尝试绕过CloudFlare"""
    if session is None:
        session = requests.Session()
    
    # 模拟浏览器行为
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
    })
    
    try:
        resp = session.get(url, timeout=30)
        return resp
    except Exception as e:
        print(f"Error: {e}")
        return None

def crawl_forum_pages():
    """爬取论坛页面"""
    articles = []
    base_url = "http://bbs.keinsci.com"
    
    print("开始扫描论坛...")
    
    # 尝试不同版块
    for fid in range(1, 10):
        for page in range(1, 5):
            url = f"{base_url}/forum.php?mod=forumdisplay&fid={fid}&page={page}"
            print(f"尝试: {url}")
            
            resp = get_with_cloudflare_bypass(url)
            if not resp:
                continue
            
            if '_guard' in resp.text:
                print(f"  被CloudFlare阻挡")
                continue
            
            soup = BeautifulSoup(resp.text, 'lxml')
            links = soup.find_all('a', href=re.compile(r'thread-\d+'))
            
            print(f"  找到 {len(links)} 个帖子链接")
            
            if links:
                # 访问第一个帖子测试
                for link in links[:3]:
                    href = link.get('href', '')
                    if href.startswith('/'):
                        href = base_url + href
                    print(f"  测试帖子: {href}")
                    
                    resp2 = get_with_cloudflare_bypass(href)
                    if resp2 and '_guard' not in resp2.text:
                        soup2 = BeautifulSoup(resp2.text, 'lxml')
                        title = soup2.find('h1')
                        print(f"    标题: {title.get_text() if title else 'N/A'}")
            
            time.sleep(2)
    
    return articles

if __name__ == "__main__":
    articles = crawl_forum_pages()
    print(f"获取到 {len(articles)} 篇文章")
