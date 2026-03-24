"""
FastAPI服务 - 使用TF-IDF的知识库问答API
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import logging
import os
import pickle
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="计算化学知识库问答API",
    description="基于TF-IDF的知识库问答系统",
    version="1.0.0"
)

# 全局变量
vectorizer = None
tfidf_matrix = None
metadata = None


def load_tfidf_index():
    """加载TF-IDF索引"""
    global vectorizer, tfidf_matrix, metadata
    
    base_dir = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/vector_store"
    
    # 加载vectorizer
    vec_path = os.path.join(base_dir, "keinsci_vectorizer.pkl")
    if os.path.exists(vec_path):
        with open(vec_path, 'rb') as f:
            vectorizer = pickle.load(f)
        logger.info(f"Vectorizer loaded from {vec_path}")
    else:
        logger.warning(f"Vectorizer not found: {vec_path}")
        return False
    
    # 加载TF-IDF矩阵
    tfidf_path = os.path.join(base_dir, "keinsci_tfidf.pkl")
    if os.path.exists(tfidf_path):
        with open(tfidf_path, 'rb') as f:
            tfidf_matrix = pickle.load(f)
        logger.info(f"TF-IDF matrix loaded: {tfidf_matrix.shape}")
    else:
        logger.warning(f"TF-IDF not found: {tfidf_path}")
        return False
    
    # 加载元数据
    meta_path = os.path.join(base_dir, "keinsci_meta.json")
    if os.path.exists(meta_path):
        with open(meta_path, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        logger.info(f"Metadata loaded: {len(metadata)} documents")
    else:
        logger.warning(f"Metadata not found: {meta_path}")
        return False
    
    return True


class Question(BaseModel):
    """问题模型"""
    query: str
    top_k: Optional[int] = 5


class Answer(BaseModel):
    """回答模型"""
    answer: str
    sources: List[dict]
    confidence: float


class IndexStats(BaseModel):
    """索引统计"""
    document_count: int
    dimension: int
    model: str


@app.on_event("startup")
async def startup_event():
    """启动时加载索引"""
    success = load_tfidf_index()
    if success:
        logger.info("索引加载成功")
    else:
        logger.warning("索引加载失败，请先构建索引")


@app.get("/")
async def root():
    """根路径"""
    return {"message": "计算化学知识库问答API", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy" if metadata else "unhealthy",
        "index_loaded": metadata is not None,
        "document_count": len(metadata) if metadata else 0
    }


@app.post("/ask", response_model=Answer)
async def ask_question(question: Question):
    """问答接口"""
    if vectorizer is None or tfidf_matrix is None or metadata is None:
        raise HTTPException(status_code=503, detail="索引未加载")
    
    try:
        # 向量化查询
        query_vec = vectorizer.transform([question.query])
        
        # 计算相似度
        similarities = (query_vec @ tfidf_matrix.T).toarray()[0]
        
        # 获取top_k结果
        top_k = question.top_k or 5
        top_indices = similarities.argsort()[-top_k:][::-1]
        
        results = []
        for idx in top_indices:
            if similarities[idx] > 0:
                results.append({
                    'text': metadata[idx].get('content', '')[:500],
                    'metadata': metadata[idx],
                    'score': float(similarities[idx])
                })
        
        if not results:
            return Answer(
                answer="抱歉，知识库中没有找到相关内容。",
                sources=[],
                confidence=0.0
            )
        
        # 整理来源
        sources = []
        for r in results:
            sources.append({
                'title': r['metadata'].get('title', ''),
                'url': r['metadata'].get('url', ''),
                'content': r['text'][:200] + '...' if len(r['text']) > 200 else r['text'],
                'score': r['score']
            })
        
        # 生成答案
        answer_text = "根据知识库检索结果的相关内容：\n\n"
        for i, r in enumerate(results[:3]):
            answer_text += f"【相关{i+1}】{r['metadata'].get('title', '')}\n"
            answer_text += f"{r['text'][:300]}...\n\n"
        
        confidence = results[0]['score'] if results else 0.0
        
        return Answer(
            answer=answer_text,
            sources=sources,
            confidence=confidence
        )
        
    except Exception as e:
        logger.error(f"问答失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats", response_model=IndexStats)
async def get_stats():
    """获取索引统计信息"""
    if not metadata:
        raise HTTPException(status_code=503, detail="索引未加载")
    
    dim = tfidf_matrix.shape[1] if tfidf_matrix is not None else 0
    
    return IndexStats(
        document_count=len(metadata),
        dimension=dim,
        model="tfidf"
    )


@app.post("/rebuild")
async def rebuild_index():
    """重建索引接口"""
    # 暂时禁用，需要先解决模型下载问题
    raise HTTPException(status_code=503, detail="索引重建暂不可用，请等待网站恢复")


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
