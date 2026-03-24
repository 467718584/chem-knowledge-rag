#!/usr/bin/env python3
"""
使用Playwright爬取 bbs.keinsci.com 全量帖子数据
增强版：降低频率、重试机制、进度汇报
"""
import asyncio
import json
import os
import random
import time
from datetime import datetime
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from bs4 import BeautifulSoup
import re
import hashlib

# 工作目录
WORK_DIR = "/home/zzy/.openclaw/workspace/workspace-chem"
DATA_DIR = os.path.join(WORK_DIR, "backend", "data", "posts")
OUTPUT_FILE = os.path.join(DATA_DIR, "keinsci_posts.json")

# 确保目录存在
os.makedirs(DATA_DIR, exist_ok=True)

# 全局计数器
TOTAL_POSTS = 0
CRAWLED_COUNT = 0

def random_sleep(min_sec=3, max_sec=5):
    """随机等待一段时间"""
    wait_time = random.uniform(min_sec, max_sec)
    print(f"  等待 {wait_time:.1f} 秒...")
    time.sleep(wait_time)

def clean_text(text):
    """清洗文本，去除多余空白"""
    if not text:
        return ""
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def get_post_id(url):
    """从URL生成帖子ID"""
    return hashlib.md5(url.encode()).hexdigest()[:12]

def parse_forum_index(html, base_url):
    """解析论坛首页，获取所有版块和帖子链接"""
    soup = BeautifulSoup(html, 'lxml')
    post_links = []
    sections = []
    
    # 查找版块
    section_elems = soup.select('.section, .forum, .category, [class*="section"], [class*="forum"]')
    for section in section_elems:
        section_name = clean_text(section.get_text())
        if section_name and len(section_name) < 100:
            sections.append(section_name)
    
    # 查找帖子链接 - 多种选择器
    selectors = [
        'a[href*="/thread-"]',
        'a[href*="/topic-"]',
        'a[href*="/post-"]',
        'a[href*="/view-"]',
        '.topic-title a',
        '.thread-title a',
        '.post-title a',
        '.title a',
        'a.thread-link',
        'a.topic-link'
    ]
    
    for selector in selectors:
        links = soup.select(selector)
        for link in links:
            href = link.get('href', '')
            title = clean_text(link.get_text())
            
            if not title or len(title) < 3:
                continue
                
            # 处理相对URL
            if href.startswith('/'):
                href = base_url + href
            elif not href.startswith('http'):
                continue
                
            # 过滤有效链接
            if 'bbs.keinsci.com' in href or href.startswith(base_url):
                if any(x in href.lower() for x in ['thread', 'topic', 'post', 'view', 'article']):
                    if href not in post_links:
                        post_links.append(href)
    
    # 也尝试从分页中获取更多链接
    page_links = soup.select('a[href*="page"], .pagination a, .page a')
    for pl in page_links:
        href = pl.get('href', '')
        if href.startswith('/'):
            href = base_url + href
        if href and href not in post_links and any(x in href.lower() for x in ['thread', 'topic', 'page']):
            post_links.append(href)
    
    return post_links, sections

