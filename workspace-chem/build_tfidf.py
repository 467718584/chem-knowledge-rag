#!/usr/bin/env python3
"""
使用TF-IDF为帖子构建知识库（不依赖网络下载模型）
"""
import json
import os
import pickle
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np

WORK_DIR = "/home/zzy/.openclaw/workspace/workspace-chem"
DATA_FILE = os.path.join(WORK_DIR, "backend", "data", "posts", "posts_cleaned.json")
VECTOR_DIR = os.path.join(WORK_DIR, "backend", "data", "vector_store")

os.makedirs(VECTOR_DIR, exist_ok=True)

print("📚 加载帖子数据...")
with open(DATA_FILE, 'r', encoding='utf-8') as f:
    posts = json.load(f)

print(f"   加载了 {len(posts)} 条帖子")

print("\n🔨 构建TF-IDF知识库...")

# 准备文本
texts = []
for post in posts:
    text = f"{post.get('title', '')} {post.get('content', '')}"
    texts.append(text)

# TF-IDF向量化
print("   构建TF-IDF矩阵...")
vectorizer = TfidfVectorizer(
    max_features=5000,
    ngram_range=(1, 2),  # 使用1-gram和2-gram
    stop_words=None  # 保留中文
)
tfidf_matrix = vectorizer.fit_transform(texts)

print(f"   TF-IDF矩阵: {tfidf_matrix.shape}")

# 保存向量化器和矩阵
vectorizer_path = os.path.join(VECTOR_DIR, "keinsci_vectorizer.pkl")
matrix_path = os.path.join(VECTOR_DIR, "keinsci_tfidf.pkl")

with open(vectorizer_path, 'wb') as f:
    pickle.dump(vectorizer, f)
print(f"✅ 向量化器已保存: {vectorizer_path}")

with open(matrix_path, 'wb') as f:
    pickle.dump(tfidf_matrix, f)
print(f"✅ TF-IDF矩阵已保存: {matrix_path}")

# 保存元数据
metadata = []
for i, post in enumerate(posts):
    metadata.append({
        'id': i,
        'title': post.get('title'),
        'content': post.get('content', ''),
        'author': post.get('author'),
        'post_time': post.get('post_time')
    })

metadata_path = os.path.join(VECTOR_DIR, "keinsci_meta.json")
with open(metadata_path, 'w', encoding='utf-8') as f:
    json.dump(metadata, f, ensure_ascii=False, indent=2)
print(f"✅ 元数据已保存: {metadata_path}")

# 测试检索
print("\n🧪 测试检索功能...")

def search(query, top_k=3):
    """搜索相关帖子"""
    query_vec = vectorizer.transform([query])
    scores = (tfidf_matrix @ query_vec.T).toarray().flatten()
    top_indices = scores.argsort()[-top_k:][::-1]
    
    results = []
    for idx in top_indices:
        results.append({
            'title': metadata[idx]['title'],
            'score': float(scores[idx]),
            'author': metadata[idx]['author'],
            'content': metadata[idx]['content'][:100] + '...'
        })
    return results

# 测试搜索
test_queries = ["NBO分析", "Gaussian加速", "DFT泛函"]
for q in test_queries:
    results = search(q, top_k=2)
    print(f"\n查询: {q}")
    for r in results:
        print(f"  - {r['title']} (相似度: {r['score']:.3f})")

print("\n" + "="*60)
print("📊 知识库构建完成!")
print("="*60)
print(f"   数据来源: {DATA_FILE}")
print(f"   帖子总数: {len(posts)}")
print(f"   知识库目录: {VECTOR_DIR}")
print(f"   TF-IDF特征数: {tfidf_matrix.shape[1]}")
print("="*60)
