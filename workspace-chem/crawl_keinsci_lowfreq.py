#!/usr/bin/env python3
"""
低频率爬取科因网论坛 bbs.keinsci.com
优先爬取浏览量>1000的帖子
"""
import requests
from bs4 import BeautifulSoup
import json
import time
import re
import os
import random

OUTPUT_DIR = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts"
COOKIES_FILE = os.path.join(OUTPUT_DIR, "keinsci_cookies.json")

# 请求头
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
}

def load_cookies():
    """加载cookies"""
    if os.path.exists(COOKIES_FILE):
        with open(COOKIES_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_cookies(cookies):
    """保存cookies"""
    with open(COOKIES_FILE, 'w') as f:
        json.dump(cookies, f)

def get_page(url, session=None):
    """获取页面，带cookie和重试"""
    if session is None:
        session = requests.Session()
    
    # 加载已有cookie
    saved_cookies = load_cookies()
    session.cookies.update(saved_cookies)
    
    max_retries = 3
    for attempt in range(max_retries):
        try:
            resp = session.get(url, headers=HEADERS, timeout=30)
            
            # 检查是否需要验证
            if '_guard' in resp.text or 'click_html' in resp.text:
                print(f"  ⚠️ 需要人机验证，尝试绕过...")
                time.sleep(5 + random.random() * 5)
                continue
            
            # 保存cookie
            if session.cookies.get_dict():
                save_cookies(session.cookies.get_dict())
            
            return resp
            
        except Exception as e:
            print(f"  ⚠️ 请求失败 (尝试 {attempt+1}/{max_retries}): {e}")
            time.sleep(3)
    
    return None

def get_high_view_threads():
    """获取高浏览量帖子（浏览量>1000）"""
    base_url = "http://bbs.keinsci.com"
    high_view_threads = []
    
    print("📋 扫描高浏览量帖子...")
    
    # 遍历论坛各版块
    for page in range(1, 20):  # 最多20页
        try:
            url = f"{base_url}/forum-{page}.html"
            print(f"  扫描第 {page} 页: {url}")
            
            resp = requests.get(url, headers=HEADERS, timeout=30)
            if resp.status_code != 200:
                break
            
            soup = BeautifulSoup(resp.text, 'lxml')
            
            # 查找帖子列表
            threads = soup.find_all('a', href=re.compile(r'/thread-\d+\.html'))
            
            page_has_valid = False
            for thread in threads:
                href = thread.get('href', '')
                title = thread.get_text(strip=True)
                
                if 'thread-' in href and title:
                    page_has_valid = True
                    # 尝试提取浏览量（需要访问帖子详情页）
            
            if not page_has_valid:
                break
                
            time.sleep(2)  # 频率控制
            
        except Exception as e:
            print(f"  ⚠️ 页面扫描失败: {e}")
            break
    
    return high_view_threads

def get_thread_detail(url):
    """获取帖子详情"""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        if resp.status_code != 200:
            return None
        
        soup = BeautifulSoup(resp.text, 'lxml')
        
        # 标题
        title_elem = soup.find('h1', class_='ts') or soup.find('h1')
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        # 浏览量
        view_count = 0
        view_elem = soup.find('span', id=re.compile('views_'))
        if view_elem:
            try:
                view_count = int(view_elem.get_text(strip=True))
            except:
                pass
        
        # 内容
        content = ""
        post_elem = soup.find('div', class_=re.compile('pcb|t_message'))
        if post_elem:
            content = post_elem.get_text(separator='\n', strip=True)
        
        return {
            'title': title,
            'url': url,
            'views': view_count,
            'content': content[:8000],
            'source': 'bbs.keinsci.com'
        }
        
    except Exception as e:
        print(f"    ⚠️ 获取详情失败: {e}")
        return None

def crawl_with_view_filter(min_views=1000, max_pages=50):
    """按浏览量爬取"""
    base_url = "http://bbs.keinsci.com"
    articles = []
    checked_threads = set()
    
    print(f"🔍 开始爬取，筛选浏览量>{min_views}的帖子...")
    
    # 遍历论坛页面找帖子
    for page in range(1, max_pages + 1):
        try:
            url = f"{base_url}/forum-{page}.html"
            print(f"\n📄 第 {page}/{max_pages} 页: {url}")
            
            resp = requests.get(url, headers=HEADERS, timeout=30)
            if resp.status_code != 200:
                break
            
            soup = BeautifulSoup(resp.text, 'lxml')
            
            # 查找帖子链接
            thread_links = soup.find_all('a', href=re.compile(r'/thread-\d+-\d+\.html'))
            
            if not thread_links:
                # 尝试其他格式
                thread_links = soup.find_all('a', href=re.compile(r'thread-\d+'))
            
            print(f"  找到 {len(thread_links)} 个链接")
            
            # 检查每个帖子
            for link in thread_links[:30]:  # 每页最多检查30个
                href = link.get('href', '')
                full_url = base_url + href if href.startswith('/') else href
                
                if full_url in checked_threads:
                    continue
                checked_threads.add(full_url)
                
                # 访问帖子获取浏览量
                print(f"  检查: {full_url[:60]}...")
                detail = get_thread_detail(full_url)
                
                if detail and detail.get('views', 0) >= min_views:
                    print(f"    ✅ 浏览量: {detail['views']} >= {min_views}, 保存!")
                    articles.append(detail)
                else:
                    views = detail.get('views', 0) if detail else 0
                    print(f"    ❌ 浏览量: {views} < {min_views}")
                
                time.sleep(1.5)  # 低频率爬取
            
            # 每页结束后等待
            time.sleep(3)
            
            # 如果已找到足够多高浏览量文章，可以提前结束
            if len(articles) >= 20:
                print(f"\n✅ 已获取 {len(articles)} 篇高浏览量文章，停止爬取")
                break
            
        except Exception as e:
            print(f"  ⚠️ 页面处理失败: {e}")
            continue
    
    return articles

def main():
    print("=" * 60)
    print("🔬 低频率爬取科因网论坛 (bbs.keinsci.com)")
    print("   目标: 浏览量 > 1000 的帖子")
    print("=" * 60)
    
    # 爬取高浏览量帖子
    articles = crawl_with_view_filter(min_views=1000, max_pages=30)
    
    # 保存
    if articles:
        output_file = os.path.join(OUTPUT_DIR, "keinsci_highview.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(articles, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 已保存 {len(articles)} 篇高浏览量文章到: {output_file}")
        
        # 显示统计
        print("\n📊 浏览量统计:")
        for a in sorted(articles, key=lambda x: x.get('views', 0), reverse=True)[:10]:
            print(f"   {a.get('views')} - {a.get('title', '')[:40]}")
    else:
        print("\n⚠️ 未获取到任何文章（网站可能有防爬措施）")

if __name__ == "__main__":
    main()
