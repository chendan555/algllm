from langgraph.graph import StateGraph, END
from agent.state import AgentState
from agent.nodes import recognize_formula_from_image, convert_formula_to_java, execute_java_code

def should_execute(error: str) -> bool:
    return error is None

def create_formula_agent_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("image_reader", recognize_formula_from_image)
    workflow.add_node("formula_to_java", convert_formula_to_java)
    workflow.add_node("java_executor", execute_java_code)

    workflow.set_entry_point("image_reader")

    workflow.add_edge("image_reader", "formula_to_java")
    workflow.add_edge("formula_to_java", "java_executor")
    workflow.add_edge("java_executor", END)

    return workflow.compile()

def run_formula_agent(image_path: str = None, image_data: bytes = None, param: str = '{"a": 10, "b": 3}'):
    graph = create_formula_agent_graph()

    initial_state = {
        "image_path": image_path,
        "image_data": image_data,
        "param": param,
        "formula_text": None,
        "java_code": None,
        "execution_result": None,
        "error": None,
        "messages": []
    }

    result = graph.invoke(initial_state)
    return result
