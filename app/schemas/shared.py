"""
Shared API contracts for the SMART HRM AI microservice.

Contains:
- Common enums
- Shared Pydantic models
- AgentState used by LangGraph
- Request/response contracts shared across all AI endpoints
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional, TypedDict

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# 1. Enums
# ---------------------------------------------------------------------------

class UserRole(str, Enum):
    HR_ADMIN = "hr_admin"
    MANAGER = "manager"
    EMPLOYEE = "employee"
    IT_ADMIN = "it_admin"


class RequestType(str, Enum):
    """Request type handled by each AI endpoint."""
    CHATBOT_QUESTION = "chatbot_question"
    DOCUMENT_UPLOAD = "document_upload"
    DOCUMENT_GENERATION = "document_generation"
    PREDICTIVE_QUERY = "predictive_query"


class DocumentType(str, Enum):
    CIN = "cin"
    PASSPORT = "passport"
    CONTRACT = "contract"
    DIPLOMA = "diploma"
    CV = "cv"
    MEDICAL_CERTIFICATE = "medical_certificate"
    LEAVE_JUSTIFICATION = "leave_justification"
    ABSENCE_JUSTIFICATION = "absence_justification"
    CNSS_DOCUMENT = "cnss_document"
    EVALUATION = "evaluation"
    TRAINING_CERTIFICATE = "training_certificate"
    OTHER = "other"

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str):
            clean = value.strip().lower()
            aliases = {
                "cin": cls.CIN,
                "carte nationale d’identité": cls.CIN,
                "carte nationale d'identite": cls.CIN,
                "carte d'identité": cls.CIN,
                "carte d'identite": cls.CIN,
                "passport": cls.PASSPORT,
                "passeport": cls.PASSPORT,
                "contract": cls.CONTRACT,
                "contrat": cls.CONTRACT,
                "contrat de travail": cls.CONTRACT,
            }
            if clean in aliases:
                return aliases[clean]
        return super()._missing_(value)

class LeaveType(str, Enum):
    """
    Types de congés pris en charge par la démonstration.
   """
    ANNUAL = "annual"
    SICK = "sick"
    MATERNITY = "maternity"
    PATERNITY = "paternity"
    MARRIAGE_EMPLOYEE = "marriage_employee"
    MARRIAGE_CHILD = "marriage_child"
    BEREAVEMENT = "bereavement"
    CIRCUMCISION = "circumcision"
    UNPAID = "unpaid"
    AUTHORIZED_ABSENCE = "authorized_absence"
    EXCEPTIONAL = "exceptional"

class PredictionType(str, Enum):
    ABSENCES = "absences"
    TURNOVER = "turnover"
    MATERIEL = "materiel"


class AttestationType(str, Enum):
    ATTESTATION_TRAVAIL = "attestation_travail"
    ATTESTATION_STAGE = "attestation_stage"
    ATTESTATION_SALAIRE = "attestation_salaire"
    ATTESTATION_CONGE = "attestation_conge"

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str):
            clean = value.strip().lower().replace("-", "_").replace(" ", "_")
            aliases = {
                "attestation_travail": cls.ATTESTATION_TRAVAIL,
                "travail": cls.ATTESTATION_TRAVAIL,
                "attestation_de_travail": cls.ATTESTATION_TRAVAIL,
                "attestation_stage": cls.ATTESTATION_STAGE,
                "stage": cls.ATTESTATION_STAGE,
                "attestation_de_stage": cls.ATTESTATION_STAGE,
                "attestation_salaire": cls.ATTESTATION_SALAIRE,
                "salaire": cls.ATTESTATION_SALAIRE,
                "attestation_de_salaire": cls.ATTESTATION_SALAIRE,
                "attestation_conge": cls.ATTESTATION_CONGE,
                "conge": cls.ATTESTATION_CONGE,
                "attestation_de_conge": cls.ATTESTATION_CONGE,
            }
            if clean in aliases:
                return aliases[clean]
        return super()._missing_(value)


# ---------------------------------------------------------------------------
#  Shared Pydantic models
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "ok"
    service: str = "smarthrm-ia"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class UploadedDocument(BaseModel):
    """Reference to a document stored in MinIO."""
    document_id: str
    document_type: DocumentType
    file_url: str       # référence MinIO, jamais le fichier brut
    uploaded_by: str


# ---------------------------------------------------------------------------
# OCR — champs extraits, un modèle par type de document
# ---------------------------------------------------------------------------

class CINFields(BaseModel):
    document_type: str = "cin"
    nom: Optional[str] = None
    prenom: Optional[str] = None
    numero_cin: Optional[str] = None
    date_naissance: Optional[str] = None
    sexe: Optional[str] = None
    nationalite: Optional[str] = None
    raw_confidence_score: Optional[float] = None


class PassportFields(BaseModel):
    document_type: str = "passport"
    nom: Optional[str] = None
    prenom: Optional[str] = None
    numero_passeport: Optional[str] = None
    nationalite: Optional[str] = None
    date_naissance: Optional[str] = None
    date_expiration: Optional[str] = None
    raw_confidence_score: Optional[float] = None


class ContractFields(BaseModel):
    document_type: str = "contract"
    nom_employe: Optional[str] = None
    prenom_employe: Optional[str] = None
    entreprise: Optional[str] = None
    poste: Optional[str] = None
    type_contrat: Optional[str] = None
    salaire: Optional[float] = None
    date_debut: Optional[str] = None
    date_fin: Optional[str] = None
    raw_confidence_score: Optional[float] = None


ExtractedFields = CINFields | PassportFields | ContractFields

# ---------------------------------------------------------------------------
# AgentState shared across LangGraph workflows
# ---------------------------------------------------------------------------
class AgentState(TypedDict):
    user_id: str
    user_role: str
    request_type: str
    question: Optional[str]
    uploaded_document: Optional[UploadedDocument]  # rempli  par /ocr
    extracted_fields: Optional[ExtractedFields] = None    # écrit par OCR, lu par DocGen si chaîné
    attestation_type: Optional[AttestationType]     # requis par le nœud /gen-doc
    prediction_type: Optional[PredictionType]       # requis par le nœud /predict
    metadata: Optional[dict[str, Any]]
    draft_output: str
    requires_human_review: bool
    final_output: str

# ---------------------------------------------------------------------------
# 4. Requête / réponse — forme commune aux 4 endpoints
# ---------------------------------------------------------------------------

class AIRequest(BaseModel):
    """Common request model."""
    user_id: str
    user_role: UserRole
    request_type: RequestType
    message: Optional[str] = None                          # /chatbot
    uploaded_document: Optional[UploadedDocument] = None    # /ocr
    attestation_type: Optional[AttestationType] = None      # /gen-doc
    prediction_type: Optional[PredictionType] = None        # /predict
    metadata: Optional[dict[str, Any]] = None


class AIResponse(BaseModel):
    """Common response model."""
    request_type: RequestType
    final_output: str
    requires_human_review: bool = False
    extracted_fields: Optional[ExtractedFields] = None
    sources: Optional[list[str]] = None   # citations RAG pour le chatbot