def parse_post_page(html, url):
    """解析帖子页面"""
    soup = BeautifulSoup(html, 'lxml')
    data = {
        'id': get_post_id(url),
        'url': url,
        'title': '',
        'author': '',
        'content': '',
        'replies': [],
        'timestamp': '',
        'views': 0,
        'likes': 0
    }
    
    # 获取标题
    title_selectors = [
        'h1', 'h1.title', 'h1.thread-title', '.thread-title', 
        '.post-title', '.title', '[class*="title"] h1',
        '.topic-title', 'article h1'
    ]
    for selector in title_selectors:
        title_elem = soup.select_one(selector)
        if title_elem:
            data['title'] = clean_text(title_elem.get_text())
            break
    
    # 获取作者
    author_selectors = [
        '.author', '.username', '.user-name', '.post-author',
        '[class*="author"]', '.user-info a', '.author-name'
    ]
    for selector in author_selectors:
        author_elem = soup.select_one(selector)
        if author_elem:
            data['author'] = clean_text(author_elem.get_text())
            break
    
    # 获取主要内容
    content_selectors = [
        '.content', '.post-content', '.message', '.post-body',
        '.thread-content', '.topic-content', '[class*="content"]',
        '.post-message', 'article', '.message-content'
    ]
    for selector in content_selectors:
        content_elem = soup.select_one(selector)
        if content_elem:
            data['content'] = clean_text(content_elem.get_text())
            break
    
    # 获取时间
    time_selectors = [
        '.time', '.date', '.timestamp', '.post-time',
        '[class*="time"]', '[class*="date"]', 'time'
    ]
    for selector in time_selectors:
        time_elem = soup.select_one(selector)
        if time_elem:
            data['timestamp'] = clean_text(time_elem.get_text())
            break
    
    # 获取查看数和点赞数
    view_selectors = ['.views', '.view-count', '[class*="views"]']
    for selector in view_selectors:
        view_elem = soup.select_one(selector)
        if view_elem:
            try:
                data['views'] = int(re.search(r'\d+', view_elem.get_text()).group())
            except:
                pass
            break
    
    like_selectors = ['.likes', '.like-count', '[class*="likes"]']
    for selector in like_selectors:
        like_elem = soup.select_one(selector)
        if like_elem:
            try:
                data['likes'] = int(re.search(r'\d+', like_elem.get_text()).group())
            except:
                pass
            break
    
    # 获取回复
    reply_selectors = [
        '.reply', '.post', '.comment', '.reply-item',
        '.post-item', '[class*="reply"]', '[class*="post"]'
    ]
    
    for selector in reply_selectors:
        replies = soup.select(selector)
        if replies:
            for reply in replies:
                reply_data = {
                    'author': '',
                    'content': '',
                    'timestamp': ''
                }
                # 作者
                author = reply.select_one('.author, .username, .user-name, [class*="author"]')
                if author:
                    reply_data['author'] = clean_text(author.get_text())
                
                # 内容
                content = reply.select_one('.content, .message, .post-content, [class*="content"]')
                if content:
                    reply_data['content'] = clean_text(content.get_text())
                
                # 时间
                time_elem = reply.select_one('.time, .date, [class*="time"]')
                if time_elem:
                    reply_data['timestamp'] = clean_text(time_elem.get_text())
                
                if reply_data['content'] and len(reply_data['content']) > 10:
                    data['replies'].append(reply_data)
            
            if data['replies']:
                break
    
    return data

def report_progress(count, total, section, title):
    """汇报进度"""
    print(f"\n{'='*60}")
    print(f"📊 进度汇报")
    print(f"   已爬取: {count}/{total if total > 0 else '未知'}")
    print(f"   板块: {section}")
    print(f"   帖子标题: {title[:50]}..." if len(title) > 50 else f"   帖子标题: {title}")
    print(f"{'='*60}\n")

def retry_request(page, url, max_retries=3):
    """带重试的请求"""
    for attempt in range(max_retries):
        try:
            page.goto(url, wait_until='networkidle', timeout=60000)
            random_sleep(2, 3)  # 页面加载后等待
            return True
        except PlaywrightTimeout:
            print(f"  超时 (尝试 {attempt+1}/{max_retries}): {url}")
            if attempt < max_retries - 1:
                random_sleep(5, 10)  # 重试前等待
        except Exception as e:
            print(f"  错误 (尝试 {attempt+1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                random_sleep(5, 10)
    
    return False

def crawl_forum():
    """爬取论坛"""
    global TOTAL_POSTS, CRAWLED_COUNT
    
    posts = []
    all_post_links = set()
    
    with sync_playwright() as p:
        # 启动无头浏览器
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            viewport={'width': 1920, 'height': 1080}
        )
        page = context.new_page()
        
        # 设置超时
        page.set_default_timeout(30000)
        
        base_url = "https://bbs.keinsci.com"
        current_section = "首页"
        
        try:
            print(f"\n🌐 访问 {base_url}...")
            random_sleep(2, 3)
            
            if not retry_request(page, base_url):
                print("无法访问论坛首页")
                return posts
            
            html = page.content()
            post_links, sections = parse_forum_index(html, base_url)
            
            print(f"\n📁 发现 {len(sections)} 个版块")
            for sec in sections[:5]:
                print(f"   - {sec}")
            
            print(f"\n🔗 首页找到 {len(post_links)} 个帖子链接")
            
            # 收集所有帖子链接
            for link in post_links:
                all_post_links.add(link)
            
            # 尝试分页
            print("\n📄 探索分页...")
            for page_num in range(1, 20):  # 最多20页
                try:
                    # 尝试访问分页
                    page_url = f"{base_url}/?page={page_num}"
                    print(f"   尝试第 {page_num} 页...")
                    random_sleep(2, 3)
                    
                    if not retry_request(page, page_url):
                        break
                    
                    html = page.content()
                    new_links, _ = parse_forum_index(html, base_url)
                    
                    if not new_links:
                        break
                        
                    for link in new_links:
                        all_post_links.add(link)
                    
                    print(f"   第 {page_num} 页: +{len(new_links)} 链接")
                    
                except Exception as e:
                    print(f"   分页 {page_num} 出错: {e}")
                    break
            
            TOTAL_POSTS = len(all_post_links)
            all_post_links = list(all_post_links)
            print(f"\n📊 总共收集到 {TOTAL_POSTS} 个帖子链接")
            
            # 爬取每个帖子
            for i, link in enumerate(all_post_links):
                try:
                    CRAWLED_COUNT += 1
                    
                    print(f"\n[{i+1}/{TOTAL_POSTS}] 爬取: {link[:80]}...")
                    random_sleep(3, 5)  # 降低频率，每请求后等待3-5秒
                    
                    if not retry_request(page, link):
                        print(f"  ❌ 无法访问: {link}")
                        continue
                    
                    post_html = page.content()
                    post_data = parse_post_page(post_html, link)
                    
                    if post_data['title'] or post_data['content']:
                        posts.append(post_data)
                        print(f"  ✅ 标题: {post_data['title'][:50]}...")
                        print(f"  💬 回复数: {len(post_data['replies'])}")
                        
                        # 每10条汇报一次
                        if CRAWLED_COUNT % 10 == 0:
                            report_progress(CRAWLED_COUNT, TOTAL_POSTS, current_section, post_data['title'])
                    else:
                        print(f"  ⚠️ 内容为空，跳过")
                    
                except PlaywrightTimeout:
                    print(f"  ❌ 超时: {link}")
                except Exception as e:
                    print(f"  ❌ 错误: {e}")
                    random_sleep(5, 10)  # 错误后等待更长时间
            
        except Exception as e:
            print(f"❌ 访问论坛出错: {e}")
        
        # 保存数据
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(posts, f, ensure_ascii=False, indent=2)
        
        print(f"\n💾 已保存 {len(posts)} 个帖子到 {OUTPUT_FILE}")
        
        browser.close()
    
    return posts

