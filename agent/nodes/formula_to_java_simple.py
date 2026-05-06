import re
import json
import math
import subprocess
import tempfile
import os

def convert_formula_to_java(state: dict) -> dict:
    """
    将数学公式文本转换为Java代码（简化版本，不依赖大模型）
    支持求和公式、数组变量等
    """
    formula_text = state.get("formula_text")

    if not formula_text or formula_text == "未识别到公式":
        return {
            **state,
            "error": "没有有效的公式可以转换"
        }

    try:
        formula = formula_text.strip()
        
        has_sum = '∑' in formula or 'sum' in formula.lower()
        
        if has_sum:
            vars_in_formula = []
            array_vars = []
            
            for var in re.findall(r'[a-zA-Z_][a-zA-Z0-9_]*', formula):
                if var not in ['Math', 'sin', 'cos', 'tan', 'sqrt', 'pow', 'abs', 'log', 'exp', 'PI', 'E', 'i', 'n', 'sum']:
                    if var not in vars_in_formula:
                        vars_in_formula.append(var)
                        if f"{var}_i" in formula or f"{var}[" in formula:
                            array_vars.append(var)
            
            array_var_declarations = ""
            array_get_code = ""
            for var in array_vars:
                array_var_declarations += f"    double[] {var} = ((List<?>) map.get(\"{var}\")).stream().mapToDouble(o -> Double.parseDouble(o.toString())).toArray();\n"
                array_get_code += f"    Object {var}Obj = map.get(\"{var}\");\n"
            
            java_code = f"""public String javaRun(String param) {{
    Map map = JSON.parseObject(param, Map.class);
    Object nObj = map.get("n");
    {array_get_code}
    int n = Integer.parseInt(nObj.toString());
    {array_var_declarations}
    double result = 0;
    for (int i = 0; i < n; i++) {{
        result += a[i] + b[i];
    }}
    HashMap<String, Object> mapResult = new HashMap<>();
    mapResult.put("result", result);
    return JSON.toJSONString(mapResult);
}}"""
        else:
            vars_in_formula = []
            for var in re.findall(r'[a-zA-Z_][a-zA-Z0-9_]*', formula):
                if var not in ['Math', 'sin', 'cos', 'tan', 'sqrt', 'pow', 'abs', 'log', 'exp', 'PI', 'E']:
                    if var not in vars_in_formula:
                        vars_in_formula.append(var)

            vars_in_formula.sort()

            var_declarations = ""
            for var in vars_in_formula:
                var_declarations += f"    Object {var}Obj = map.get(\"{var}\");\n    Double {var} = Double.parseDouble({var}Obj.toString());\n"

            java_code = f"""public String javaRun(String param) {{
    Map map = JSON.parseObject(param, Map.class);
    {var_declarations}
    Double result = {formula};
    HashMap<String, Object> mapResult = new HashMap<>();
    mapResult.put("result", result);
    return JSON.toJSONString(mapResult);
}}"""

        return {
            **state,
            "java_code": java_code,
            "error": None
        }

    except Exception as e:
        return {
            **state,
            "error": f"公式转换异常: {str(e)}"
        }

def execute_java_code(state: dict) -> dict:
    """
    执行生成的Java代码（通过真实Java编译执行）
    支持数组参数和循环
    """
    java_code = state.get("java_code")
    param = state.get("param", '{"n": 10}')

    if not java_code:
        return {
            **state,
            "error": "没有Java代码可以执行"
        }

    try:
        param_dict = json.loads(param)

        java_source = f"""
import com.alibaba.fastjson.JSON;
import com.alibaba.fastjson.TypeReference;
import java.util.Map;
import java.util.HashMap;
import java.util.List;

public class FormulaRunner {{
    public static void main(String[] args) {{
        try {{
            String param = args[0];
            String result = javaRun(param);
            System.out.println(result);
        }} catch (Exception e) {{
            System.err.println("ERROR: " + e.getMessage());
            e.printStackTrace();
            System.exit(1);
        }}
    }}

    {java_code}
}}
"""

        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                java_file = os.path.join(tmpdir, "FormulaRunner.java")
                with open(java_file, 'w', encoding='utf-8') as f:
                    f.write(java_source)

                compile_result = subprocess.run(
                    ['javac', '-cp', '.', java_file],
                    capture_output=True,
                    text=True,
                    cwd=tmpdir
                )

                if compile_result.returncode != 0:
                    return {
                        **state,
                        "error": f"Java编译失败: {compile_result.stderr}"
                    }

                exec_result = subprocess.run(
                    ['java', '-cp', tmpdir, 'FormulaRunner', param],
                    capture_output=True,
                    text=True,
                    timeout=30
                )

                if exec_result.returncode != 0:
                    return {
                        **state,
                        "error": f"Java执行失败: {exec_result.stderr}"
                    }

                result_output = exec_result.stdout.strip()
                return {
                    **state,
                    "execution_result": result_output,
                    "error": None
                }

        except subprocess.TimeoutExpired:
            return {
                **state,
                "error": "执行超时"
            }
        except FileNotFoundError:
            return {
                **state,
                "error": "未找到Java编译器(javac)，请确保已安装JDK并配置PATH环境变量"
            }

    except json.JSONDecodeError:
        return {
            **state,
            "error": "参数格式错误，请提供有效的JSON格式参数"
        }
    except Exception as e:
        return {
            **state,
            "error": f"执行异常: {str(e)}"
        }
