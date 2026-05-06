import os
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END

DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "sk-da6a4f7298e84d99b2da087afbbc8c9a")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "sk-e327b4399e354713aa327f84fccf2f1c")
