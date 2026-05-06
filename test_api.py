import dashscope
import base64
import os

dashscope.api_key = "sk-da6a4f7298e84d99b2da087afbbc8c9a"

def test_qwen_api():
    test_image_path = "test_formula.png"
    
    if not os.path.exists(test_image_path):
        print(f"测试图片不存在: {test_image_path}")
        return
    
    with open(test_image_path, "rb") as f:
        image_bytes = f.read()
    
    image_base64 = base64.b64encode(image_bytes).decode("utf-8")
    
    prompt = """请识别这张图片中的数学公式，将其转换为标准的数学表达式文本。
请只返回公式本身，不要包含其他解释。如果图片中没有数学公式，请返回"未识别到公式"。"""
    
    try:
        from dashscope import MultiModalConversation
        messages = [
            {
                "role": "user",
                "content": [
                    {"image": f"data:image/jpeg;base64,{image_base64}"},
                    {"text": prompt}
                ]
            }
        ]
        
        response = dashscope.MultiModalConversation.call(
            model="qwen-vl-plus",
            messages=messages
        )
        
        print(f"状态码: {response.status_code}")
        print(f"响应: {response}")
        
        if response.status_code == 200:
            print(f"output: {response.output}")
            if response.output and response.output.choices:
                print(f"choices: {response.output.choices}")
                first_choice = response.output.choices[0]
                print(f"first_choice: {first_choice}")
                if first_choice and first_choice.message:
                    print(f"message: {first_choice.message}")
                    print(f"content: {first_choice.message.content}")
                    
    except Exception as e:
        import traceback
        print(f"错误: {e}")
        print(traceback.format_exc())

if __name__ == "__main__":
    test_qwen_api()
