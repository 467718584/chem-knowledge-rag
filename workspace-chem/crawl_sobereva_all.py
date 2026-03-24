#!/usr/bin/env python3
"""完整爬取sobereva.com所有文章"""
import requests
from bs4 import BeautifulSoup
import json
import time
import re

TARGET_URL = "http://sobereva.com"
OUTPUT_FILE = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts/sobereva_full.json"

def get_all_article_urls():
    """获取所有文章URL"""
    all_urls = []
    
    print("获取文章列表...")
    # 先获取所有页面的URL
    for page in range(1, 101):  # 最多100页
        try:
            if page == 1:
                url = TARGET_URL + "/"
            else:
                url = f"{TARGET_URL}/page/{page}"
            
            resp = requests.get(url, timeout=15)
            if resp.status_code != 200:
                break
                
            # 提取文章ID
            pattern = r'href="(http://sobereva\.com/(\d+))"'
            matches = re.findall(pattern, resp.text)
            
            for match in matches:
                article_url, article_id = match
                if article_id.isdigit() and int(article_id) < 1000:  # 过滤非文章链接
                    all_urls.append(article_url)
            
            print(f"  Page {page}: {len(matches)} links")
            
            if len(matches) == 0:
                break
                
            time.sleep(1)
            
        except Exception as e:
            print(f"  Page {page} error: {e}")
            break
    
    # 去重
    all_urls = list(set(all_urls))
    print(f"共获取 {len(all_urls)} 个文章URL")
    return all_urls

def crawl_article(url):
    """爬取单篇文章"""
    try:
        resp = requests.get(url, timeout=20)
        soup = BeautifulSoup(resp.text, 'lxml')
        
        # 标题
        title_elem = soup.find('h2', class_='post-title')
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        # 内容
        content_elem = soup.find('div', class_='post-content')
        content = ""
        if content_elem:
            # 获取所有文本内容
            content = content_elem.get_text(separator='\n', strip=True)
        
        return {
            'title': title,
            'url': url,
            'content': content[:8000],  # 限制长度
            'source': 'sobereva.com'
        }
    except Exception as e:
        return None

def main():
    print("=" * 60)
    print("完整爬取 sobereva.com")
    print("=" * 60)
    
    # 获取所有URL
    urls = get_all_article_urls()
    
    if not urls:
        print("未获取到任何文章URL")
        return
    
    # 爬取文章内容
    print("\n开始爬取文章内容...")
    articles = []
    total = len(urls)
    
    for i, url in enumerate(urls):
        if (i + 1) % 10 == 0:
            print(f"  进度: {i+1}/{total}")
        
        article = crawl_article(url)
        if article and article.get('content') and len(article.get('content', '')) > 100:
            articles.append(article)
        
        time.sleep(1)  # 控制频率
    
    # 保存
    print(f"\n共爬取 {len(articles)} 篇有内容的文章")
    
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(articles, f, ensure_ascii=False, indent=2)
    
    print(f"已保存到: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
