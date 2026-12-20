from fastapi import APIRouter
from app.schemas.shared import AIRequest, AIResponse, RequestType

from app.graphs.gendoc_graph import gendoc_graph

router = APIRouter(prefix="/gen-doc", tags=["gen-doc"])

@router.post("/", response_model=AIResponse)
def gendoc_endpoint(request: AIRequest):
    state = {
        "user_id": request.user_id,
        "user_role": request.user_role.value,
        "request_type": request.request_type.value,
        "question": request.message,
        "uploaded_document": request.uploaded_document,
        "extracted_fields": None,
        "attestation_type": request.attestation_type,
        "prediction_type": request.prediction_type,
        "metadata": request.metadata,
        "draft_output": "",
        "requires_human_review": True,
        "final_output": "",
    }
    result = gendoc_graph.invoke(state)
    return AIResponse(
        request_type=RequestType.DOCUMENT_GENERATION,
        final_output=result["final_output"],
        requires_human_review=result["requires_human_review"],
    )