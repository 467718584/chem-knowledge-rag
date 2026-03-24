"""
RAG问答示例 - 展示问题和答案格式

本文件展示计算化学知识库问答系统的使用方式和输出格式
"""

# ===== 示例问题 =====

EXAMPLE_QUESTIONS = [
    {
        "id": 1,
        "question": "什么是DFT计算中的B3LYP泛函？",
        "category": "量子化学",
        "keywords": ["DFT", "B3LYP", "泛函"]
    },
    {
        "id": 2,
        "question": "Gaussian软件中如何优化分子结构？",
        "category": "软件使用",
        "keywords": ["Gaussian", "结构优化", "Opt"]
    },
    {
        "id": 3,
        "question": "分子动力学模拟中如何设置温度和压力？",
        "category": "分子动力学",
        "keywords": ["MD", "温度", "压力", "NPT"]
    },
    {
        "id": 4,
        "question": "VASP计算中如何设置截断能ECUT？",
        "category": "第一性原理",
        "keywords": ["VASP", "截断能", "ENCUT"]
    },
    {
        "id": 5,
        "question": "什么是基组重叠误差(BSSE)？如何校正？",
        "category": "量子化学",
        "keywords": ["BSSE", "基组", "Counterpoise"]
    }
]


# ===== 示例答案格式 =====

EXAMPLE_ANSWER_FORMAT = """
【答案】
B3LYP是目前最广泛使用的密度泛函理论(DFT)泛函之一。

【详细说明】
1. B3LYP的含义 - B3LYP是"Becke 3-parameter Lee-Yang-Parr"的缩写，是一种混合泛函。它结合了Hartree-Fock交换能与DFT交换-相关能的贡献。
   [来源1]

2. B3LYP的特点 - 该泛函在计算精度和计算成本之间取得了良好平衡，特别适用于有机分子的几何结构和能量计算。
   [来源1][来源3]

3. 参数设置 - B3LYP泛函通常与6-31G(d)或6-311++G(d,p)等基组配合使用。
   [来源2]

【参考来源】
[1] 量子化学基础 - DFT方法与B3LYP泛函介绍
    摘要: 详细介绍密度泛函理论的发展历程和B3LYP泛函的原理...
    链接: https://example.com/dft-b3lyp

[2] Gaussian软件用户手册 - 基组选择指南
    摘要: 常用基组与泛函的组合建议...
    链接: https://example.com/gaussian-basisset

[3] Computational Chemistry Journal, 2020 - Benchmark of DFT Functionals
    摘要: 不同DFT泛函的性能基准测试...
    链接: https://example.com/dft-benchmark
"""


# ===== 实际使用示例 =====

def show_usage_example():
    """展示代码使用方式"""
    
    print("""
# ===== RAG问答系统使用示例 =====

# 方式1: 直接使用RAGPipeline
from ai.rag_answer import RAGPipeline

# 初始化
rag = RAGPipeline()

# 提问
question = "什么是B3LYP泛函？"
result = rag.answer(question)

# 查看结果
print(result["answer"])           # 答案文本
print(result["sources"])          # 来源列表

# 方式2: 获取格式化的最终答案
formatted_answer = rag.answer_with_sources(question)
print(formatted_answer)


# ===== 输出格式说明 =====

# result 字典包含以下字段:
{
    "question": str,           # 用户问题
    "answer": str,             # LLM生成的答案
    "sources": [               # 来源列表
        {
            "index": int,      # 来源编号
            "title": str,      # 来源标题
            "content": str,    # 内容摘要
            "url": str,        # 原文链接
            "score": float     # 相似度得分
        }
    ],
    "used_rag": bool,          # 是否使用RAG
    "source_count": int        # 来源数量
}
""")


# ===== 运行示例 =====

if __name__ == "__main__":
    print("=" * 60)
    print("示例问题列表:")
    print("=" * 60)
    for q in EXAMPLE_QUESTIONS:
        print(f"\n[{q['id']}] {q['question']}")
        print(f"    分类: {q['category']}")
        print(f"    关键词: {', '.join(q['keywords'])}")
    
    print("\n" + "=" * 60)
    print("答案格式示例:")
    print("=" * 60)
    print(EXAMPLE_ANSWER_FORMAT)
    
    print("=" * 60)
    print("代码使用方式:")
    print("=" * 60)
    show_usage_example()
