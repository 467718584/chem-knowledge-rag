#!/usr/bin/env python3
"""
思想家公社(sobereva.com)爬虫 - 量化化学内容
"""
import requests
from bs4 import BeautifulSoup
import json
import time
import os
from datetime import datetime

# 配置
TARGET_URL = "http://sobereva.com"
OUTPUT_FILE = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts/sobereva_data.json"
DELAY = 2  # 请求间隔（秒）

def get_article_links(max_pages=50):
    """获取所有文章链接"""
    links = []
    
    print(f"获取文章列表 (共{max_pages}页)...")
    
    for page in range(1, max_pages + 1):
        try:
            if page == 1:
                url = f"{TARGET_URL}/"
            else:
                url = f"{TARGET_URL}/page/{page}"
            
            resp = requests.get(url, timeout=30)
            soup = BeautifulSoup(resp.text, 'lxml')
            
            # 查找文章链接
            articles = soup.find_all('a', href=True)
            page_links = []
            for a in articles:
                href = a.get('href', '')
                if f"{TARGET_URL}/" in href and href.replace(f"{TARGET_URL}/", "").isdigit():
                    page_links.append(href)
            
            links.extend(page_links)
            print(f"  第{page}页: {len(page_links)} 篇")
            time.sleep(DELAY)
            
        except Exception as e:
            print(f"  第{page}页失败: {e}")
    
    # 去重
    links = list(set(links))
    print(f"共获取 {len(links)} 篇文章链接")
    return links

def crawl_article(url):
    """爬取单篇文章"""
    try:
        resp = requests.get(url, timeout=30)
        soup = BeautifulSoup(resp.text, 'lxml')
        
        # 提取标题
        title_elem = soup.find('h2', class_='post-title')
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        # 提取内容
        content_elem = soup.find('div', class_='post-content')
        content = content_elem.get_text(strip=True) if content_elem else ""
        
        # 提取日期
        date_elem = soup.find('span', class_='post-date')
        date = date_elem.get_text(strip=True) if date_elem else ""
        
        return {
            "title": title,
            "url": url,
            "content": content[:5000],  # 限制长度
            "date": date,
            "source": "sobereva.com"
        }
        
    except Exception as e:
        print(f"  爬取失败: {e}")
        return None

def main():
    print("=" * 60)
    print("思想家公社(sobereva.com)爬虫")
    print("=" * 60)
    
    # 获取所有文章链接
    links = get_article_links(max_pages=50)
    
    # 爬取文章内容
    print("\n开始爬取文章内容...")
    articles = []
    total = len(links)
    
    for i, url in enumerate(links):
        print(f"  [{i+1}/{total}] {url}")
        
        article = crawl_article(url)
        if article and article['title']:
            articles.append(article)
        
        if (i + 1) % 10 == 0:
            print(f"  [进度: {i+1}/{total}]")
        
        time.sleep(DELAY)
    
    # 保存
    print(f"\n共爬取 {len(articles)} 篇文章")
    
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(articles, f, ensure_ascii=False, indent=2)
    
    print(f"数据已保存到: {OUTPUT_FILE}")
    
    # 统计
    print("\n文章示例:")
    for a in articles[:3]:
        print(f"  - {a['title'][:50]}...")

if __name__ == "__main__":
    main()
