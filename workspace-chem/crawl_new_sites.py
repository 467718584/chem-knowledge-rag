#!/usr/bin/env python3
"""爬取化学计算相关网站"""
import requests
from bs4 import BeautifulSoup
import json
import time
import re
import os

OUTPUT_DIR = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts"

SITES = [
    {
        "name": "turbomole",
        "url": "https://www.turbomole.org/",
        "blog": True
    },
    {
        "name": "molecularsciences", 
        "url": "https://www.mdpi.com/journal/molecules",
        "blog": False
    }
]

def crawl_turbomole():
    """爬取turbomole.org"""
    articles = []
    base_url = "https://www.turbomole.org"
    
    print("爬取 turbomole.org ...")
    
    # 尝试获取博客文章列表
    try:
        resp = requests.get(base_url + "/blog/", timeout=15)
        if resp.status_code != 200:
            # 尝试主页
            resp = requests.get(base_url, timeout=15)
            
        soup = BeautifulSoup(resp.text, 'lxml')
        
        # 查找文章链接
        links = soup.find_all('a', href=True)
        article_urls = set()
        
        for link in links:
            href = link.get('href', '')
            # 匹配文章URL
            if '/blog/' in href or '/news/' in href:
                if href.startswith('http'):
                    article_urls.add(href)
                else:
                    article_urls.add(base_url + href)
        
        print(f"  找到 {len(article_urls)} 个文章链接")
        
        # 爬取前5篇文章
        for i, url in enumerate(list(article_urls)[:10]):
            try:
                print(f"  爬取 {i+1}/10: {url}")
                resp = requests.get(url, timeout=15)
                soup = BeautifulSoup(resp.text, 'lxml')
                
                # 标题
                title = ""
                h1 = soup.find('h1')
                if h1:
                    title = h1.get_text(strip=True)
                    
                # 内容
                content = ""
                article_elem = soup.find('article') or soup.find('div', class_=re.compile('content'))
                if article_elem:
                    content = article_elem.get_text(separator='\n', strip=True)
                
                if title and content:
                    articles.append({
                        'title': title[:200],
                        'url': url,
                        'content': content[:8000],
                        'source': 'turbomole.org'
                    })
                    
                time.sleep(1)
                
            except Exception as e:
                print(f"    Error: {e}")
                continue
                
    except Exception as e:
        print(f"  Error: {e}")
    
    return articles

def crawl_chem_sites():
    """爬取多个化学网站"""
    all_articles = []
    
    # 1. 爬取turbomole
    turbomole_arts = crawl_turbomole()
    all_articles.extend(turbomole_arts)
    
    # 保存
    if all_articles:
        output_file = os.path.join(OUTPUT_DIR, "new_sites.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_articles, f, ensure_ascii=False, indent=2)
        print(f"\n已保存 {len(all_articles)} 篇文章到: {output_file}")
    else:
        print("\n未获取到任何文章")

if __name__ == "__main__":
    crawl_chem_sites()
