#!/usr/bin/env python3
"""
使用Playwright绕过CloudFlare保护爬取科因网
"""
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import json
import time
import re
import os

OUTPUT_DIR = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts"

def crawl_with_playwright():
    """使用Playwright爬取"""
    articles = []
    checked = set()
    
    with sync_playwright() as p:
        # 启动浏览器
        browser = p.chromium.launch(
            headless=True,
            args=['--no-sandbox', '--disable-setuid-sandbox']
        )
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        )
        page = context.new_page()
        
        try:
            print("🚀 启动Playwright浏览器...")
            
            # 访问首页
            print("  访问论坛首页...")
            page.goto('http://bbs.keinsci.com/', timeout=60000)
            page.wait_for_timeout(10000)  # 等待10秒让CloudFlare验证
            
            # 检查是否通过验证
            content = page.content()
            if '_guard' in content or 'click_html' in content:
                print("  ⚠️ 仍在CloudFlare验证中，额外等待...")
                page.wait_for_timeout(15000)
                content = page.content()
            
            if '_guard' in content:
                print("  ❌ CloudFlare验证失败")
                return []
            
            print("  ✅ 通过验证")
            
            # 获取帖子链接
            soup = BeautifulSoup(content, 'lxml')
            links = soup.find_all('a', href=re.compile(r'thread-\d+'))
            
            thread_links = []
            for link in links:
                href = link.get('href', '')
                if 'bbs.keinsci.com' in href:
                    thread_links.append(href)
                elif href.startswith('/'):
                    thread_links.append('http://bbs.keinsci.com' + href)
            
            thread_links = list(set(thread_links))[:20]
            print(f"  找到 {len(thread_links)} 个帖子")
            
            # 爬取每个帖子
            for i, link in enumerate(thread_links):
                if link in checked:
                    continue
                checked.add(link)
                
                print(f"  爬取 {i+1}/{len(thread_links)}: {link[:50]}...")
                
                try:
                    page.goto(link, timeout=30000)
                    page.wait_for_timeout(3000)
                    
                    soup = BeautifulSoup(page.content(), 'lxml')
                    
                    # 标题
                    title_elem = soup.find('h1', class_='ts') or soup.find('h1')
                    title = title_elem.get_text(strip=True) if title_elem else ""
                    
                    # 浏览量
                    view_count = 0
                    views_elem = soup.find('span', class_='Views')
                    if views_elem:
                        try:
                            nums = re.findall(r'\d+', views_elem.get_text())
                            if nums:
                                view_count = int(nums[0])
                        except:
                            pass
                    
                    # 内容
                    content = ""
                    post_elem = soup.find('div', class_=re.compile('pcb|t_message'))
                    if post_elem:
                        content = post_elem.get_text(separator='\n', strip=True)
                    
                    if view_count >= 1000:
                        print(f"    ✅ 浏览量: {view_count} >= 1000")
                        articles.append({
                            'title': title,
                            'url': link,
                            'views': view_count,
                            'content': content[:8000],
                            'source': 'bbs.keinsci.com'
                        })
                    else:
                        print(f"    ❌ 浏览量: {view_count} < 1000")
                    
                    time.sleep(2)
                    
                except Exception as e:
                    print(f"    ⚠️ 错误: {e}")
                    continue
            
        finally:
            browser.close()
    
    return articles

def main():
    print("=" * 60)
    print("🔬 使用Playwright爬取科因网论坛")
    print("   目标: 浏览量 > 1000 的帖子")
    print("=" * 60)
    
    articles = crawl_with_playwright()
    
    if articles:
        output_file = os.path.join(OUTPUT_DIR, "keinsci_highview.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(articles, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 已保存 {len(articles)} 篇高浏览量文章")
        
        print("\n📊 浏览量排名:")
        for a in sorted(articles, key=lambda x: x.get('views', 0), reverse=True)[:10]:
            print(f"   {a.get('views')} - {a.get('title', '')[:40]}")
    else:
        print("\n⚠️ 未获取到任何文章")

if __name__ == "__main__":
    main()
