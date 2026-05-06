import subprocess
import tempfile
import os
import json
import re

def execute_java_code(state: dict) -> dict:
    """
    执行生成的Java代码

    Args:
        state: 包含java_code和param的状态字典

    Returns:
        更新后的状态，包含execution_result
    """
    java_code = state.get("java_code")
    param = state.get("param", '{"n": 10}')

    if not java_code:
        return {
            **state,
            "error": "没有Java代码可以执行"
        }

    try:
        java_code = java_code.strip()

        param_dict = json.loads(param)

        code_match = re.search(r'(?:private|public)\s+static\s+double\s+calculate\s*\(([^)]+)\)\s*\{([^}]+)\}', java_code, re.DOTALL)
        if code_match:
            params_str = code_match.group(1).strip()
            body_content = code_match.group(2).strip()

            param_names = []
            if params_str:
                param_parts = params_str.split(",")
                for part in param_parts:
                    part = part.strip()
                    if part:
                        match = re.search(r'double\s+(\w+)', part)
                        if match:
                            param_names.append(match.group(1))

            local_vars = {}
            for name in param_names:
                if name in param_dict:
                    local_vars[name] = float(param_dict[name])
                else:
                    return {
                        **state,
                        "error": f"缺少参数: {name}"
                    }

            return_statement = re.search(r'return\s+(.+?)\s*;', body_content)
            if return_statement:
                expression = return_statement.group(1).strip()

                expression = expression.replace("Math.", "")

                result = eval(expression, {"__builtins__": {}}, local_vars)

                return {
                    **state,
                    "execution_result": json.dumps({"result": result}, ensure_ascii=False),
                    "error": None
                }
            else:
                return {
                    **state,
                    "error": "无法找到return语句"
                }
        else:
            return {
                **state,
                "error": "无法解析Java代码中的calculate方法"
            }

    except json.JSONDecodeError:
        return {
            **state,
            "error": "参数格式错误，请提供有效的JSON格式参数"
        }
    except Exception as e:
        return {
            **state,
            "error": f"Java代码执行异常: {str(e)}"
        }
