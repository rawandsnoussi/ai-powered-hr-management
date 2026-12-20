import base64

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from app.schemas.shared import CINFields, PassportFields, ContractFields
from app.core.config import settings
import fitz

SCHEMA_BY_TYPE = {
    "cin": CINFields,
    "passport": PassportFields,
    "contract": ContractFields
}

PROMPT_BY_TYPE = {
    "cin": (
        "This is a Tunisian national identity card (CIN), written in Arabic and French.\n"
        "Extract these fields:\n"
        "On tunisian identity cards the surname is referred as لقب\n"
        "On tunisian identity cards the name is referred as اسم\n"
        "On tunisian identity cards the surname is written just above the name"
        "- nom: family name (surname) extract it in arabic\n"
        "- prenom: first name (given name) extract it in arabic\n"
        "- numero_cin: the national ID number, 8 digits\n"
        "- date_naissance: date of birth, format DD/MM/YYYY. NOT IN ANY OTHER FORMAT.\n"
        "- sexe: 'M' or 'F'\n"
        "- nationalite: nationality, usually 'Tunisienne'. Write in french and not in arabic or english as a feminine name as nationalite is feminine.\n"
        "- raw_confidence_score: how confident you are of the extraction\n"
        "If a field is not clearly visible or readable, omit it or leave it empty. Do not guess."
    ),
    "passport": (
        "This is a tunisian passport\n"
        "Extract these fields:\n"
        "nom: read from the field labeled 'Surname' (Latin script)\n"
        "prenom: read from the field labeled 'Given names' (Latin script)\n"
        "If unclear, cross-check against the MRZ line at the bottom: format is SURNAME<<GIVEN<NAMES"
        "For nom and prenom, use ONLY the Latin-script fields labeled 'Surname' and 'Given names'.\n"
        "Do NOT read the Arabic name field at the top right — it is not needed and may include the father's name.\n"
        "If the Surname/Given names fields are not visible or readable, leave nom/prenom empty. Do not use any other name source.\n"
        "- numero_passeport: the passport ID number, 1 letter followed by 6 digits.\n"
        "- nationalite: nationality, usually 'Tunisienne'. Write it in french and not in english as a feminine name as natiionalite is feminine.\n"
        "- date_naissance: date of birth, format DD/MM/YYYY. NOT IN ANY OTHER FORMAT.\n"
        "- date_expiration: expiration date of the passport, format DD/MM/YYYY. NOT IN ANY OTHER FORMAT.\n"
        "- raw_confidence_score: how confident you are of the extraction\n"
        "If a field is not clearly visible or readable, omit it or leave it empty. Do not guess."
    ),
    "contract": (
        "This is an employment contract (contrat de travail), likely in French.\n"
        "Extract these fields:\n"
        "- nom_employe: the employee's family name — NOT the employer's representative. NOT the company name. IT IS A HUMAN NAME."
        "The employee is introduced with 'ET' or 'Madame/Monsieur [name]... ci-après dénommé(e) « le Salarié »'.\n"
        "- prenom_employe: the employee's first name, same source as above. NOT the employer's first name. NOT the company name.\n"
        "- entreprise: the company/employer name — this is the party named BEFORE 'ET', "
        "typically a company name (SARL, SA, etc.), NOT a person's name.\n"
        "Check the context really well before giving the name you can't just choose a name because it appeared first or because it is easier for you.\n"
        "- poste: job title / position\n"
        "- type_contrat: contract type, e.g. CDI, CDD, stage\n"
        "- salaire: salary amount, as a number only (no currency symbol)\n"
        "- date_debut: start date, format DD/MM/YYYY\n"
        "- date_fin: end date, format DD/MM/YYYY (leave empty if the contract is CDI/indefinite)\n"
        "These fields may appear anywhere in the document text, not in a fixed position.\n"
        "If a field is not clearly stated, leave it empty. Do not guess or infer."
    )
}

def extract_fields(raw_bytes: bytes, document_type: str):
    # Support PDF uploads for identity documents by rendering the first page as an image
    if raw_bytes.startswith(b"%PDF"):
        try:
            doc = fitz.open(stream=raw_bytes, filetype="pdf")
            if len(doc) > 0:
                pix = doc[0].get_pixmap(dpi=150)
                raw_bytes = pix.tobytes("jpeg")
        except Exception:
            pass

    schema = SCHEMA_BY_TYPE[document_type]
    llm = ChatOpenAI(
        model=settings.vlm_model,
        base_url=settings.ollama_url,
        api_key="lm-studio",
        temperature=0,
        max_tokens=800
    ).with_structured_output(schema)

    image_b64 = base64.b64encode(raw_bytes).decode()

    message = HumanMessage(content=[
        {"type": "text", "text": PROMPT_BY_TYPE[document_type]},
        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}}
    ])
    return llm.invoke([message])

