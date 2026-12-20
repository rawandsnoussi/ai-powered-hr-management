from fastapi import APIRouter
from app.schemas.shared import AIRequest, AIResponse, RequestType
from app.graphs.chatbot_graph import chatbot_graph

router = APIRouter(prefix="/chatbot", tags=["chatbot"])

@router.post("/", response_model=AIResponse)
def chatbot_endpoint(request: AIRequest):
    initial_state = {
        "user_id": request.user_id,
        "user_role": request.user_role.value,
        "request_type": request.request_type.value,
        "question": request.message,
        "uploaded_document": None,
        "extracted_fields": None,
        "attestation_type": None,
        "prediction_type": None,
        "metadata": None,
        "draft_output": "",
        "requires_human_review": False,
        "final_output": "",
    }
    result = chatbot_graph.invoke(initial_state)
    return AIResponse(
        request_type=RequestType.CHATBOT_QUESTION,
        final_output=result["final_output"],
        requires_human_review=result["requires_human_review"],
        sources=(result.get("metadata") or {}).get("sources", []),
    )