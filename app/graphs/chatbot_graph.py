from langgraph.graph import StateGraph, END
from app.schemas.shared import AgentState
from app.services.chatbot_logic import ask_rh_bot


def chatbot_node(state: AgentState) -> AgentState:
    question = state.get("question") or ""
    answer, sources = ask_rh_bot(question)
    state["draft_output"] = answer
    state["final_output"] = answer
    state["metadata"] = {"sources": sources}
    state["requires_human_review"] = False
    return state


def build_chatbot_graph():
    graph = StateGraph(AgentState)
    graph.add_node("chatbot", chatbot_node)
    graph.set_entry_point("chatbot")
    graph.add_edge("chatbot", END)
    return graph.compile()


chatbot_graph = build_chatbot_graph()