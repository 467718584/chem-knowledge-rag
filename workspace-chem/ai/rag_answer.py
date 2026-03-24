"""
RAG问答模块 - 计算化学知识库问答系统

实现检索增强生成流程：问题 → 检索知识库 → 生成答案 → 标注来源
"""

import json
import os
from typing import List, Dict, Any, Optional

# 导入提示词模板
from prompt_template import (
    SYSTEM_PROMPT,
    format_question,
    format_context,
    format_answer,
    get_prompt_with_role,
    FAISS_CONFIG
)


class FAISSRetriever:
    """FAISS检索器封装"""
    
    def __init__(self, index_path: str = None, metadata_path: str = None):
        """
        初始化检索器
        
        Args:
            index_path: FAISS索引文件路径
            metadata_path: 元数据文件路径
        """
        self.index_path = index_path or FAISS_CONFIG["index_path"]
        self.metadata_path = metadata_path or FAISS_CONFIG["metadata_path"]
        self.index = None
        self.metadata = []
        self._load_index()
    
    def _load_index(self):
        """加载FAISS索引和元数据"""
        try:
            import faiss
            if os.path.exists(self.index_path):
                self.index = faiss.read_index(self.index_path)
                print(f"✓ 已加载FAISS索引: {self.index.ntotal} 条向量")
            else:
                print(f"⚠ 索引文件不存在: {self.index_path}")
                
            if os.path.exists(self.metadata_path):
                with open(self.metadata_path, 'r', encoding='utf-8') as f:
                    self.metadata = json.load(f)
                print(f"✓ 已加载元数据: {len(self.metadata)} 条记录")
            else:
                print(f"⚠ 元数据文件不存在: {self.metadata_path}")
        except ImportError:
            print("⚠ FAISS库未安装，请运行: pip install faiss-cpu")
        except Exception as e:
            print(f"⚠ 加载索引出错: {e}")
    
    def search(self, query: str, top_k: int = None) -> List[Dict[str, Any]]:
        """
        检索相关内容
        
        Args:
            query: 查询字符串
            top_k: 返回结果数量
        
        Returns:
            检索结果列表
        """
        top_k = top_k or FAISS_CONFIG["top_k"]
        
        if self.index is None:
            return self._mock_search(query, top_k)
        
        # 注意：这里需要先将查询文本向量化
        # 实际使用时需要接入文本嵌入模型
        # 这里提供模拟实现
        return self._mock_search(query, top_k)
    
    def _mock_search(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """
        模拟检索（当索引不存在时使用）
        
        Args:
            query: 查询字符串
            top_k: 返回结果数量
        
        Returns:
            模拟的检索结果
        """
        # 如果有真实元数据，从中搜索
        if self.metadata:
            results = []
            query_lower = query.lower()
            for item in self.metadata:
                # 简单关键词匹配
                if any(keyword in item.get("content", "").lower() or 
                      keyword in item.get("title", "").lower()
                      for keyword in query.split()[:3]):
                    results.append(item)
                    if len(results) >= top_k:
                        break
            return results
        
        # 返回空结果
        return []


class LLMCaller:
    """LLM调用封装 - 对接MiniMax API"""
    
    def __init__(self, model: str = "MiniMax-M2.5"):
        """
        初始化LLM调用器
        
        Args:
            model: 使用的模型名称
        """
        self.model = model
    
    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """
        调用LLM生成回答
        
        Args:
            messages: 对话消息列表
            **kwargs: 其他API参数
        
        Returns:
            LLM生成的文本回答
        """
        # TODO: 实现实际的MiniMax API调用
        # 这里的实现需要根据OpenClaw的接口进行适配
        
        # 模拟返回
        return self._mock_llm_response(messages)
    
    def _mock_llm_response(self, messages: List[Dict[str, str]]) -> str:
        """
        模拟LLM响应（用于测试）
        
        Args:
            messages: 对话消息列表
        
        Returns:
            模拟的回答
        """
        # 提取用户问题
        user_msg = messages[-1]["content"] if messages else ""
        
        return f"""基于检索到的内容，关于您的问题的回答如下：

1. 首先分析问题的核心要点
2. 结合计算化学的专业知识进行解答
3. 提供具体的操作建议和参数推荐

（注：这是模拟响应，实际使用时请配置MiniMax API）"""


class RAGPipeline:
    """RAG问答流水线"""
    
    def __init__(self, retriever: FAISSRetriever = None, llm: LLMCaller = None):
        """
        初始化RAG流水线
        
        Args:
            retriever: 检索器实例
            llm: LLM调用器实例
        """
        self.retriever = retriever or FAISSRetriever()
        self.llm = llm or LLMCaller()
    
    def answer(self, question: str, use_rag: bool = True) -> Dict[str, Any]:
        """
        回答用户问题
        
        Args:
            question: 用户问题
            use_rag: 是否使用RAG增强
        
        Returns:
            包含答案和来源的字典
        """
        if not use_rag:
            # 不使用RAG的直接回答
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question}
            ]
            answer = self.llm.chat(messages)
            return {
                "question": question,
                "answer": answer,
                "sources": [],
                "used_rag": False
            }
        
        # 步骤1: 检索知识库
        search_results = self.retriever.search(question)
        
        if not search_results:
            # 检索无结果时的处理
            return {
                "question": question,
                "answer": "抱歉，知识库中没有找到与您问题相关的内容。请尝试换一个问题或联系管理员补充相关资料。",
                "sources": [],
                "used_rag": True,
                "source_count": 0
            }
        
        # 步骤2: 格式化上下文
        context = format_context(search_results)
        
        # 步骤3: 构建提示词
        messages = get_prompt_with_role(question, context)
        
        # 步骤4: 调用LLM生成答案
        answer = self.llm.chat(messages)
        
        # 步骤5: 整理来源信息
        sources = []
        for idx, result in enumerate(search_results, 1):
            sources.append({
                "index": idx,
                "title": result.get("title", "未知来源"),
                "content": result.get("content", ""),
                "url": result.get("url", ""),
                "score": result.get("score", 0.0)
            })
        
        return {
            "question": question,
            "answer": answer,
            "sources": sources,
            "used_rag": True,
            "source_count": len(sources)
        }
    
    def answer_with_sources(self, question: str) -> str:
        """
        回答问题并返回格式化的最终答案
        
        Args:
            question: 用户问题
        
        Returns:
            格式化的答案字符串（包含来源）
        """
        result = self.answer(question)
        
        return format_answer(result["answer"], result["sources"])


# ===== 示例展示 =====

def demo():
    """演示RAG问答流程"""
    
    print("=" * 60)
    print("计算化学知识库问答系统 - RAG演示")
    print("=" * 60)
    
    # 示例问题
    example_questions = [
        "什么是DFT计算中的B3LYP泛函？",
        "Gaussian软件中如何优化分子结构？",
        "分子动力学模拟中如何设置温度和压力？"
    ]
    
    # 初始化RAG流水线
    rag = RAGPipeline()
    
    for q in example_questions:
        print(f"\n{'='*60}")
        print(f"问题: {q}")
        print("-" * 60)
        
        # 获取答案
        result = rag.answer(q)
        
        print(f"答案:\n{result['answer']}")
        print(f"\n参考来源数量: {result['source_count']}")
        
        if result['sources']:
            print("\n来源列表:")
            for src in result['sources']:
                print(f"  [{src['index']}] {src['title']}")
                if src['url']:
                    print(f"      链接: {src['url']}")
    
    print("\n" + "=" * 60)
    print("演示结束")
    print("=" * 60)


if __name__ == "__main__":
    demo()
