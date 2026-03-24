#!/usr/bin/env python3
"""爬取更多化学计算相关网站"""
import requests
from bs4 import BeautifulSoup
import json
import time
import re
import os

OUTPUT_DIR = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts"

def crawl_ccer():
    """爬取计算化学网/ccer"""
    articles = []
    
    print("爬取 ccer.io ...")
    
    urls_to_try = [
        "https://ccer.io",
        "https://www.xemistry.com",  # 另一个化学软件
    ]
    
    for base_url in urls_to_try:
        try:
            print(f"  尝试: {base_url}")
            resp = requests.get(base_url, timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, 'lxml')
                
                # 查找文章
                links = soup.find_all('a', href=True)
                article_urls = set()
                
                for link in links[:20]:
                    href = link.get('href', '')
                    if href and not href.startswith('#') and not href.startswith('javascript'):
                        if href.startswith('http'):
                            article_urls.add(href)
                        else:
                            article_urls.add(base_url + href)
                
                print(f"    找到 {len(article_urls)} 个链接")
                
        except Exception as e:
            print(f"    Error: {e}")
    
    return articles

def crawl_github():
    """爬取GitHub上的化学计算相关项目"""
    articles = []
    
    print("爬取 GitHub 化学计算项目 ...")
    
    # 使用GitHub API搜索
    try:
        url = "https://api.github.com/search/repositories?q=computational+chemistry&sort=updated&per_page=10"
        resp = requests.get(url, timeout=15, headers={'User-Agent': 'Mozilla/5.0'})
        
        if resp.status_code == 200:
            data = resp.json()
            print(f"  找到 {data.get('total_count', 0)} 个仓库")
            
            for item in data.get('items', [])[:5]:
                articles.append({
                    'title': f"GitHub项目: {item.get('full_name')}",
                    'url': item.get('html_url'),
                    'content': f"项目: {item.get('full_name')}\n描述: {item.get('description')}\n语言: {item.get('language')}\n星标: {item.get('stargazers_count')}",
                    'source': 'github.com'
                })
                print(f"    - {item.get('full_name')}")
                
    except Exception as e:
        print(f"  Error: {e}")
    
    return articles

def crawl_wiki():
    """爬取维基百科化学计算相关内容"""
    articles = []
    
    print("爬取维基百科化学计算条目 ...")
    
    topics = [
        "Computational chemistry",
        "Quantum chemistry",
        "Molecular modeling",
        "Density functional theory",
        "Molecular dynamics"
    ]
    
    for topic in topics:
        try:
            url = f"https://en.wikipedia.org/wiki/{topic.replace(' ', '_')}"
            resp = requests.get(url, timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
            
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, 'lxml')
                
                # 获取内容
                content_elem = soup.find('div', id='mw-content-text')
                if content_elem:
                    # 获取段落文本
                    paragraphs = content_elem.find_all('p')
                    content = '\n'.join([p.get_text(strip=True) for p in paragraphs[:5]])
                    
                    # 标题
                    title = soup.find('h1', id='firstHeading')
                    title_text = title.get_text(strip=True) if title else topic
                    
                    if len(content) > 100:
                        articles.append({
                            'title': title_text,
                            'url': url,
                            'content': content[:5000],
                            'source': 'wikipedia.org'
                        })
                        print(f"  - {topic}")
            
            time.sleep(1)
            
        except Exception as e:
            print(f"  Error: {topic}: {e}")
    
    return articles

def main():
    all_articles = []
    
    # 爬取各网站
    all_articles.extend(crawl_wiki())
    time.sleep(2)
    all_articles.extend(crawl_github())
    
    # 保存
    if all_articles:
        output_file = os.path.join(OUTPUT_DIR, "wiki_github.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_articles, f, ensure_ascii=False, indent=2)
        print(f"\n共获取 {len(all_articles)} 篇文章，已保存到: {output_file}")
    else:
        print("\n未获取到任何文章")

if __name__ == "__main__":
    main()
