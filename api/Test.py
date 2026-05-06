import requests
import os

API_KEY = "sk-24feb6a9506c4e058fb0cabb1edfb84e"
API_URL = "https://api.deepseek.com/v1/chat/completions"

# 读取装备评估知识库
wiki_dir = r"D:\ai\llmwikiData\test\test\wiki"  # 改成你的装备 wiki 目录
knowledge = ""

for root, dirs, files in os.walk(wiki_dir):
    for f in files:
        if f.endswith(".md"):
            path = os.path.join(root, f)
            with open(path, "r", encoding="utf-8") as fp:
                content = fp.read()
                knowledge += f"\n\n## {f}\n{content}"

print(f"已加载知识库，共 {len(knowledge)} 字符")
print(f"共加载 {len([f for f in files if f.endswith('.md')])} 个 Wiki 页面")

# 知识库太大时的处理
MAX_CONTEXT = 50000  # DeepSeek 约 50K 字符安全上限
if len(knowledge) > MAX_CONTEXT:
    print(f"警告：知识库 {len(knowledge)} 字符超过上限 {MAX_CONTEXT}，将截断")
    knowledge = knowledge[:MAX_CONTEXT]


def ask(question):
    resp = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": "deepseek-chat",
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "你是装备评估指标数据知识库助手。\n"
                        "请严格根据以下知识库内容回答问题。\n"
                        "如果知识库中没有相关信息，请明确说明。\n"
                        "回答时请引用具体的指标编号、标准编号或数据来源。\n\n"
                        f"知识库内容：\n{knowledge}"
                    )
                },
                {"role": "user", "content": question}
            ],
            "temperature": 0.3,  # 装备评估用低温度，回答更准确
            "max_tokens": 2048
        },
        timeout=60
    )

    data = resp.json()
    if "error" in data:
        print(f"\nAPI错误: {data['error']}")
        return None

    answer = data["choices"][0]["message"]["content"]
    print(f"\n{'='*50}")
    print(f"问: {question}")
    print(f"{'='*50}")
    print(f"答: {answer}")
    print(f"{'='*50}")
    return answer


# 测试：装备评估相关问题
ask("我现在需要评估YJ-18的装备性能帮我推荐一套指标")
# ask("ADC效能评估法的计算公式是什么？")
# ask("GJB 899A标准的核心要求是什么？")
# ask("某型主战坦克效能评估案例中的综合效能值是多少？")
# ask("可靠性指标MTBF的优秀标准是多少？")
# ask("TOPSIS法和AHP法有什么区别？")
