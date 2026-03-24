#!/usr/bin/env python3
"""批量爬取sobereva.com文章"""
import requests
from bs4 import BeautifulSoup
import json
import time
import os

TARGET_URL = "http://sobereva.com"
OUTPUT_FILE = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts/sobereva_data.json"

def extract_articles_from_page(html):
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
    try:
        resp = requests.get(url, timeout=15)
        soup = BeautifulSoup(resp.text, 'lxml')
        title_elem = soup.find('h2', class_='post-title')
        title = title_elem.get_text(strip=True) if title_elem else ""
        content_elem = soup.find('div', class_='post-content')
        content = ""
        if content_elem:
            paras = content_elem.find_all('p')
            content = '\n'.join([p.get_text(strip=True) for p in paras])
        return {'title': title, 'url': url, 'content': content[:3000]}
    except:
        return None

print("获取更多文章...")
all_articles = []

for page in range(1, 51):
    try:
        url = f"{TARGET_URL}/page/{page}"
        resp = requests.get(url, timeout=15)
        articles = extract_articles_from_page(resp.text)
        print(f"Page {page}: {len(articles)} articles")
        all_articles.extend(articles)
        time.sleep(1)
    except Exception as e:
        print(f"Page {page} failed: {e}")

# 去重
seen = set()
unique = []
for a in all_articles:
    if a['url'] not in seen:
        seen.add(a['url'])
        unique.append(a)

print(f"Total: {len(unique)} articles")

# 爬取内容
articles_data = []
for i, a in enumerate(unique):
    print(f"[{i+1}/{len(unique)}] {a['title'][:30]}...")
    content = get_article_content(a['url'])
    if content and content.get('content'):
        articles_data.append(content)
    time.sleep(1)

# 保存
with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
    json.dump(articles_data, f, ensure_ascii=False, indent=2)

print(f"Done! {len(articles_data)} articles with content")
