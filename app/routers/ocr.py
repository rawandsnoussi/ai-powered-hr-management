from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from app.schemas.shared import AIRequest, AIResponse, RequestType, DocumentType
from app.graphs.ocr_graph import ocr_graph
from app.services.ocr_logic import extract_fields, read_mrz, crosscheck_mrz, correct_fields, extract_pdf
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/ocr", tags=["ocr"])


@router.post("/", response_model=AIResponse)
def ocr_endpoint(request: AIRequest):
    """Endpoint original — attend une file_url déjà accessible (usage: dataset de test, intégration backend)."""
    initial_state = {
        "user_id": request.user_id,
        "user_role": request.user_role.value,
        "request_type": request.request_type.value,
        "question": None,
        "uploaded_document": request.uploaded_document,
        "extracted_fields": None,
        "attestation_type": None,
        "prediction_type": None,
        "draft_output": "",
        "requires_human_review": False,
        "final_output": "",
    }
    result = ocr_graph.invoke(initial_state)
    return AIResponse(
        request_type=RequestType.DOCUMENT_UPLOAD,
        final_output=result["final_output"],
        requires_human_review=result["requires_human_review"],
        extracted_fields=result.get("extracted_fields"),
    )


@router.post("/upload")
async def ocr_upload_endpoint(
    file: UploadFile = File(...),
    document_type: DocumentType = Form(...),
):
    raw_bytes = await file.read()

    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Fichier vide. Veuillez téléverser un document valide.",
        )

    try:
        if document_type == DocumentType.CONTRACT:
            if raw_bytes.startswith(b"%PDF"):
                extracted = extract_pdf(raw_bytes)
            else:
                extracted = extract_fields(raw_bytes, "contract")
            return JSONResponse(content=jsonable_encoder({
                "final_output": "Extraction contrat terminée",
                "requires_human_review": True,
                "extracted_fields": extracted,
            }))

        extracted = extract_fields(raw_bytes, document_type.value)
        requires_human_review = False
        final_output = "Extraction terminée"

        if document_type == DocumentType.PASSPORT:
            mrz_text = read_mrz(raw_bytes)
            fields, mismatch = crosscheck_mrz(extracted, mrz_text.content)
            requires_human_review = mismatch
            if mismatch:
                corrected_fields, extracted = correct_fields(extracted, fields)
                final_output = f"Champs à vérifier: {list(fields)}. Corrigés automatiquement: {corrected_fields}"

        return JSONResponse(content=jsonable_encoder({
            "final_output": final_output,
            "requires_human_review": requires_human_review,
            "extracted_fields": extracted,
        }))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Document invalide pour l'OCR: {str(exc)}",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Échec de l'extraction OCR via le modèle: {str(exc)}",
        ) from exc