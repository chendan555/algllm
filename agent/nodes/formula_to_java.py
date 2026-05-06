from openai import OpenAI
from config.settings import DEEPSEEK_API_KEY

client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url="https://api.deepseek.com")

def convert_formula_to_java(state: dict) -> dict:
    """
    将数学公式文本转换为Java代码
    """
    formula_text = state.get("formula_text")

    if not formula_text or formula_text == "未识别到公式":
        return {
            **state,
            "error": "没有有效的公式可以转换"
        }

    try:
        prompt = f"""请将以下数学公式转换为Java代码。

公式: {formula_text}

要求:
1. 生成一个完整的Java方法，方法签名: public String javaRun(String param)
2. 使用JSON.parseObject将param解析为Map
3. 从Map中提取公式所需的变量（变量名作为key）
4. 如果公式包含求和符号(∑或sum)，使用循环遍历计算
5. 如果公式包含数组变量如a_i, b_i等，从Map中获取数组（如"a"对应double[]）
6. 返回JSON格式的结果
7. 只返回Java代码，不要包含markdown代码块标记
8. 使用标准Java语法

示例:
公式: ∑(i=1 to n) (a_i + b_i)
生成:
public String javaRun(String param) {{
    Map map = JSON.parseObject(param, Map.class);
    Object nObj = map.get("n");
    Object aObj = map.get("a");
    Object bObj = map.get("b");
    int n = Integer.parseInt(nObj.toString());
    double[] a = ((List<?>) aObj).stream().mapToDouble(o -> Double.parseDouble(o.toString())).toArray();
    double[] b = ((List<?>) bObj).stream().mapToDouble(o -> Double.parseDouble(o.toString())).toArray();
    double result = 0;
    for (int i = 0; i < n; i++) {{
        result += a[i] + b[i];
    }}
    HashMap<String, Object> mapResult = new HashMap<>();
    mapResult.put("result", result);
    return JSON.toJSONString(mapResult);
}}

公式: a + b
生成:
public String javaRun(String param) {{
    Map map = JSON.parseObject(param, Map.class);
    Object aObj = map.get("a");
    Object bObj = map.get("b");
    Double a = Double.parseDouble(aObj.toString());
    Double b = Double.parseDouble(bObj.toString());
    Double result = a + b;
    HashMap<String, Object> mapResult = new HashMap<>();
    mapResult.put("result", result);
    return JSON.toJSONString(mapResult);
}}

公式: n * (n + 1) / 2
生成:
public String javaRun(String param) {{
    Map map = JSON.parseObject(param, Map.class);
    Object nObj = map.get("n");
    Double n = Double.parseDouble(nObj.toString());
    Double result = n * (n + 1) / 2;
    HashMap<String, Object> mapResult = new HashMap<>();
    mapResult.put("result", result);
    return JSON.toJSONString(mapResult);
}}
"""

        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "user", "content": prompt}
            ],
            max_tokens=800,
            temperature=0
        )

        java_code = response.choices[0].message.content.strip()
        return {
            **state,
            "java_code": java_code,
            "error": None
        }

    except Exception as e:
        return {
            **state,
            "error": f"Java代码生成异常: {str(e)}"
        }
