#!/usr/bin/env python3
"""爬取多个化学计算相关网站"""
import requests
from bs4 import BeautifulSoup
import json
import time
import re
import os
from urllib.parse import urljoin

OUTPUT_DIR = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts"

def crawl_gaussian():
    """爬取gaussian.com"""
    articles = []
    base_url = "https://gaussian.com"
    
    print("爬取 gaussian.com ...")
    
    try:
        # 获取主页
        resp = requests.get(base_url, timeout=15, headers={'User-Agent': 'Mozilla/5.0'})
        soup = BeautifulSoup(resp.text, 'lxml')
        
        # 查找所有链接
        links = soup.find_all('a', href=True)
        article_urls = set()
        
        for link in links:
            href = link.get('href', '')
            if 'gaussian.com' in href and ('/papers/' in href or '/tech/' in href or '/blog/' in href):
                article_urls.add(href)
            elif href.startswith('/') and len(href) > 2:
                article_urls.add(base_url + href)
        
        print(f"  找到 {len(article_urls)} 个链接")
        
        # 爬取前5篇
        for i, url in enumerate(list(article_urls)[:5]):
            try:
                print(f"  爬取 {i+1}/5: {url}")
                resp = requests.get(url, timeout=15, headers={'User-Agent': 'Mozilla/5.0'})
                soup = BeautifulSoup(resp.text, 'lxml')
                
                title = ""
                h1 = soup.find('h1')
                if h1:
                    title = h1.get_text(strip=True)
                    
                content = ""
                main_elem = soup.find('main') or soup.find('article') or soup.find('div', class_=re.compile('content', re.I))
                if main_elem:
                    content = main_elem.get_text(separator='\n', strip=True)
                
                if title and len(content) > 100:
                    articles.append({
                        'title': title[:200],
                        'url': url,
                        'content': content[:8000],
                        'source': 'gaussian.com'
                    })
                    
                time.sleep(1)
                
            except Exception as e:
                print(f"    Error: {e}")
                continue
                
    except Exception as e:
        print(f"  Error: {e}")
    
    return articles

def crawl_mdpi_molecules():
    """爬取MDPI Molecules期刊"""
    articles = []
    base_url = "https://www.mdpi.com"
    
    print("爬取 MDPI Molecules ...")
    
    try:
        # 获取最新文章
        url = "https://www.mdpi.com/1420-3049"
        resp = requests.get(url, timeout=15, headers={'User-Agent': 'Mozilla/5.0'})
        soup = BeautifulSoup(resp.text, 'lxml')
        
        # 查找文章链接
        links = soup.find_all('a', href=re.compile(r'/articles/.*\.html'))
        article_urls = set()
        
        for link in links:
            href = link.get('href', '')
            if href.startswith('http'):
                article_urls.add(href)
            else:
                article_urls.add(base_url + href)
        
        print(f"  找到 {len(article_urls)} 个文章链接")
        
        # 爬取前5篇
        for i, url in enumerate(list(article_urls)[:5]):
            try:
                print(f"  爬取 {i+1}/5: {url[:60]}...")
                resp = requests.get(url, timeout=15, headers={'User-Agent': 'Mozilla/5.0'})
                soup = BeautifulSoup(resp.text, 'lxml')
                
                title = ""
                h1 = soup.find('h1')
                if h1:
                    title = h1.get_text(strip=True)
                    
                content = ""
                abstract = soup.find('div', class_=re.compile('abstract', re.I))
                if abstract:
                    content = abstract.get_text(separator='\n', strip=True)
                
                if title and len(content) > 50:
                    articles.append({
                        'title': title[:200],
                        'url': url,
                        'content': content[:8000],
                        'source': 'mdpi.com/molecules'
                    })
                    
                time.sleep(1)
                
            except Exception as e:
                print(f"    Error: {e}")
                continue
                
    except Exception as e:
        print(f"  Error: {e}")
    
    return articles

def crawl_orsay():
    """爬取ORCA论坛"""
    articles = []
    
    print("爬取 orca-forum.org ...")
    
    try:
        url = "https://orca-forum.org/forum"
        resp = requests.get(url, timeout=15, headers={'User-Agent': 'Mozilla/5.0'})
        soup = BeautifulSoup(resp.text, 'lxml')
        
        # 查找主题链接
        links = soup.find_all('a', href=re.compile(r'/forum/'))
        article_urls = set()
        
        for link in links:
            href = link.get('href', '')
            if href.startswith('http'):
                article_urls.add(href)
            else:
                article_urls.add("https://orca-forum.org" + href)
        
        print(f"  找到 {len(article_urls)} 个链接")
        
    except Exception as e:
        print(f"  Error: {e}")
    
    return articles

def main():
    all_articles = []
    
    # 爬取各网站
    all_articles.extend(crawl_gaussian())
    time.sleep(2)
    all_articles.extend(crawl_mdpi_molecules())
    
    # 保存
    if all_articles:
        output_file = os.path.join(OUTPUT_DIR, "new_sites.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_articles, f, ensure_ascii=False, indent=2)
        print(f"\n共获取 {len(all_articles)} 篇文章，已保存到: {output_file}")
    else:
        print("\n未获取到任何文章")

if __name__ == "__main__":
    main()
