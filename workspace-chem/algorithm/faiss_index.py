"""
FAISS 索引构建模块 - FAISS Index Building
计算化学知识库问答系统

功能：
1. 使用 bge-small-zh-v1.5 模型将文本向量化
2. 构建 FAISS 向量索引
3. 支持增量索引构建
"""

import os
import json
import pickle
import numpy as np
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
import faiss
from datetime import datetime

# 配置路径
BASE_DIR = "/home/zzy/.openclaw/workspace/workspace-chem"
INDEX_DIR = os.path.join(BASE_DIR, "data", "index")
METADATA_FILE = os.path.join(INDEX_DIR, "metadata.json")


class VectorIndexer:
    """向量索引器"""
    
    def __init__(
        self, 
        model_name: str = "BAAI/bge-small-zh-v1.5",
        dimension: int = 512,
        index_type: str = "flat_ip"  # flat_ip: 精确内积, ivf: 倒排索引
    ):
        """
        初始化索引器
        
        Args:
            model_name: embedding模型名称
            dimension: 向量维度
            index_type: 索引类型 (flat_ip, ivf_flat)
        """
        self.model_name = model_name
        self.dimension = dimension
        self.index_type = index_type
        
        # 加载模型
        print(f"加载模型: {model_name}")
        self.model = SentenceTransformer(model_name)
        
        # FAISS 索引
        self.index = None
        self.metadata = []  # 存储块的元信息
        
        # 确保索引目录存在
        os.makedirs(INDEX_DIR, exist_ok=True)
    
    def create_index(self, nlist: int = 100):
        """
        创建新的FAISS索引
        
        Args:
            nlist: IVF索引的聚类中心数量
        """
        if self.index_type == "flat_ip":
            # 精确内积搜索（精确但慢）
            self.index = faiss.IndexFlatIP(self.dimension)
        elif self.index_type == "ivf_flat":
            # 倒排索引（快速但有误差）
            quantizer = faiss.IndexFlatIP(self.dimension)
            self.index = faiss.IndexIVFFlat(quantizer, self.dimension, nlist)
            self.index.train(np.zeros((1, self.dimension), dtype='float32'))
        else:
            raise ValueError(f"不支持的索引类型: {self.index_type}")
        
        print(f"创建索引: {self.index_type}")
    
    def encode_texts(self, texts: List[str], batch_size: int = 32) -> np.ndarray:
        """
        将文本编码为向量
        
        Args:
            texts: 文本列表
            batch_size: 批处理大小
            
        Returns:
            向量数组
        """
        embeddings = self.model.encode(
            texts, 
            batch_size=batch_size,
            show_progress_bar=True,
            normalize_embeddings=True  # L2归一化，用于内积搜索
        )
        return embeddings.astype('float32')
    
    def build_index(self, chunks: List[Dict[str, Any]], source: str = "default"):
        """
        构建索引
        
        Args:
            chunks: 文本块列表，每项包含 'content', 'chunk_id', 'source' 等
            source: 数据来源标识
        """
        if self.index is None:
            self.create_index()
        
        # 提取文本内容
        texts = [chunk.get('content', '') for chunk in chunks]
        chunk_ids = [chunk.get('chunk_id', f"chunk_{i}") for i in range(len(chunks))]
        
        # 编码
        print(f"正在编码 {len(texts)} 个文本块...")
        embeddings = self.encode_texts(texts)
        
        # 添加到索引
        self.index.add(embeddings)
        
        # 保存元信息
        for i, chunk in enumerate(chunks):
            metadata = {
                'chunk_id': chunk_ids[i],
                'content': texts[i][:200],  # 保存部分内容用于展示
                'source': chunk.get('source', source),
                'position': chunk.get('position', 0),
                'char_count': chunk.get('char_count', len(texts[i])),
                'vector_id': i
            }
            self.metadata.append(metadata)
        
        print(f"索引构建完成，共 {self.index.ntotal} 个向量")
    
    def save_index(self, index_name: str = "chem_kb"):
        """
        保存索引和元数据
        
        Args:
            index_name: 索引名称
        """
        # 保存FAISS索引
        index_path = os.path.join(INDEX_DIR, f"{index_name}.index")
        faiss.write_index(self.index, index_path)
        
        # 保存元数据
        metadata_path = os.path.join(INDEX_DIR, f"{index_name}_metadata.json")
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump({
                'metadata': self.metadata,
                'model_name': self.model_name,
                'dimension': self.dimension,
                'index_type': self.index_type,
                'total_vectors': self.index.ntotal if self.index else 0,
                'created_at': datetime.now().isoformat()
            }, f, ensure_ascii=False, indent=2)
        
        print(f"索引已保存到: {INDEX_DIR}")
    
    def load_index(self, index_name: str = "chem_kb") -> bool:
        """
        加载已有索引
        
        Args:
            index_name: 索引名称
            
        Returns:
            是否成功加载
        """
        index_path = os.path.join(INDEX_DIR, f"{index_name}.index")
        metadata_path = os.path.join(INDEX_DIR, f"{index_name}_metadata.json")
        
        if not os.path.exists(index_path):
            print(f"索引文件不存在: {index_path}")
            return False
        
        # 加载FAISS索引
        self.index = faiss.read_index(index_path)
        
        # 加载元数据
        with open(metadata_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            self.metadata = data.get('metadata', [])
        
        print(f"索引已加载: {self.index.ntotal} 个向量")
        return True
    
    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        搜索（需要配合 search 模块使用）
        这里仅作接口预留
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
        """
        # 编码查询
        query_embedding = self.encode_texts([query])
        
        # 搜索
        scores, indices = self.index.search(query_embedding, top_k)
        
        # 组装结果
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx >= 0 and idx < len(self.metadata):
                results.append({
                    'score': float(score),
                    **self.metadata[idx]
                })
        
        return results


def build_demo():
    """演示索引构建"""
    from chunking import TextChunker
    
    # 示例文档
    documents = [
        {
            'id': 'doc_001',
            'content': '''
            分子动力学模拟是一种计算方法，用于模拟原子和分子在给定温度和时间下的物理运动。
            这种方法广泛应用于化学、物理、生物和材料科学领域。
            在分子动力学模拟中，牛顿运动方程被数值积分以产生原子轨迹。
            常用的积分算法包括Verlet算法、Velocity Verlet算法和Leap-frog算法。
            ''',
            'source': 'molecular_dynamics_intro'
        },
        {
            'id': 'doc_002', 
            'content': '''
            Gaussian是一款广泛使用的量子化学计算软件。
            它可以用于计算分子结构、振动频率、热力学性质等。
            常见的计算方法包括HF、DFT、MP2、CCSD等。
            DFT（密度泛函理论）是目前应用最广泛的量子化学计算方法。
            ''',
            'source': 'gaussian_software'
        },
        {
            'id': 'doc_003',
            'content': '''
            计算化学是一种利用计算机模拟和研究化学问题的学科。
            它结合了化学理论、数学方法和计算机技术。
            主要分支包括分子力学、量子化学、分子动力学、蒙特卡洛模拟等。
            计算化学在药物设计、材料科学、环境科学等领域发挥着重要作用。
            ''',
            'source': 'computational_chemistry_intro'
        }
    ]
    
    # 分块
    chunker = TextChunker(chunk_size=200, overlap=30)
    chunks = chunker.chunk_documents(documents)
    
    # 转换为字典列表
    chunk_dicts = [
        {
            'content': c.content,
            'chunk_id': c.chunk_id,
            'source': c.source,
            'position': c.position,
            'char_count': c.char_count
        }
        for c in chunks
    ]
    
    # 构建索引
    indexer = VectorIndexer()
    indexer.build_index(chunk_dicts)
    indexer.save_index("chem_kb_demo")
    
    print("\n=== 索引构建完成 ===")
    print(f"总向量数: {indexer.index.ntotal}")
    print(f"元数据数量: {len(indexer.metadata)}")


if __name__ == "__main__":
    build_demo()
