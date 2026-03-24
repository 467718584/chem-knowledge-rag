#!/usr/bin/env python3
"""
使用 pyppeteer 绕过 CloudFlare 爬取科因网论坛
"""
import asyncio
from pyppeteer import launch
from bs4 import BeautifulSoup
import json
import re
import os

OUTPUT_DIR = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts"

async def crawl():
    browser = await launch(
        headless=True,
        args=['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage']
    )
    page = await browser.newPage()
    
    try:
        print("🚀 访问论坛首页...")
        await page.goto('http://bbs.keinsci.com/', {'waitUntil': 'networkidle2', 'timeout': 60000})
        await asyncio.sleep(10)  # 等待CloudFlare验证
        
        content = await page.content()
        
        if '_guard' in content or 'click_html' in content:
            print("  ⚠️ CloudFlare验证中，额外等待...")
            await asyncio.sleep(15)
            content = await page.content()
        
        if '_guard' in content:
            print("  ❌ CloudFlare验证失败")
            return []
        
        print("  ✅ 通过验证")
        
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
        
        articles = []
        for i, link in enumerate(thread_links):
            print(f"  爬取 {i+1}/{len(thread_links)}: {link[:50]}...")
            
            try:
                await page.goto(link, {'waitUntil': 'networkidle2', 'timeout': 30000})
                await asyncio.sleep(3)
                
                soup = BeautifulSoup(await page.content(), 'lxml')
                
                title_elem = soup.find('h1', class_='ts') or soup.find('h1')
                title = title_elem.get_text(strip=True) if title_elem else ""
                
                view_count = 0
                views_elem = soup.find('span', class_='Views')
                if views_elem:
                    try:
                        nums = re.findall(r'\d+', views_elem.get_text())
                        if nums:
                            view_count = int(nums[0])
                    except:
                        pass
                
                content = ""
                post_elem = soup.find('div', class_=re.compile('pcb|t_message'))
                if post_elem:
                    content = post_elem.get_text(separator='\n', strip=True)
                
                if view_count >= 1000:
                    print(f"    ✅ 浏览量: {view_count}")
                    articles.append({
                        'title': title,
                        'url': link,
                        'views': view_count,
                        'content': content[:8000],
                        'source': 'bbs.keinsci.com'
                    })
                else:
                    print(f"    ❌ 浏览量: {view_count} < 1000")
                
                await asyncio.sleep(2)
                
            except Exception as e:
                print(f"    ⚠️ 错误: {e}")
                continue
        
        return articles
        
    finally:
        await browser.close()

async def main():
    print("=" * 60)
    print("🔬 使用 pyppeteer 爬取科因网论坛")
    print("=" * 60)
    
    articles = await crawl()
    
    if articles:
        output_file = os.path.join(OUTPUT_DIR, "keinsci_highview.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(articles, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 已保存 {len(articles)} 篇高浏览量文章")
    else:
        print("\n⚠️ 未获取到任何文章")

if __name__ == "__main__":
    asyncio.run(main())