MRZ_EXTRACTION_PROMPT = (
    "Extract the two MRZ lines at the bottom of this passport. "
    "Return them separated by a newline, nothing else."
    "The second line has a lot of successive numbers be careful of missing one."
    "Sometimes there will not be a mrz code in that case immediately return not found and stop searching."
)

def read_mrz(raw_bytes: bytes):
    if raw_bytes.startswith(b"%PDF"):
        try:
            doc = fitz.open(stream=raw_bytes, filetype="pdf")
            if len(doc) > 0:
                pix = doc[0].get_pixmap(dpi=150)
                raw_bytes = pix.tobytes("jpeg")
        except Exception:
            pass

    llm = ChatOpenAI(
        model=settings.vlm_model,
        base_url=settings.ollama_url,
        api_key="lm-studio",
        temperature=0,
        max_tokens=150
    )

    image_b64 = base64.b64encode(raw_bytes).decode()

    message = HumanMessage(content=[
        {"type": "text", "text": MRZ_EXTRACTION_PROMPT},
        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}}
    ])
    response = llm.invoke([message])
    return response

def crosscheck_mrz(fields: PassportFields, mrz_text: str):
    data = {}
    mrz_text = mrz_text.replace("\n", "")
    mismatch = False
    info = mrz_text.split("<")
    while '' in info:
        info.remove('')
    if len(info) < 7:
        return {"mrz_unreadable": "unreadable"}, True
    data["nom"] = info[1][3:]
    data["prenom"] = info[2]
    data["numero_passeport"] = info[3]
    data["nationalite"] = info[1][:3]
    data["date_naissance"] = transform_date(info[4][4:10])
    data["date_expiration"] = transform_date(info[4][12:18])
    f = {}
    mismatch = False
    fields_dict = fields.model_dump()
    for key in data:
        if not match(fields_dict, data, key):
            f[key] = data[key]
            mismatch = True
    return f, mismatch

def match(f1: dict, f2: dict, key: str):
    if key == "nom" or key == "prenom":
        if f1[key].lower() != f2[key].lower():
            return False
    elif "date" in key:
        date1 = f1[key]
        date2 = f2[key]
        if date1 != date2:
            return False
    elif key == "nationalite":
        if not f1[key].lower().startswith(f2[key].lower()):
            return False
    else:
        if f1[key] != f2[key]:
            return False
    return True

def transform_date(date: str):
    y = date[:2]
    m = date[2:4]
    d = date[4:6]
    yy = resolve_year(y)
    return f"{d}/{m}/{yy}"

def resolve_year(yy: str, reference_year: int = 2026) -> str:
    yy = int(yy)
    century = 2000 if yy <= (reference_year % 100) + 10 else 1900  # small buffer for near-future edge cases
    return str(century + yy)

def correct_fields(extracted: PassportFields, fields: dict):
    corrected_fields = []
    if isinstance(fields, dict):
        for key in fields:
            if key in ["nom", "prenom"]:
                setattr(extracted, key, fields[key])
                corrected_fields.append(key)
    return corrected_fields, extracted

def extract_pdf(pdf_bytes: bytes):
    schema = SCHEMA_BY_TYPE["contract"]
    text = extract_pdf_text(pdf_bytes)

    if not text.strip():
        # Scanned PDF without text layer: render page 0 to image and use vision model!
        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            if len(doc) > 0:
                pix = doc[0].get_pixmap(dpi=150)
                return extract_fields(pix.tobytes("jpeg"), "contract")
        except Exception:
            pass

    llm = ChatOpenAI(
        model=settings.vlm_model,
        base_url=settings.ollama_url,
        api_key="lm-studio",
        temperature=0
    ).with_structured_output(schema)

    message = HumanMessage(content=[
        {"type": "text", "text": PROMPT_BY_TYPE["contract"]},
        {"type": "text", "text": f"Document text: {text}"}
    ])
    return llm.invoke([message])

def extract_pdf_text(pdf_bytes: bytes):
    text = fitz.open(stream=pdf_bytes, filetype="pdf")
    return "\n".join(page.get_text() for page in text)

def extract_images(pdf_bytes: bytes):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    images = []
    for page in doc:
        for image in page.get_images(full=True):
            xref = image[0]
            base_image = doc.extract_image(xref)
            images.append(base_image["image"])
    return images

def relevant_images(images: list):
    images = [image for image in images if len(image) > 20_000][:8]
    return images

def is_empty(value):
    if value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    if isinstance(value, (int, float)) and value == 0:
        return True
    return False

def merge_supplemental(fields: ContractFields, supplemental: ContractFields):
    fields_dict = fields.model_dump()
    supplemental_dict = supplemental.model_dump()
    for field in supplemental_dict:
        if is_empty(fields_dict[field]) and not is_empty(supplemental_dict[field]):
            setattr(fields, field, supplemental_dict[field])
    return fields