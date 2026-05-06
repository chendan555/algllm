import requests
import os
import re
import json
import time

# ===== 配置 =====
LLAMAFILE_URL = "http://127.0.0.1:8080/v1/chat/completions"
WIKI_DIR = r"D:\ai\llmwikiData\test\test\wiki"
CHUNK_SIZE = 400          # 每个片段 400 字符
CHUNK_OVERLAP = 80        # 片段间重叠 80 字符
TOP_K = 3                 # 每次检索最相关的 3 个片段
MAX_CONTEXT_CHARS = 6000  # 送给模型的最大上下文字符数


# ==========================================
# 第一部分：加载 Wiki 文件并切片
# ==========================================
class WikiLoader:
    def __init__(self, wiki_dir):
        self.wiki_dir = wiki_dir
        self.chunks = []
        self.load()

    def load(self):
        """加载所有 .md 文件并切片"""
        self.chunks = []
        file_count = 0

        for root, dirs, files in os.walk(self.wiki_dir):
            for f in files:
                if f.endswith(".md"):
                    path = os.path.join(root, f)
                    with open(path, "r", encoding="utf-8") as fp:
                        content = fp.read()

                    # 获取相对路径作为分类
                    rel_path = os.path.relpath(path, self.wiki_dir)
                    parts = self._split_text(content, rel_path)
                    self.chunks.extend(parts)
                    file_count += 1

        print(f"已加载 {file_count} 个 Wiki 文件，切分为 {len(self.chunks)} 个片段")

    def _split_text(self, text, source):
        """将文本按段落切分为小片段"""
        chunks = []
        paragraphs = text.split("\n\n")
        current = ""

        for para in paragraphs:
            if len(current) + len(para) > CHUNK_SIZE and current:
                chunks.append({
                    "text": current.strip(),
                    "source": source,
                    "keywords": self._extract_keywords(current)
                })
                current = current[-CHUNK_OVERLAP:] + "\n\n" + para
            else:
                current += "\n\n" + para

        if current.strip():
            chunks.append({
                "text": current.strip(),
                "source": source,
                "keywords": self._extract_keywords(current)
            })

        return chunks

    def _extract_keywords(self, text):
        """提取关键词用于检索"""
        # 提取中文词（2字以上）
        cn_words = set(re.findall(r'[\u4e00-\u9fff]{2,}', text))
        # 提取英文/数字词
        en_words = set(re.findall(r'[a-zA-Z0-9\-]+', text.lower()))
        # 提取指标编号（如 CE-001-01）
        codes = set(re.findall(r'[A-Z]{2,}-\d+(?:-\d+)*', text))
        return cn_words | en_words | codes


# ==========================================
# 第二部分：检索引擎
# ==========================================
class WikiSearcher:
    def __init__(self, chunks):
        self.chunks = chunks

    def search(self, question, top_k=TOP_K):
        """关键词匹配检索"""
        # 从问题中提取关键词
        cn_keywords = re.findall(r'[\u4e00-\u9fff]{2,}', question)
        en_keywords = re.findall(r'[a-zA-Z0-9\-]+', question.lower())
        codes = re.findall(r'[A-Z]{2,}-\d+(?:-\d+)*', question)
        keywords = cn_keywords + en_keywords + codes

        if not keywords:
            return []

        # 计算每个片段的相关度分数
        scored = []
        for i, chunk in enumerate(self.chunks):
            score = 0
            for kw in keywords:
                # 在文本中出现
                count = chunk["text"].count(kw)
                score += count * 2
                # 在关键词列表中出现
                if kw in chunk["keywords"]:
                    score += 1
                # 在文件名中出现（权重更高）
                if kw in chunk["source"]:
                    score += 3
            if score > 0:
                scored.append((score, i))

        # 按分数排序，取 top_k
        scored.sort(reverse=True)
        results = []
        for score, idx in scored[:top_k]:
            results.append({
                "score": score,
                "source": self.chunks[idx]["source"],
                "text": self.chunks[idx]["text"]
            })

        return results


