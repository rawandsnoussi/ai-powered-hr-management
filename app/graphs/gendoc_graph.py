from langgraph.graph import StateGraph, END
from app.schemas.shared import AgentState


from app.services.gendoc_logic import generate_attestation_document


def gendoc_node(state: AgentState) -> AgentState:
    output = generate_attestation_document(
        attestation_type=state.get("attestation_type"),
        metadata=state.get("metadata") or {}
    )
    state["draft_output"] = output
    state["final_output"] = output
    state["requires_human_review"] = True
    return state


def build_gendoc_graph():
    graph = StateGraph(AgentState)
    graph.add_node("gendoc", gendoc_node)
    graph.set_entry_point("gendoc")
    graph.add_edge("gendoc", END)
    return graph.compile()


gendoc_graph = build_gendoc_graph()