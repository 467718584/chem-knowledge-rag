#!/usr/bin/env python3
"""
接收用户提供的Cookie并爬取科因网
"""
import requests
from bs4 import BeautifulSoup
import json
import time
import re
import os
import sys

OUTPUT_DIR = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts"
COOKIE_FILE = os.path.join(OUTPUT_DIR, "user_cookies.json")

def save_user_cookies(cookies_dict):
    """保存用户提供的Cookie"""
    with open(COOKIE_FILE, 'w', encoding='utf-8') as f:
        json.dump(cookies_dict, f, ensure_ascii=False, indent=2)
    print(f"✅ Cookie已保存到: {COOKIE_FILE}")

def crawl_with_cookies(min_views=1000):
    """使用Cookie爬取科因网"""
    # 读取Cookie
    if not os.path.exists(COOKIE_FILE):
        print("❌ 未找到Cookie文件")
        return []
    
    with open(COOKIE_FILE, 'r', encoding='utf-8') as f:
        cookies = json.load(f)
    
    print(f"📋 已加载 {len(cookies)} 个Cookie")
    
    session = requests.Session()
    session.cookies.update(cookies)
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    })
    
    base_url = "http://bbs.keinsci.com"
    articles = []
    checked = set()
    
    print("🚀 开始爬取...")
    
    # 扫描论坛页面找帖子
    for page in range(1, 20):
        page_url = f"{base_url}/forum-{page}.html"
        print(f"\n📄 第 {page} 页: {page_url}")
        
        try:
            resp = session.get(page_url, timeout=30)
            if resp.status_code != 200:
                print(f"  ❌ 页面访问失败: {resp.status_code}")
                break
            
            # 检查是否仍被阻挡
            if '_guard' in resp.text or 'click_html' in resp.text:
                print(f"  ❌ Cookie已失效，仍被验证阻挡")
                break
            
            soup = BeautifulSoup(resp.text, 'lxml')
            
            # 查找帖子链接
            links = soup.find_all('a', href=re.compile(r'thread-\d+'))
            
            if not links:
                print(f"  ⚠️ 未找到帖子链接")
                break
            
            print(f"  找到 {len(links)} 个帖子")
            
            # 爬取每个帖子
            for link in links[:30]:
                href = link.get('href', '')
                if href.startswith('/'):
                    full_url = base_url + href
                else:
                    full_url = href
                
                if full_url in checked or 'bbs.keinsci.com' not in full_url:
                    continue
                checked.add(full_url)
                
                # 获取详情
                try:
                    resp2 = session.get(full_url, timeout=30)
                    if '_guard' in resp2.text:
                        print(f"    ❌ Cookie失效")
                        return articles
                    
                    soup2 = BeautifulSoup(resp2.text, 'lxml')
                    
                    # 标题
                    title_elem = soup2.find('h1', class_='ts') or soup2.find('h1')
                    title = title_elem.get_text(strip=True) if title_elem else ""
                    
                    # 浏览量
                    view_count = 0
                    views_elem = soup2.find('span', class_='Views')
                    if views_elem:
                        try:
                            nums = re.findall(r'\d+', views_elem.get_text())
                            if nums:
                                view_count = int(nums[0])
                        except:
                            pass
                    
                    # 内容
                    content = ""
                    post_elem = soup2.find('div', class_=re.compile('pcb|t_message'))
                    if post_elem:
                        content = post_elem.get_text(separator='\n', strip=True)
                    
                    if view_count >= min_views:
                        print(f"    ✅ 浏览量: {view_count} >= {min_views} | {title[:40]}")
                        articles.append({
                            'title': title,
                            'url': full_url,
                            'views': view_count,
                            'content': content[:8000],
                            'source': 'bbs.keinsci.com'
                        })
                    
                    time.sleep(1.5)  # 低频率
                    
                except Exception as e:
                    print(f"    ⚠️ 错误: {e}")
                    continue
            
            time.sleep(2)
            
            if len(articles) >= 20:
                print(f"\n✅ 已获取足够文章，停止爬取")
                break
                
        except Exception as e:
            print(f"  ⚠️ 页面错误: {e}")
            break
    
    return articles

def main():
    print("=" * 60)
    print("🔬 使用Cookie爬取科因网论坛")
    print("=" * 60)
    
    articles = crawl_with_cookies(min_views=1000)
    
    if articles:
        output_file = os.path.join(OUTPUT_DIR, "keinsci_cookies_crawl.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(articles, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 已保存 {len(articles)} 篇高浏览量文章到: {output_file}")
        
        print("\n📊 浏览量排名:")
        for a in sorted(articles, key=lambda x: x.get('views', 0), reverse=True)[:10]:
            print(f"   {a.get('views')} - {a.get('title', '')[:40]}")
    else:
        print("\n⚠️ 未获取到任何文章")

if __name__ == "__main__":
    main()
