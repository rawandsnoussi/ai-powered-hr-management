"""
Logique de génération de maquettes de documents RH fictifs pour la démonstration.
"""
import json
from datetime import datetime
from typing import Any, Optional
from app.schemas.shared import AttestationType


def format_date_fr(date_str: Optional[str]) -> str:
    if not date_str:
        return datetime.now().strftime("%d/%m/%Y")
    return str(date_str)


def _gender_prefix(name: str) -> str:
    """Retourne Mlle ou M selon le prénom (heuristique simple)."""
    return "Mlle/M"


def generate_attestation_document(
    attestation_type: Optional[AttestationType],
    metadata: Optional[dict[str, Any]] = None,
) -> str:
    """
    Génère un objet JSON structuré clairement présenté comme non officiel.
    """
    data = metadata or {}

    # --- Champs communs ---
    employee_name  = data.get("nom_prenom") or data.get("employee_name") or "Prénom NOM"
    cin            = data.get("cin") or data.get("numero_cin") or "XXXXXXXX"
    job_title      = data.get("poste") or data.get("job_title") or "Collaborateur"
    department_raw = (data.get("department") or data.get("departement") or "Technique")
    department     = department_raw.replace("_", " ")
    hire_date      = format_date_fr(data.get("date_debut") or data.get("date_embauche"))
    end_date       = format_date_fr(data.get("date_fin"))
    contract_type  = data.get("type_contrat") or "CDI"
    salary         = data.get("salaire") or "—"
    leave_days     = data.get("duree_jours") or "X"
    today_fr       = datetime.now().strftime("%d/%m/%Y")
    ref_num        = f"DEMO/RH/{datetime.now().year}/{abs(hash(employee_name + today_fr)) % 9000 + 1000}"
    gender_prefix  = _gender_prefix(employee_name)

    # --- Contenu par type ---
    at = str(attestation_type).lower() if attestation_type else ""

    if attestation_type == AttestationType.ATTESTATION_TRAVAIL or "travail" in at:
        doc_type  = "ATTESTATION DE TRAVAIL"
        paragraphe = (
            f"Exemple fictif, sans valeur officielle : l'organisation de démonstration indique que :\n\n"
            f"{gender_prefix} {employee_name}, de nationalité Tunisienne, titulaire de la carte d'identité "
            f"nationale n°\u202f{cin}, exerce les fonctions de <strong>{job_title}</strong> au sein du "
            f"département <strong>{department}</strong> de l'organisation de démonstration, "
            f"sous contrat de type <strong>{contract_type}</strong>, depuis le <strong>{hire_date}</strong>.\n\n"
            f"Durant son parcours, le collaborateur a toujours fait preuve de professionnalisme, "
            f"de probité et d'engagement dans ses missions."
        )

    elif attestation_type == AttestationType.ATTESTATION_STAGE or "stage" in at:
        stage_subject   = data.get("sujet_stage") or "Mission de stage"
        nationalite     = data.get("nationalite") or "Tunisienne"
        date_delivrance = data.get("date_delivrance_cin") or ""
        livree_str      = f", délivrée le {date_delivrance}" if date_delivrance else ""
        doc_type  = "ATTESTATION DE STAGE D'ÉTÉ"
        paragraphe = (
            f"Exemple fictif, sans valeur officielle : l'organisation de démonstration indique que :\n\n"
            f"{gender_prefix} {employee_name}, de nationalité {nationalite}, titulaire de la carte d'identité "
            f"nationale n°\u202f{cin}{livree_str}, a effectué un stage d'été au sein du département "
            f"<strong>{department}</strong> &laquo;\u202f{stage_subject}\u202f&raquo; au sein de notre "
            f"organisation de démonstration, du <strong>{hire_date}</strong> au <strong>{end_date}</strong>."
        )

    elif attestation_type == AttestationType.ATTESTATION_SALAIRE or "salaire" in at:
        doc_type  = "ATTESTATION DE SALAIRE"
        paragraphe = (
            f"Exemple fictif, sans valeur officielle : l'organisation de démonstration indique que :\n\n"
            f"{gender_prefix} {employee_name}, titulaire de la CIN n°\u202f{cin}, occupe le poste de "
            f"<strong>{job_title}</strong> au département <strong>{department}</strong>, "
            f"en poste depuis le <strong>{hire_date}</strong>, et perçoit une rémunération mensuelle brute "
            f"de <strong>{salary}\u202fTND</strong> (Dinars Tunisiens).\n\n"
            f"Ce salaire est assujetti aux cotisations sociales légales (CNSS) et retenues IRPP en vigueur."
        )

    elif attestation_type == AttestationType.ATTESTATION_CONGE or "conge" in at:
        doc_type  = "ATTESTATION DE CONGÉ"
        paragraphe = (
            f"Exemple fictif, sans valeur officielle : l'organisation de démonstration indique que :\n\n"
            f"{gender_prefix} {employee_name}, titulaire de la CIN n°\u202f{cin}, occupant le poste de "
            f"<strong>{job_title}</strong>, a été autorisé(e) à bénéficier d'un congé du "
            f"<strong>{hire_date}</strong> au <strong>{end_date}</strong>, "
            f"soit une durée de <strong>{leave_days}\u202fjours ouvrables</strong>, "
            f"selon les dates fournies à titre de démonstration, à vérifier auprès du service RH compétent."
        )

    else:
        doc_type  = "ATTESTATION ADMINISTRATIVE RH"
        paragraphe = (
            f"Exemple fictif, sans valeur officielle : {employee_name} apparaît dans les données "
            f"de démonstration de l'organisation."
        )

    result = {
        "doc_type":   doc_type,
        "ref":        ref_num,
        "date":       today_fr,
        "paragraphe": paragraphe,
    }
    return json.dumps(result, ensure_ascii=False)
