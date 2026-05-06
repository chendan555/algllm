import dashscope
from PIL import Image as PILImage
import io
import base64
from config.settings import DASHSCOPE_API_KEY

dashscope.api_key = DASHSCOPE_API_KEY

def recognize_formula_from_image(state: dict) -> dict:
    """
    使用千问视觉模型识别图片中的数学公式
    """
    image_path = state.get("image_path")
    image_data = state.get("image_data")

    try:
        if image_path:
            with open(image_path, "rb") as f:
                image_bytes = f.read()
            pil_image = PILImage.open(image_path)
        elif image_data:
            pil_image = PILImage.open(io.BytesIO(image_data))
            image_bytes = image_data
        else:
            return {
                **state,
                "error": "未提供图片数据"
            }

        prompt = """请识别这张图片中的数学公式，将其转换为标准的数学表达式文本。
请只返回公式本身，不要包含其他解释。如果图片中没有数学公式，请返回"未识别到公式"。"""

        image_base64 = base64.b64encode(image_bytes).decode("utf-8")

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
            model="qwen3.5-omni-plus-2026-03-15",
            messages=messages
        )

        if response.status_code == 200:
            if response.output and hasattr(response.output, 'choices') and response.output.choices:
                first_choice = response.output.choices[0]
                if first_choice and hasattr(first_choice, 'message') and first_choice.message:
                    message = first_choice.message
                    if hasattr(message, 'content'):
                        content_list = message.content
                        if content_list and isinstance(content_list, list) and len(content_list) > 0:
                            first_content = content_list[0]
                            if isinstance(first_content, dict):
                                if "text" in first_content:
                                    formula_text = first_content["text"].strip()
                                    if formula_text:
                                        return {
                                            **state,
                                            "formula_text": formula_text,
                                            "error": None
                                        }
                                    else:
                                        return {
                                            **state,
                                            "error": "识别结果为空"
                                        }
                                elif "image_url" in first_content:
                                    return {
                                        **state,
                                        "error": "模型返回了图片而非文字，请确认使用的是视觉模型而非图像生成模型"
                                    }
                                else:
                                    return {
                                        **state,
                                        "error": f"响应包含未知字段: {first_content}"
                                    }
                            else:
                                return {
                                    **state,
                                    "error": f"content项不是字典: {type(first_content)}"
                                }
                        else:
                            return {
                                **state,
                                "error": f"content列表为空"
                            }
                    else:
                        return {
                            **state,
                            "error": f"message没有content属性"
                        }
                else:
                    return {
                        **state,
                        "error": f"choice没有message属性"
                    }
            else:
                return {
                    **state,
                    "error": f"缺少output或choices"
                }
        else:
            return {
                **state,
                "error": f"公式识别失败: {response.message}"
            }

    except Exception as e:
        import traceback
        return {
            **state,
            "error": f"公式识别异常: {str(e)}\n{traceback.format_exc()}"
        }
