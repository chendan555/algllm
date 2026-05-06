from typing import TypedDict, Annotated, Optional
from langgraph.graph import StateGraph, END, MessageGraph
from PIL import Image
import io
import json
import re

def add_messages(left, right):
    return left + right

class AgentState(TypedDict):
    image_data: Optional[bytes]
    image_path: Optional[str]
    formula_text: Optional[str]
    java_code: Optional[str]
    execution_result: Optional[str]
    error: Optional[str]
    messages: Annotated[list, add_messages]
