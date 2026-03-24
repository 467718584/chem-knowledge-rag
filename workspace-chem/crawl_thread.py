#!/usr/bin/env python3
"""极简快速爬虫 - 多线程版"""
import requests
from bs4 import BeautifulSoup
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

TARGET_URL = "http://sobereva.com"
OUTPUT_FILE = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts/sobereva_all.json"

def crawl_one(article_id):
    """爬取单篇文章"""
    url = f"{TARGET_URL}/{article_id}"
    try:
        resp = requests.get(url, timeout=5)
        if resp.status_code != 200:
            return None
            
        soup = BeautifulSoup(resp.text, 'lxml')
        
        title_elem = soup.find('h2', class_='post-title')
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        content_elem = soup.find('div', class_='post-content')
        content = content_elem.get_text(separator='\n', strip=True) if content_elem else ""
        
        if content and len(content) > 200:
            return {'title': title, 'url': url, 'content': content[:5000], 'source': 'sobereva.com'}
    except:
        pass
    return None

print("多线程爬取 sobereva.com ...")

# 文章ID范围 1-800
article_ids = list(range(1, 800))

articles = []
with ThreadPoolExecutor(max_workers=20) as executor:
    futures = {executor.submit(crawl_one, aid): aid for aid in article_ids}
    
    completed = 0
    for future in as_completed(futures):
        completed += 1
        if completed % 100 == 0:
            print(f"  进度: {completed}/{len(article_ids)}, 成功: {len(articles)}")
        
        result = future.result()
        if result:
            articles.append(result)

# 去重
seen = set()
unique = []
for a in articles:
    if a['url'] not in seen:
        seen.add(a['url'])
        unique.append(a)

print(f"\n完成! 成功爬取 {len(unique)} 篇文章")

# 保存
with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
    json.dump(unique, f, ensure_ascii=False, indent=2)

print(f"已保存到: {OUTPUT_FILE}")
