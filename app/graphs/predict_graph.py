from langgraph.graph import StateGraph, END
from app.schemas.shared import AgentState, PredictionType
from app.services.predict_data import DEPARTMENTS
from app.services.predict_logic import (
    predict_absences,
    compute_turnover_risk_rule_based,
    get_absence_model,
)
from app.core.config import settings


def predict_node(state: AgentState) -> AgentState:
    prediction_type = state.get("prediction_type")
    features = state.get("metadata") or {}

    if prediction_type is None:
        state["final_output"] = "prediction_type manquant (attendu: absences, turnover, ou materiel)."
        state["requires_human_review"] = True
        return state

    required = ["department", "seniority_months"]
    missing = [f for f in required if f not in features]
    if missing:
        state["final_output"] = f"Champs manquants dans metadata : {missing}"
        state["requires_human_review"] = True
        return state

    # --- Validation métier, manquait précédemment ---
    department = features.get("department")
    if department not in DEPARTMENTS:
        state["final_output"] = f"Département invalide : '{department}'. Valeurs valides : {DEPARTMENTS}"
        state["requires_human_review"] = True
        return state

    seniority_months = features.get("seniority_months")
    if not isinstance(seniority_months, (int, float)) or seniority_months < 0:
        state["final_output"] = f"seniority_months invalide : {seniority_months} (doit être un nombre >= 0)"
        state["requires_human_review"] = True
        return state

    sick_count = features.get("sick_count", 0)
    if not isinstance(sick_count, (int, float)) or sick_count < 0:
        state["final_output"] = f"sick_count invalide : {sick_count} (doit être un nombre >= 0)"
        state["requires_human_review"] = True
        return state

    total_absence_days = features.get("total_absence_days", 0)
    if not isinstance(total_absence_days, (int, float)) or total_absence_days < 0:
        state["final_output"] = f"total_absence_days invalide : {total_absence_days} (doit être un nombre >= 0)"
        state["requires_human_review"] = True
        return state
    # --- Fin validation ---

    if prediction_type == PredictionType.ABSENCES:
        model_data = get_absence_model()
        prediction = predict_absences(features, model_data["model"], model_data["feature_columns"])
        mae = model_data["mae"]
        within_threshold = mae <= settings.absence_mae_threshold_days
        state["draft_output"] = (
            f"Prédiction absences : {prediction:.1f} jours estimés. "
            f"(MAE modèle : {mae:.2f} jours, "
            f"{'dans le seuil métier' if within_threshold else 'HORS seuil métier — à interpréter avec prudence'})."
        )
        state["requires_human_review"] = not within_threshold

    elif prediction_type == PredictionType.TURNOVER:
        result = compute_turnover_risk_rule_based(
            seniority_months=seniority_months,
            sick_count=sick_count,
            total_absence_days=total_absence_days,
            department=department,
        )
        state["draft_output"] = (
            f"Risque de départ : {result['risk_level']} (score {result['turnover_risk_score']:.2f}). "
            f"Calculé par règle métier transparente (ML testé et écarté, AUC=0.549)."
        )
        state["requires_human_review"] = (result["risk_level"] == "HIGH")

    elif prediction_type == PredictionType.MATERIEL:
        state["draft_output"] = (
            "La prédiction matériel n'est pas encore implémentée "
            "(décision de scope assumée, voir rapport de stage)."
        )
        state["requires_human_review"] = True

    else:
        state["draft_output"] = f"prediction_type non supporté : {prediction_type}"
        state["requires_human_review"] = True

    state["final_output"] = state["draft_output"]
    return state


def build_predict_graph():
    graph = StateGraph(AgentState)
    graph.add_node("predict", predict_node)
    graph.set_entry_point("predict")
    graph.add_edge("predict", END)
    return graph.compile()


predict_graph = build_predict_graph()