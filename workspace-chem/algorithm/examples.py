"""
检索示例 - Search Examples
计算化学知识库问答系统

演示如何使用语义检索功能
"""

import os
import sys

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faiss_index import VectorIndexer
from faiss_search import SemanticSearcher, SearchResultFormatter
from chunking import TextChunker


class ChemKnowledgeBase:
    """化学知识库主类"""
    
    def __init__(self, index_name: str = "chem_kb"):
        self.index_name = index_name
        self.indexer = None
        self.searcher = SemanticSearcher(index_name=index_name)
    
    def build_index(self, documents: list):
        """构建知识库索引"""
        # 分块
        chunker = TextChunker()
        chunks = chunker.chunk_documents(documents)
        
        # 转换为字典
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
        self.indexer = VectorIndexer()
        self.indexer.build_index(chunk_dicts)
        self.indexer.save_index(self.index_name)
        
        # 重新加载搜索器
        self.searcher = SemanticSearcher(index_name=self.index_name)
    
    def search(self, query: str, top_k: int = 5, filters: dict = None):
        """检索知识库"""
        return self.searcher.search(query, top_k=top_k, filters=filters)


def example_basic_search():
    """基础检索示例"""
    print("\n" + "="*60)
    print("示例1: 基础语义检索")
    print("="*60)
    
    # 创建知识库（如果索引不存在）
    kb = ChemKnowledgeBase("chem_kb_demo")
    
    # 执行检索
    results = kb.search("分子动力学模拟原理")
    
    # 格式化输出
    print(SearchResultFormatter.format_results(results))


def example_filtered_search():
    """过滤检索示例"""
    print("\n" + "="*60)
    print("示例2: 按来源过滤检索")
    print("="*60)
    
    kb = ChemKnowledgeBase("chem_kb_demo")
    
    # 只在特定来源中搜索
    results = kb.search("计算方法", top_k=3)
    
    print(SearchResultFormatter.format_results(results))


def example_batch_search():
    """批量检索示例"""
    print("\n" + "="*60)
    print("示例3: 批量查询")
    print("="*60)
    
    queries = [
        "分子动力学",
        "量子化学",
        "密度泛函理论",
        "Gaussian软件",
        "计算化学应用"
    ]
    
    kb = ChemKnowledgeBase("chem_kb_demo")
    
    for query in queries:
        results = kb.search(query, top_k=2)
        print(f"\n查询: {query}")
        print(f"找到 {len(results)} 个结果")
        for r in results:
            print(f"  - {r.get('source')}: {r.get('score'):.4f}")


def example_build_new_index():
    """构建新索引示例"""
    print("\n" + "="*60)
    print("示例4: 构建新索引")
    print("="*60)
    
    # 示例文档数据
    documents = [
        {
            'id': 'doc_gau_001',
            'content': '''
            Gaussian 16 是一款功能强大的量子化学计算软件。
            主要功能包括：分子结构优化、频率计算、分子轨道分析、
            反应路径搜索、激发态计算等。常用方法有DFT、B3LYP、
            MP2、CCSD(T)等。基组方面常用6-31G(d)、cc-pVTZ等。
            ''',
            'source': 'gaussian'
        },
        {
            'id': 'doc_gau_002',
            'content': '''
            在Gaussian中进行过渡态搜索时，需要使用opt=calcfc或
            opt=calcall进行频率计算确认。使用QST2或QST3方法
            可以搜索反应路径。IRC分析可以验证过渡态连接的反应物
            和产物。计算完成后要检查虚频数目和结构合理性。
            ''',
            'source': 'gaussian'
        },
        {
            'id': 'doc_md_001',
            'content': '''
            分子动力学模拟（MD）在GROMACS或LAMMPS中进行。
            模拟步骤包括：能量最小化、NVT平衡、NPT平衡、
            生产运行。常用力场有AMBER、CHARMM、OPLS。
            分析工具包括：RMSD、RMSF、氢键分析、RDF、
            主成分分析等。模拟温度和压力控制分别使用
            thermostat和barostat。
            ''',
            'source': 'molecular_dynamics'
        },
        {
            'id': 'doc_dft_001',
            'content': '''
            密度泛函理论（DFT）是目前应用最广泛的量子化学计算方法。
            常用泛函包括B3LYP、PBE0、M06-2X、ωB97X-D等。
            混合泛函通常比纯泛函更准确但计算成本更高。
            DFT可以计算分子结构、振动频率、反应能、活化能、
            光谱性质、溶剂化效应等。基组选择要平衡精度和效率。
            ''',
            'source': 'dft'
        }
    ]
    
    # 构建索引
    kb = ChemKnowledgeBase("chem_kb_new")
    kb.build_index(documents)
    
    print("新索引构建完成！")
    
    # 测试检索
    results = kb.search("Gaussian过渡态搜索")
    print(SearchResultFormatter.format_results(results))


if __name__ == "__main__":
    # 运行所有示例
    example_basic_search()
    example_filtered_search()
    example_batch_search()
    # example_build_new_index()  # 取消注释以构建新索引