def build_faiss_index():
    """构建FAISS知识库"""
    print("\n🔨 构建FAISS知识库...")
    
    try:
        import numpy as np
        import faiss
        from sentence_transformers import SentenceTransformer
        
        # 加载数据
        with open(OUTPUT_FILE, 'r', encoding='utf-8') as f:
            posts = json.load(f)
        
        if not posts:
            print("没有数据可索引")
            return False
        
        # 准备文本
        texts = []
        for post in posts:
            # 组合标题和内容
            text = f"{post.get('title', '')} {post.get('content', '')}"
            # 添加回复
            for reply in post.get('replies', []):
                text += f" {reply.get('content', '')}"
            texts.append(text)
        
        print(f"📝 准备索引 {len(texts)} 条数据...")
        
        # 使用轻量级模型
        print("📥 加载embedding模型...")
        model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        
        # 生成embeddings
        print("🔢 生成embeddings...")
        embeddings = model.encode(texts, show_progress_bar=True)
        
        # 转为float32
        embeddings = embeddings.astype('float32')
        
        # 创建FAISS索引
        dimension = embeddings.shape[1]
        index = faiss.IndexFlatL2(dimension)
        index.add(embeddings)
        
        # 保存索引
        index_path = os.path.join(WORK_DIR, "backend", "data", "vector_store", "keinsci.index")
        faiss.write_index(index, index_path)
        
        # 保存文本映射
        metadata = []
        for post in posts:
            metadata.append({
                'id': post.get('id'),
                'title': post.get('title'),
                'url': post.get('url'),
                'author': post.get('author'),
                'timestamp': post.get('timestamp')
            })
        
        metadata_path = os.path.join(WORK_DIR, "backend", "data", "vector_store", "keinsci_meta.json")
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
        
        print(f"✅ FAISS知识库构建完成!")
        print(f"   索引文件: {index_path}")
        print(f"   元数据: {metadata_path}")
        print(f"   维度: {dimension}")
        print(f"   向量数: {index.ntotal}")
        
        return True
        
    except ImportError as e:
        print(f"⚠️ 缺少依赖: {e}")
        print("   安装: pip install sentence-transformers")
        return False
    except Exception as e:
        print(f"❌ 构建知识库失败: {e}")
        return False

if __name__ == "__main__":
    print("="*60)
    print("🚀 开始爬取 bbs.keinsci.com ...")
    print(f"⏰ 时间: {datetime.now()}")
    print("="*60)
    
    posts = crawl_forum()
    
    print("\n" + "="*60)
    print(f"📊 爬取完成!")
    print(f"   总帖子数: {len(posts)}")
    print(f"   保存位置: {OUTPUT_FILE}")
    print("="*60)
    
    # 构建FAISS知识库
    build_faiss_index()
