"""
FastAPI服务 - 使用关键词匹配的知识库问答API
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import logging
import os
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="计算化学知识库问答API",
    description="基于关键词匹配的知识库问答系统",
    version="1.0.0"
)

# 全局变量
documents = []


def load_documents():
    """加载文档数据"""
    global documents
    
    # 加载清洗后的数据
    data_path = "/home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts/posts_cleaned.json"
    
    if os.path.exists(data_path):
        with open(data_path, 'r', encoding='utf-8') as f:
            raw_docs = json.load(f)
        
        # 处理文档
        for doc in raw_docs:
            title = doc.get('title', '')
            content = doc.get('content', '')
            url = doc.get('url', '')
            author = doc.get('author', '')
            
            # 合并标题和内容
            full_text = f"{title} {content}"
            
            documents.append({
                'title': title,
                'content': content,
                'url': url,
                'author': author,
                'text': full_text
            })
            
            # 处理回复
            for reply in doc.get('replies', []):
                reply_content = reply.get('content', '')
                if reply_content:
                    documents.append({
                        'title': f"Re: {title}",
                        'content': reply_content,
                        'url': url,
                        'author': reply.get('author', ''),
                        'text': reply_content
                    })
        
        logger.info(f"加载了 {len(documents)} 个文档")
    else:
        logger.warning(f"数据文件不存在: {data_path}")


class Question(BaseModel):
    """问题模型"""
    query: str
    top_k: Optional[int] = 20  # 默认提升到20，检索更多相关内容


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


def keyword_search(query: str, top_k: int = 20) -> List[dict]:
    """增强的关键词搜索，返回更多相关内容"""
    if not documents:
        return []
    
    # 将查询分割成关键词
    keywords = query.lower().split()
    
    # 计算每个文档的得分
    scores = []
    for i, doc in enumerate(documents):
        text = doc['text'].lower()
        score = 0
        matched_keywords = []
        for kw in keywords:
            if kw in text:
                score += 1
                matched_keywords.append(kw)
                # 标题匹配给更高分
                if kw in doc['title'].lower():
                    score += 2
        
        if score > 0:
            scores.append((i, score, matched_keywords))
    
    # 按得分排序
    scores.sort(key=lambda x: x[1], reverse=True)
    
    # 去重：基于标题相似度去重
    seen_titles = set()
    results = []
    for idx, score, matched_keywords in scores:
        doc = documents[idx]
        # 标准化标题用于去重
        title_key = doc['title'].lower().strip()
        if title_key in seen_titles:
            continue
        seen_titles.add(title_key)
        
        results.append({
            'text': doc['content'][:800],  # 增加内容长度
            'metadata': {
                'title': doc['title'],
                'url': doc['url'],
                'author': doc['author']
            },
            'score': score,
            'matched_keywords': matched_keywords
        })
        
        if len(results) >= top_k:
            break
    
    return results


def deduplicate_and_categorize(results: List[dict]) -> dict:
    """对检索结果进行去重和分类"""
    if not results:
        return {'categories': {}, 'all_results': []}
    
    # 定义分类标签关键词
    category_rules = {
        '软件使用': ['gaussian', 'g09', 'g16', 'vasp', 'origin', 'multiwfn', 'chemdraw', 'dmol', 'orca', '的使用', '软件', '安装', '运行'],
        '计算方法': ['dft', 'b3lyp', 'dftd3', 'dftb', 'hf', 'mp2', 'ccsd', 'ci', '方法', '泛函', '基组', 'basis'],
        '结果分析': ['能量', '结构', '优化', '频率', '轨道', '电荷', '布居', '分析', '可视化', '能带', '态密度'],
        '问题解决': ['错误', 'error', 'warning', '警告', '不收敛', '崩溃', '问题', '解决', '如何', '怎么'],
        '理论概念': ['原理', '概念', '理论', '计算', '模拟', '模型', '机制', '反应', '催化剂'],
    }
    
    categorized = {cat: [] for cat in category_rules}
    categorized['其他'] = []
    
    for r in results:
        text = (r['metadata'].get('title', '') + ' ' + r['text']).lower()
        assigned = False
        
        for cat, keywords in category_rules.items():
            for kw in keywords:
                if kw in text:
                    categorized[cat].append(r)
                    assigned = True
                    break
            if assigned:
                break
        
        if not assigned:
            categorized['其他'].append(r)
    
    # 过滤空分类
    categories = {k: v for k, v in categorized.items() if v}
    
    return {
        'categories': categories,
        'all_results': results
    }


@app.on_event("startup")
async def startup_event():
    """启动时加载文档"""
    load_documents()


@app.get("/")
async def root():
    """根路径"""
    return {"message": "计算化学知识库问答API", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy" if documents else "unhealthy",
        "index_loaded": len(documents) > 0,
        "document_count": len(documents)
    }


@app.post("/ask", response_model=Answer)
async def ask_question(question: Question):
    """增强的问答接口，返回更完整、更有组织的答案"""
    if not documents:
        raise HTTPException(status_code=503, detail="知识库未加载")
    
    try:
        # 关键词搜索，默认20条
        top_k = question.top_k or 20
        results = keyword_search(question.query, top_k)
        
        if not results:
            return Answer(
                answer="抱歉，知识库中没有找到相关内容。",
                sources=[],
                confidence=0.0
            )
        
        # 去重和分类
        categorized = deduplicate_and_categorize(results)
        
        # 整理来源
        sources = []
        for r in results:
            sources.append({
                'title': r['metadata'].get('title', ''),
                'url': r['metadata'].get('url', ''),
                'content': r['text'][:300] + '...' if len(r['text']) > 300 else r['text'],
                'score': r['score'],
                'matched_keywords': r.get('matched_keywords', [])
            })
        
        # 生成结构化答案
        answer_parts = []
        
        # 标题
        answer_parts.append(f"## 关键词「{question.query}」相关检索结果")
        answer_parts.append(f"共找到 {len(results)} 条相关内容（已去重）\n")
        
        # 按分类组织内容
        categories = categorized['categories']
        if categories:
            answer_parts.append("### 📚 内容分类")
            for cat_name, cat_results in categories.items():
                answer_parts.append(f"\n**{cat_name}** ({len(cat_results)}条)")
                for i, r in enumerate(cat_results[:3]):  # 每类最多显示3条
                    title = r['metadata'].get('title', '无标题')
                    content_preview = r['text'][:150] + '...' if len(r['text']) > 150 else r['text']
                    answer_parts.append(f"  {i+1}. {title}")
                    answer_parts.append(f"     {content_preview}")
                if len(cat_results) > 3:
                    answer_parts.append(f"  ... 还有 {len(cat_results) - 3} 条相关记录")
        
        # 汇总所有相关内容（完整列表）
        answer_parts.append("\n\n### 📋 完整检索结果")
        for i, r in enumerate(results):
            title = r['metadata'].get('title', '无标题')
            matched_kws = ', '.join(r.get('matched_keywords', []))
            answer_parts.append(f"{i+1}. **{title}** (匹配词: {matched_kws})")
        
        answer_text = '\n'.join(answer_parts)
        
        # 计算置信度
        max_score = results[0]['score'] if results else 0
        confidence = min(max_score / 15, 1.0)
        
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
    if not documents:
        raise HTTPException(status_code=503, detail="知识库未加载")
    
    return IndexStats(
        document_count=len(documents),
        dimension=0,
        model="keyword"
    )


@app.post("/rebuild")
async def rebuild_index():
    """重建索引接口"""
    raise HTTPException(status_code=503, detail="索引重建暂不可用")


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
