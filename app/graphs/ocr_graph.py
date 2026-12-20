from typing import Literal

from langgraph.graph import StateGraph, END
from app.schemas.shared import AgentState, UploadedDocument, DocumentType
import httpx

from app.services.ocr_logic import extract_fields, read_mrz, crosscheck_mrz, correct_fields, extract_pdf, \
    extract_images, relevant_images, merge_supplemental


def fetch_document(file_url: str) -> bytes:
    try:
        resp = httpx.get(file_url, timeout=30)
        resp.raise_for_status()
        return resp.content
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 403:
            raise DocumentFetchError("Document link expired or access denied re-upload needed") from e
        raise DocumentFetchError(f"Storage returned {e.response.status_code}") from e
    except httpx.RequestError as e:
        raise DocumentFetchError(f"Could not reach document storage: {type(e).__name__}") from e

def ocr_node(state: AgentState) -> AgentState:
    # extracted_fields doit être un CINFields, PassportFields ou ContractFields
    # selon uploaded_document.document_type
    doc = state["uploaded_document"]
    if doc is None:
        state["final_output"] = "No document provided"
        return state

    state["requires_human_review"] = True
    return state

def cin_node(state: AgentState) -> AgentState:
    doc = state["uploaded_document"]

    try:
        raw_bytes = fetch_document(doc.file_url)
        extracted = extract_fields(raw_bytes, doc.document_type.value)
        state["extracted_fields"] = extracted
    except DocumentFetchError as e:
        state["final_output"] = str(e)
        return state
    except Exception as e:
        state["final_output"] = str(e)
        return state
    return state

def passport_node(state: AgentState) -> AgentState:
    doc = state["uploaded_document"]

    try:
        raw_bytes = fetch_document(doc.file_url)
        extracted = extract_fields(raw_bytes, doc.document_type.value)
        state["extracted_fields"] = extracted
    except DocumentFetchError as e:
        state["final_output"] = str(e)
        return state
    except Exception as e:
        state["final_output"] = str(e)
        return state
    return state

def mrz_node(state: AgentState) -> AgentState:
    doc = state["uploaded_document"]

    try:
        raw_bytes = fetch_document(doc.file_url)
        extracted = state["extracted_fields"]
        mrz_text = read_mrz(raw_bytes).content
        fields, mismatch = crosscheck_mrz(extracted, mrz_text)
        state["requires_human_review"] = mismatch
        if mismatch:
            corrected_fields, extracted = correct_fields(extracted, fields)
            state["extracted_fields"] = extracted
            state["final_output"] = f"these fields need review {list(fields)}. These fields were auto corrected {corrected_fields}"
    except DocumentFetchError as e:
        state["final_output"] = str(e)
        return state
    except Exception as e:
        state["final_output"] = str(e)
        return state
    return state

def contract_node(state: AgentState) -> AgentState:
    doc = state["uploaded_document"]

    try:
        raw_bytes = fetch_document(doc.file_url)
        extracted = extract_pdf(raw_bytes)
        state["extracted_fields"] = extracted
    except DocumentFetchError as e:
        state["final_output"] = str(e)
        return state
    except Exception as e:
        state["final_output"] = str(e)
        return state
    return state

def contract_images_node(state: AgentState) -> AgentState:
    doc = state["uploaded_document"]
    fields = state["extracted_fields"]

    try:
        raw_bytes = fetch_document(doc.file_url)
        extracted_images = extract_images(raw_bytes)
        filtered_images = relevant_images(extracted_images)
        for image in filtered_images:
            supplemental = extract_fields(image, doc.document_type.value)
            fields = merge_supplemental(fields, supplemental)
        state["extracted_fields"] = fields
    except DocumentFetchError as e:
        state["final_output"] = str(e)
        return state
    except Exception as e:
        state["final_output"] = str(e)
        return state
    return state

def next_node_type(state: AgentState) -> Literal["cin", "passport", "contract", END]:
    if state["final_output"] == "":
        doc = state["uploaded_document"]
        type = doc.document_type.value
        return type
    return END

def build_ocr_graph():
    graph = StateGraph(AgentState)
    graph.add_node("ocr", ocr_node)
    graph.add_node("cin", cin_node)
    graph.add_node("passport", passport_node)
    graph.add_node("mrz", mrz_node)
    graph.add_node("contract", contract_node)
    graph.add_node("image_contract", contract_images_node)
    graph.set_entry_point("ocr")
    graph.add_conditional_edges("ocr", next_node_type)
    graph.add_edge("cin", END)
    graph.add_edge("passport", "mrz")
    graph.add_edge("mrz", END)
    graph.add_edge("contract", "image_contract")
    graph.add_edge("image_contract", END)
    return graph.compile()

class DocumentFetchError(Exception):
    """Raised when the document can't be retrieved from storage."""
    def __init__(self, message: str, retriable: bool = False):
        super().__init__(message)
        self.retriable = retriable


ocr_graph = build_ocr_graph()