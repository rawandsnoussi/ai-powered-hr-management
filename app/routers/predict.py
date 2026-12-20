from fastapi import APIRouter
from app.schemas.shared import AIRequest, AIResponse, RequestType
from app.graphs.predict_graph import predict_graph

router = APIRouter(prefix="/predict", tags=["predict"])


@router.post("/", response_model=AIResponse)
def predict_endpoint(request: AIRequest) -> AIResponse:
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
        "requires_human_review": False,
        "final_output": "",
    }

    result_state = predict_graph.invoke(state)

    return AIResponse(
        request_type=request.request_type,
        final_output=result_state["final_output"],
        requires_human_review=result_state["requires_human_review"],
    )