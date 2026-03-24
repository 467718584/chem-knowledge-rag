#!/usr/bin/env python3
"""快速批量爬取sobereva.com"""
import requests
from bs4 import BeautifulSoup
import json
import time
import re

TARGET_URL = "http://sobereva.com"

def get_article_id(url):
    """从URL提取文章ID"""
    try:
        return int(url.split('/')[-1])
    except:
        return None

def crawl_article(url):
    try:
        resp = requests.get(url, timeout=10)
        soup = BeautifulSoup(resp.text, 'lxml')
        
        title_elem = soup.find('h2', class_='post-title')
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        content_elem = soup.find('div', class_='post-content')
        content = content_elem.get_text(separator='\n', strip=True) if content_elem else ""
        
        return {'title': title, 'url': url, 'content': content[:5000], 'source': 'sobereva.com'}
    except:
        return None

# 获取文章ID列表 (1-800)
print("获取文章ID...")
article_ids = list(range(1, 800))

# 批量爬取
print("爬取文章内容...")
articles = []
failed = 0

for i, aid in enumerate(article_ids):
    url = f"{TARGET_URL}/{aid}"
    
    if (i + 1) % 50 == 0:
        print(f"  进度: {i+1}/{len(article_ids)}, 成功: {len(articles)}, 失败: {failed}")
    
    article = crawl_article(url)
    if article and article.get('content') and len(article['content']) > 200:
        articles.append(article)
    else:
        failed += 1
    
    time.sleep(0.5)

print(f"\n完成! 成功: {len(articles)}, 失败: {failed}")

# 保存
with open('/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts/sobereva_full.json', 'w') as f:
    json.dump(articles, f, ensure_ascii=False, indent=2)

print(f"已保存到: /home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts/sobereva_full.json")
