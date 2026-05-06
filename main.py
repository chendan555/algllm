import os
from agent.graph import run_formula_agent

def main():
    print("=" * 60)
    print("公式识别转Java代码 Agent")
    print("=" * 60)

    image_path = input("\n请输入图片路径（或直接回车使用默认测试）: ").strip()

    if not image_path:
        print("使用内置测试...")
        result = run_formula_agent(
            image_path=None,
            param='{"a": 10, "b": 3}'
        )
    else:
        if not os.path.exists(image_path):
            print(f"错误: 文件不存在 - {image_path}")
            return

        param = input("请输入参数JSON（默认: {\"a\": 10, \"b\": 3}）: ").strip()
        if not param:
            param = '{"a": 10, "b": 3}'

        result = run_formula_agent(
            image_path=image_path,
            param=param
        )

    print("\n" + "=" * 60)
    print("执行结果:")
    print("=" * 60)
    print(f"公式文本: {result.get('formula_text')}")
    print(f"Java代码: {result.get('java_code')}")
    print(f"执行结果: {result.get('execution_result')}")
    if result.get('error'):
        print(f"错误: {result.get('error')}")
    print("=" * 60)

if __name__ == "__main__":
    main()
