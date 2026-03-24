#!/usr/bin/env python3
"""
使用 cloudscraper 绕过 CloudFlare 爬取科因网论坛
"""
import cloudscraper
from bs4 import BeautifulSoup
import json
import time
import re
import os

OUTPUT_DIR = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts"

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
}

def get_page(url, scraper):
    """获取页面"""
    for attempt in range(3):
        try:
            resp = scraper.get(url, headers=HEADERS, timeout=30)
            return resp
        except Exception as e:
            print(f"  ⚠️ 请求失败 (尝试 {attempt+1}/3): {e}")
            time.sleep(3)
    return None

def get_thread_detail(url, scraper):
    """获取帖子详情"""
    try:
        resp = get_page(url, scraper)
        if not resp or resp.status_code != 200:
            return None
        
        soup = BeautifulSoup(resp.text, 'lxml')
        
        # 标题
        title_elem = soup.find('h1', class_='ts') or soup.find('h1')
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        # 浏览量
        view_count = 0
        view_elem = soup.find('span', class_='Views')
        if view_elem:
            try:
                nums = re.findall(r'\d+', view_elem.get_text())
                if nums:
                    view_count = int(nums[0])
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

def main():
    print("=" * 60)
    print("🔬 使用 CloudScraper 爬取科因网论坛")
    print("   目标: 浏览量 > 1000 的帖子")
    print("=" * 60)
    
    scraper = cloudscraper.create_scraper(browser='chrome')
    
    base_url = "http://bbs.keinsci.com"
    articles = []
    checked = set()
    
    # 先访问首页获取帖子列表
    print("\n📄 获取论坛首页...")
    resp = get_page(base_url, scraper)
    if not resp:
        print("❌ 无法访问论坛首页")
        return
    
    soup = BeautifulSoup(resp.text, 'lxml')
    
    # 查找帖子链接
    thread_links = soup.find_all('a', href=re.compile(r'thread-\d+'))
    
    print(f"  找到 {len(thread_links)} 个帖子链接")
    
    # 获取每个帖子的详情
    for i, link in enumerate(thread_links[:30]):
        href = link.get('href', '')
        if href.startswith('/'):
            full_url = base_url + href
        elif 'bbs.keinsci.com' not in href:
            full_url = base_url + '/' + href
        else:
            full_url = href
        
        if full_url in checked or 'thread-' not in full_url:
            continue
        checked.add(full_url)
        
        print(f"\n  爬取 {i+1}/30: {full_url[:60]}...")
        
        detail = get_thread_detail(full_url, scraper)
        
        if detail:
            views = detail.get('views', 0)
            if views >= 1000:
                print(f"    ✅ 浏览量: {views} >= 1000, 保存!")
                articles.append(detail)
            else:
                print(f"    ❌ 浏览量: {views} < 1000")
        else:
            print(f"    ⚠️ 获取失败")
        
        time.sleep(2)
    
    # 保存结果
    if articles:
        output_file = os.path.join(OUTPUT_DIR, "keinsci_highview.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(articles, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 已保存 {len(articles)} 篇高浏览量文章")
        
        print("\n📊 浏览量排名:")
        for a in sorted(articles, key=lambda x: x.get('views', 0), reverse=True)[:10]:
            print(f"   {a.get('views')} - {a.get('title', '')[:40]}")
    else:
        print("\n⚠️ 未获取到任何高浏览量文章")

if __name__ == "__main__":
    main()