# ==========================================
# 第三部分：LLM 问答
# ==========================================
class WikiQA:
    def __init__(self, wiki_dir):
        print("=" * 50)
        print("正在初始化装备评估知识库 RAG 系统...")
        print("=" * 50)

        self.loader = WikiLoader(wiki_dir)
        self.searcher = WikiSearcher(self.loader.chunks)

        # 测试 llamafile 连接
        self._test_connection()

        print("初始化完成！\n")

    def _test_connection(self):
        """测试 llamafile 是否在运行"""
        try:
            resp = requests.get(
                "http://127.0.0.1:8080/v1/models",
                timeout=5
            )
            models = resp.json()
            print(f"llamafile 连接成功，可用模型：")
            for m in models.get("data", []):
                print(f"  - {m['id']}")
        except Exception as e:
            print(f"警告：无法连接 llamafile ({e})")
            print("请确保 llamafile 已启动：")
            print("  .\\llamafile-0.10.exe -m .\\qwen2.5-7b-instruct-q2_k.gguf -c 16384 --host 127.0.0.1 --port 8080")

    def ask(self, question, show_sources=True):
        """提问并回答"""
        start_time = time.time()

        # 1. 检索相关片段
        results = self.searcher.search(question)

        if not results:
            print(f"\n问: {question}")
            print("答: 未在知识库中找到相关信息。")
            return None

        # 2. 拼接上下文（控制总长度）
        context_parts = []
        total_len = 0
        for r in results:
            if total_len + len(r["text"]) > MAX_CONTEXT_CHARS:
                break
            context_parts.append(f"[来源: {r['source']}]\n{r['text']}")
            total_len += len(r["text"])

        context = "\n\n---\n\n".join(context_parts)

        # 3. 显示检索结果
        if show_sources:
            print(f"\n检索到 {len(context_parts)} 个相关片段：")
            for r in results[:len(context_parts)]:
                print(f"  [{r['score']}分] {r['source']}")

        # 4. 调用本地模型
        try:
            resp = requests.post(
                LLAMAFILE_URL,
                headers={"Content-Type": "application/json"},
                json={
                    "model": "Qwen3.5-9B",
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "你是装备评估指标数据知识库助手。\n"
                                "请严格根据参考资料回答问题。\n"
                                "如果资料中没有相关信息，请说明。\n"
                                "回答要简洁准确。\n\n"
                                f"参考资料：\n{context}"
                            )
                        },
                        {"role": "user", "content": question}
                    ],
                    "temperature": 0.3,
                    "max_tokens": 1024
                },
                timeout=300
            )

            data = resp.json()
            if "error" in data:
                print(f"\nAPI错误: {data['error']}")
                return None

            answer = data["choices"][0]["message"]["content"]
            elapsed = time.time() - start_time

            print(f"\n{'='*50}")
            print(f"问: {question}")
            print(f"{'='*50}")
            print(f"答: {answer}")
            print(f"{'='*50}")
            print(f"耗时: {elapsed:.1f}秒")
            return answer

        except requests.exceptions.Timeout:
            print("错误：请求超时，模型处理时间过长")
            return None
        except Exception as e:
            print(f"错误: {e}")
            return None

    def chat(self):
        """交互式问答循环"""
        print("\n装备评估知识库 RAG 问答系统")
        print("输入问题进行查询，输入 'quit' 退出")
        print("-" * 50)

        while True:
            question = input("\n你的问题: ").strip()
            if not question:
                continue
            if question.lower() in ["quit", "exit", "q", "退出"]:
                print("再见！")
                break
            self.ask(question)


# ==========================================
# 主程序
# ==========================================
if __name__ == "__main__":

    # 初始化 RAG 系统
    rag = WikiQA(WIKI_DIR)

    # ===== 方式一：单次提问 =====
    rag.ask("我现在需要评估YJ-18的装备性能帮我推荐一套指标")
    # rag.ask("可靠性指标MTBF的优秀标准是多少？")
    # rag.ask("ADC效能评估法的计算公式是什么？")

    # ===== 方式二：交互式问答 =====
    # rag.chat()
