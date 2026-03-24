#!/usr/bin/env python3
"""
思想家公社(sobereva.com)爬虫 - 简化版
"""
import requests
from bs4 import BeautifulSoup
import json
import time
import os

TARGET_URL = "http://sobereva.com"
OUTPUT_FILE = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts/sobereva_data.json"

def get_page_urls():
    """获取前20页的文章URL"""
    urls = []
    
    # 首页
    urls.append(f"{TARGET_URL}/")
    
    # 分页
    for i in range(2, 21):
        urls.append(f"{TARGET_URL}/page/{i}")
    
    return urls

def extract_articles_from_page(html):
    """从页面提取文章链接"""
    soup = BeautifulSoup(html, 'lxml')
    articles = soup.find_all('article')
    
    results = []
    for art in articles:
        link = art.find('a', href=True)
        if link:
            href = link.get('href', '')
            title = link.get_text(strip=True)
            if href.startswith('http://sobereva.com/') and href.split('/')[-1].isdigit():
                results.append({'title': title, 'url': href})
    
    return results

def get_article_content(url):
    """获取单篇文章内容"""
    try:
        resp = requests.get(url, timeout=15)
        soup = BeautifulSoup(resp.text, 'lxml')
        
        # 标题
        title_elem = soup.find('h2', class_='post-title')
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        # 内容
        content_elem = soup.find('div', class_='post-content')
        content = ""
        if content_elem:
            # 获取所有段落
            paras = content_elem.find_all('p')
            content = '\n'.join([p.get_text(strip=True) for p in paras])
        
        return {'title': title, 'url': url, 'content': content[:3000]}
    except Exception as e:
        return None

print("=" * 60)
print("思想家公社爬虫 - 简化版")
print("=" * 60)

# 获取所有文章URL
print("\n[1] 获取文章列表...")
page_urls = get_page_urls()
all_article_urls = []

for pu in page_urls:
    try:
        print(f"  访问: {pu}")
        resp = requests.get(pu, timeout=15)
        articles = extract_articles_from_page(resp.text)
        all_article_urls.extend(articles)
        print(f"    获取 {len(articles)} 篇")
        time.sleep(1)
    except Exception as e:
        print(f"    失败: {e}")

# 去重
seen = set()
unique = []
for a in all_article_urls:
    if a['url'] not in seen:
        seen.add(a['url'])
        unique.append(a)

print(f"\n共 {len(unique)} 篇文章")

# 爬取内容
print("\n[2] 爬取文章内容...")
articles_data = []

for i, a in enumerate(unique[:30]):  # 先爬30篇测试
    print(f"  [{i+1}/{min(30, len(unique))}] {a['title'][:30]}...")
    content = get_article_content(a['url'])
    if content:
        articles_data.append(content)
    time.sleep(1)

# 保存
with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
    json.dump(articles_data, f, ensure_ascii=False, indent=2)

print(f"\n完成! 共 {len(articles_data)} 篇")
print(f"保存到: {OUTPUT_FILE}")
