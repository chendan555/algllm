import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uvicorn

app = FastAPI(title="Formula to Java Agent", description="识别图片公式并转换为Java代码的LangGraph Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")

class RunRequest(BaseModel):
    param: str = '{"a": 10, "b": 3}'

class ManualRequest(BaseModel):
    formula: str
    param: str

@app.get("/")
async def root():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"), media_type="text/html")

@app.post("/run")
async def run_agent(
    image: UploadFile = File(...),
    param: str = Form('{"a": 10, "b": 3}')
):
    try:
        from agent.nodes.image_reader import recognize_formula_from_image
        from agent.nodes.formula_to_java import convert_formula_to_java
        from agent.nodes.formula_to_java_simple import execute_java_code

        image_data = await image.read()

        state = {"image_data": image_data}
        result = recognize_formula_from_image(state)

        if result.get("error"):
            return JSONResponse(content={
                "formula_text": result.get("formula_text"),
                "java_code": None,
                "execution_result": None,
                "error": result.get("error")
            })

        result2 = convert_formula_to_java(result)

        if result2.get("error"):
            return JSONResponse(content={
                "formula_text": result.get("formula_text"),
                "java_code": None,
                "execution_result": None,
                "error": result2.get("error")
            })

        result3 = execute_java_code({"java_code": result2.get("java_code"), "param": param})

        return JSONResponse(content={
            "formula_text": result.get("formula_text"),
            "java_code": result2.get("java_code"),
            "execution_result": result3.get("execution_result"),
            "error": result3.get("error")
        })

    except Exception as e:
        import traceback
        return JSONResponse(content={
            "error": str(e),
            "traceback": traceback.format_exc()
        }, status_code=500)

@app.post("/run_manual")
async def run_agent_manual(request: ManualRequest):
    try:
        from agent.nodes.formula_to_java_simple import convert_formula_to_java, execute_java_code

        formula_text = request.formula
        param = request.param

        state = {"formula_text": formula_text}
        result = convert_formula_to_java(state)

        if result.get("error"):
            return JSONResponse(content={
                "formula_text": formula_text,
                "java_code": None,
                "execution_result": None,
                "error": result.get("error")
            })

        result_with_param = {"java_code": result.get("java_code"), "param": param}
        final_result = execute_java_code(result_with_param)

        return JSONResponse(content={
            "formula_text": formula_text,
            "java_code": final_result.get("java_code"),
            "execution_result": final_result.get("execution_result"),
            "error": final_result.get("error")
        })

    except Exception as e:
        import traceback
        return JSONResponse(content={
            "error": str(e),
            "traceback": traceback.format_exc()
        }, status_code=500)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
