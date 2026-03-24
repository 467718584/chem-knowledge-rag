#!/usr/bin/env python3
"""
使用undetected-chromedriver绕过CloudFlare爬取科因网
"""
import undetected_chromedriver as uc
from bs4 import BeautifulSoup
import json
import time
import re
import os

OUTPUT_DIR = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts"

def crawl_keinsci_uc():
    """使用undetected-chromedriver爬取"""
    articles = []
    checked = set()
    
    options = uc.ChromeOptions()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    
    driver = uc.Chrome(options=options, version_main=None)
    
    try:
        print("🚀 启动undetected-chromedriver...")
        
        # 访问首页
        print("  访问论坛首页...")
        driver.get('http://bbs.keinsci.com/')
        time.sleep(15)  # 等待更长时间让CloudFlare验证
        
        content = driver.page_source
        if '_guard' in content or 'click_html' in content:
            print("  ⚠️ CloudFlare验证中，再等待...")
            time.sleep(15)
            content = driver.page_source
        
        if '_guard' in content:
            # 截图看实际情况
            print("  ❌ 仍被CloudFlare阻挡")
            # 保存页面用于调试
            with open('/tmp/keinsci_debug.html', 'w') as f:
                f.write(content)
            return []
        
        print("  ✅ 通过验证")
        
        # 解析帖子链接
        soup = BeautifulSoup(content, 'lxml')
        links = soup.find_all('a', href=re.compile(r'thread-\d+'))
        
        thread_links = []
        for link in links:
            href = link.get('href', '')
            if 'bbs.keinsci.com' in href:
                thread_links.append(href)
            elif href.startswith('/'):
                thread_links.append('http://bbs.keinsci.com' + href)
        
        thread_links = list(set(thread_links))[:30]
        print(f"  找到 {len(thread_links)} 个帖子")
        
        # 爬取每个帖子
        for i, link in enumerate(thread_links):
            if link in checked:
                continue
            checked.add(link)
            
            print(f"  爬取 {i+1}/{len(thread_links)}: {link[:50]}...")
            
            try:
                driver.get(link)
                time.sleep(3)
                
                soup = BeautifulSoup(driver.page_source, 'lxml')
                
                # 标题
                title_elem = soup.find('h1', class_='ts') or soup.find('h1')
                title = title_elem.get_text(strip=True) if title_elem else ""
                
                # 浏览量
                view_count = 0
                views_elem = soup.find('span', class_='Views')
                if not views_elem:
                    views_elem = soup.find('td', class_=re.compile('views'))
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
        driver.quit()
    
    return articles

def main():
    print("=" * 60)
    print("🔬 使用undetected-chromedriver爬取科因网")
    print("   目标: 浏览量 > 1000 的帖子")
    print("=" * 60)
    
    articles = crawl_keinsci_uc()
    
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
