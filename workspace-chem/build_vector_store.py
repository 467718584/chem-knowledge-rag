#!/usr/bin/env python3
"""
为已爬取的帖子构建FAISS知识库
"""
import json
import os
import numpy as np

WORK_DIR = "/home/zzy/.openclaw/workspace/workspace-chem"
DATA_FILE = os.path.join(WORK_DIR, "backend", "data", "posts", "posts_cleaned.json")
VECTOR_DIR = os.path.join(WORK_DIR, "backend", "data", "vector_store")

os.makedirs(VECTOR_DIR, exist_ok=True)

print("📚 加载帖子数据...")
with open(DATA_FILE, 'r', encoding='utf-8') as f:
    posts = json.load(f)

print(f"   加载了 {len(posts)} 条帖子")

# 尝试使用 sentence-transformers
try:
    from sentence_transformers import SentenceTransformer
    import faiss
    
    print("\n🔨 构建FAISS知识库...")
    
    # 准备文本
    texts = []
    for post in posts:
        text = f"{post.get('title', '')} {post.get('content', '')}"
        texts.append(text)
    
    print(f"📝 准备索引 {len(texts)} 条数据...")
    
    # 加载模型
    print("📥 加载embedding模型 (paraphrase-multilingual-MiniLM-L12-v2)...")
    model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    
    # 生成embeddings
    print("🔢 生成embeddings...")
    embeddings = model.encode(texts, show_progress_bar=True)
    embeddings = embeddings.astype('float32')
    
    # 创建FAISS索引
    dimension = embeddings.shape[1]
    print(f"   向量维度: {dimension}")
    
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings)
    
    # 保存索引
    index_path = os.path.join(VECTOR_DIR, "keinsci.index")
    faiss.write_index(index, index_path)
    print(f"✅ 索引已保存: {index_path}")
    
    # 保存元数据
    metadata = []
    for post in posts:
        metadata.append({
            'title': post.get('title'),
            'content': post.get('content', '')[:200],  # 限制长度
            'author': post.get('author'),
            'post_time': post.get('post_time')
        })
    
    metadata_path = os.path.join(VECTOR_DIR, "keinsci_meta.json")
    with open(metadata_path, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    print(f"✅ 元数据已保存: {metadata_path}")
    
    print(f"\n📊 FAISS知识库构建完成!")
    print(f"   总向量数: {index.ntotal}")
    print(f"   维度: {dimension}")
    
except ImportError as e:
    print(f"⚠️ 缺少依赖: {e}")
    print("   尝试使用TF-IDF...")
    
    from sklearn.feature_extraction.text import TfidfVectorizer
    import pickle
    
    print("\n🔨 构建TF-IDF知识库...")
    
    # 准备文本
    texts = []
    for post in posts:
        text = f"{post.get('title', '')} {post.get('content', '')}"
        texts.append(text)
    
    # TF-IDF向量化
    vectorizer = TfidfVectorizer(max_features=5000)
    tfidf_matrix = vectorizer.fit_transform(texts)
    
    # 保存
    vectorizer_path = os.path.join(VECTOR_DIR, "keinsci_vectorizer.pkl")
    matrix_path = os.path.join(VECTOR_DIR, "keinsci_tfidf.pkl")
    
    with open(vectorizer_path, 'wb') as f:
        pickle.dump(vectorizer, f)
    with open(matrix_path, 'wb') as f:
        pickle.dump(tfidf_matrix, f)
    
    # 元数据
    metadata = []
    for post in posts:
        metadata.append({
            'title': post.get('title'),
            'content': post.get('content', '')[:200],
            'author': post.get('author'),
            'post_time': post.get('post_time')
        })
    
    metadata_path = os.path.join(VECTOR_DIR, "keinsci_meta.json")
    with open(metadata_path, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    
    print(f"✅ TF-IDF知识库构建完成!")
    print(f"   特征数: {tfidf_matrix.shape[1]}")
    print(f"   文档数: {tfidf_matrix.shape[0]}")

print("\n" + "="*50)
print("📊 知识库状态总结:")
print(f"   数据来源: {DATA_FILE}")
print(f"   帖子总数: {len(posts)}")
print(f"   知识库目录: {VECTOR_DIR}")
print("="*50)
