#!/usr/bin/env python3
"""
使用Selenium绕过CloudFlare保护爬取科因网
"""
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import json
import time
import re
import os

OUTPUT_DIR = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts"

def create_driver():
    """创建无头浏览器"""
    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(60)
    return driver

def wait_for_cloudflare(driver, timeout=30):
    """等待CloudFlare验证完成"""
    print("  等待CloudFlare验证...")
    try:
        # 等待CloudFlare挑战消失
        WebDriverWait(driver, timeout).until(
            EC.invisibility_of_element_located((By.ID, "cf-challenge-running"))
        )
        # 额外等待
        time.sleep(3)
        return True
    except:
        return False

def get_thread_links(driver, page_url):
    """获取页面中的帖子链接"""
    try:
        driver.get(page_url)
        time.sleep(5)  # 等待页面加载
        
        # 等待CloudFlare
        wait_for_cloudflare(driver)
        
        soup = BeautifulSoup(driver.page_source, 'lxml')
        
        # 查找帖子链接
        links = soup.find_all('a', href=re.compile(r'thread-\d+'))
        
        thread_links = []
        for link in links:
            href = link.get('href', '')
            if 'bbs.keinsci.com' in href:
                thread_links.append(href)
            elif href.startswith('/'):
                thread_links.append('http://bbs.keinsci.com' + href)
        
        return list(set(thread_links))
    except Exception as e:
        print(f"  ⚠️ 获取链接失败: {e}")
        return []

def get_thread_detail(driver, url, min_views=1000):
    """获取帖子详情"""
    try:
        driver.get(url)
        time.sleep(3)
        
        wait_for_cloudflare(driver)
        
        soup = BeautifulSoup(driver.page_source, 'lxml')
        
        # 标题
        title_elem = soup.find('h1', class_='ts') or soup.find('h1')
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        # 浏览量 - Discuz论坛通常在帖子页面显示
        view_count = 0
        # 尝试多种方式查找浏览量
        views_elem = soup.find('span', class_='Views') or soup.find('td', class_=re.compile('views'))
        if views_elem:
            try:
                text = views_elem.get_text(strip=True)
                nums = re.findall(r'\d+', text)
                if nums:
                    view_count = int(nums[0])
            except:
                pass
        
        # 内容
        content = ""
        post_elem = soup.find('div', class_=re.compile('pcb|t_message|message'))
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

def crawl_keinsci(min_views=1000, max_threads=30):
    """爬取科因网"""
    driver = create_driver()
    articles = []
    checked = set()
    
    try:
        print("🚀 开始爬取科因网 (使用Selenium绕过CloudFlare)...")
        
        # 遍历论坛页面
        for page in range(1, 10):
            page_url = f"http://bbs.keinsci.com/forum-{page}.html"
            print(f"\n📄 第 {page} 页: {page_url}")
            
            thread_links = get_thread_links(driver, page_url)
            print(f"  找到 {len(thread_links)} 个帖子链接")
            
            # 检查每个帖子
            for link in thread_links[:max_threads]:
                if link in checked:
                    continue
                checked.add(link)
                
                # 获取详情
                detail = get_thread_detail(driver, link)
                
                if detail:
                    views = detail.get('views', 0)
                    if views >= min_views:
                        print(f"    ✅ 浏览量: {views} >= {min_views}, 保存!")
                        articles.append(detail)
                    else:
                        print(f"    ❌ 浏览量: {views} < {min_views}")
                
                time.sleep(2)  # 低频率
            
            time.sleep(3)
            
            if len(articles) >= 10:
                print(f"\n✅ 已获取足够文章，停止爬取")
                break
                
    finally:
        driver.quit()
    
    return articles

def main():
    print("=" * 60)
    print("🔬 使用Selenium爬取科因网论坛")
    print("   目标: 浏览量 > 1000 的帖子")
    print("=" * 60)
    
    articles = crawl_keinsci(min_views=1000, max_threads=30)
    
    if articles:
        output_file = os.path.join(OUTPUT_DIR, "keinsci_highview.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(articles, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 已保存 {len(articles)} 篇高浏览量文章")
        
        # 统计
        print("\n📊 浏览量排名:")
        for a in sorted(articles, key=lambda x: x.get('views', 0), reverse=True)[:10]:
            print(f"   {a.get('views')} - {a.get('title', '')[:40]}")
    else:
        print("\n⚠️ 未获取到任何文章")

if __name__ == "__main__":
    main()
