"""
Agrégation pour le dashboard prédictions.

Réutilise tel quel le pipeline déjà validé dans predict_logic.py
(get_absence_model, compute_turnover_risk_rule_based) et le dataset
synthétique de predict_data.py — aucun de ces fichiers n'est modifié.

Ce module ajoute uniquement une couche d'agrégation : au lieu de prédire
pour UN employé à la fois (ce que fait déjà /predict/), il calcule des
statistiques globales sur un ensemble d'employés, consommables directement
par un dashboard.

Limite assumée (cohérente avec predict_logic.py) : l'agrégation tourne sur
le dataset synthétique généré par predict_data.py. Des données réelles peuvent
être fournies ultérieurement au même format
{"employees": [...], "leaves": [...]} — aucune fonction ci-dessous n'a
besoin de changer.
"""
from collections import Counter, defaultdict

from app.services.predict_data import DEPARTMENTS, generate_dataset, generate_turnover_dataset
from app.services.predict_logic import (
    build_features,
    build_turnover_features,
    compute_turnover_risk_rule_based,
    get_absence_model,
    predict_absences,
)


def _leaves_summary_by_employee(dataset: dict) -> dict[str, dict]:
    """
    Résume l'historique de congés par employé (sick_count, total_absence_days),
    même logique que build_features() dans predict_logic.py, extraite ici
    pour être réutilisable indépendamment de la construction du DataFrame ML.
    """
    leaves_by_employee = defaultdict(list)
    for leave in dataset["leaves"]:
        leaves_by_employee[leave["employee_id"]].append(leave)

    summary = {}
    for emp in dataset["employees"]:
        emp_id = emp["employee_id"]
        emp_leaves = leaves_by_employee.get(emp_id, [])
        summary[emp_id] = {
            "sick_count": sum(1 for l in emp_leaves if l["leave_type"] == "sick"),
            "total_absence_days": sum(
                l["duration_days"] for l in emp_leaves if l["leave_type"] != "annual"
            ),
        }
    return summary


def compute_turnover_overview(dataset: dict | None = None) -> dict:
    """
    Calcule le risque de turnover pour chaque employé du dataset (rule-based,
    identique à ce que /predict/ calcule pour un employé isolé) et retourne
    une vue agrégée : répartition LOW/MEDIUM/HIGH, top employés à risque,
    répartition par département.

    dataset : {"employees": [...], "leaves": [...]}. Si None, utilise le
    dataset synthétique turnover (generate_turnover_dataset) pour rester
    cohérent avec l'entraînement/diagnostic déjà fait dans predict_logic.py.
    """
    if dataset is None:
        dataset = generate_turnover_dataset(num_employees=300, random_state=42)

    leaves_summary = _leaves_summary_by_employee(dataset)

    per_employee = []
    for emp in dataset["employees"]:
        emp_id = emp["employee_id"]
        leave_stats = leaves_summary.get(emp_id, {"sick_count": 0, "total_absence_days": 0})
        risk = compute_turnover_risk_rule_based(
            seniority_months=emp["seniority_months"],
            sick_count=leave_stats["sick_count"],
            total_absence_days=leave_stats["total_absence_days"],
            department=emp["department"],
        )
        per_employee.append({
            "employee_id": emp_id,
            "department": emp["department"],
            "risk_level": risk["risk_level"],
            "risk_score": round(risk["turnover_risk_score"], 3),
        })

    level_counts = Counter(e["risk_level"] for e in per_employee)

    by_department: dict[str, Counter] = defaultdict(Counter)
    for e in per_employee:
        by_department[e["department"]][e["risk_level"]] += 1

    top_at_risk = sorted(per_employee, key=lambda e: e["risk_score"], reverse=True)[:10]

    return {
        "total_employees": len(per_employee),
        "risk_level_distribution": {
            "LOW": level_counts.get("LOW", 0),
            "MEDIUM": level_counts.get("MEDIUM", 0),
            "HIGH": level_counts.get("HIGH", 0),
        },
        "risk_by_department": {
            dept: dict(counts) for dept, counts in by_department.items()
        },
        "top_10_at_risk": top_at_risk,
    }


def compute_absence_overview(dataset: dict | None = None) -> dict:
    """
    Calcule la prédiction d'absences pour chaque employé du dataset (même
    modèle que /predict/ pour un employé isolé) et retourne une vue agrégée :
    moyenne globale, moyenne par département, MAE du modèle sous-jacent.

    dataset : {"employees": [...], "leaves": [...]}. Si None, utilise le
    dataset synthétique absences (generate_dataset), le même que celui sur
    lequel le modèle est entraîné dans predict_logic.py.
    """
    if dataset is None:
        dataset = generate_dataset(num_employees=200, random_state=42)

    model_data = get_absence_model()
    leaves_summary = _leaves_summary_by_employee(dataset)

    per_employee = []
    for emp in dataset["employees"]:
        emp_id = emp["employee_id"]
        leave_stats = leaves_summary.get(emp_id, {"sick_count": 0, "total_absence_days": 0})
        features = {
            "department": emp["department"],
            "seniority_months": emp["seniority_months"],
            "sick_count": leave_stats["sick_count"],
            "total_absence_days": leave_stats["total_absence_days"],
            "total_leaves_count": leave_stats["sick_count"],  # approximation faute de mieux ici
        }
        prediction = predict_absences(features, model_data["model"], model_data["feature_columns"])
        per_employee.append({
            "employee_id": emp_id,
            "department": emp["department"],
            "predicted_absence_days": round(prediction, 1),
        })

    if per_employee:
        global_avg = round(sum(e["predicted_absence_days"] for e in per_employee) / len(per_employee), 2)
    else:
        global_avg = 0.0

    by_department: dict[str, list[float]] = defaultdict(list)
    for e in per_employee:
        by_department[e["department"]].append(e["predicted_absence_days"])

    avg_by_department = {
        dept: round(sum(values) / len(values), 2) for dept, values in by_department.items()
    }

    return {
        "total_employees": len(per_employee),
        "model_mae_days": round(model_data["mae"], 2),
        "average_predicted_absence_days": global_avg,
        "average_by_department": avg_by_department,
    }


def compute_dashboard_summary() -> dict:
    """
    Point d'entrée unique pour le dashboard : combine turnover + absences
    en un seul payload, prêt à être consommé par un endpoint HTTP ou un
    futur frontend. Ne recalcule rien de plus que ce que les deux fonctions
    ci-dessus font déjà séparément.
    """
    return {
        "turnover": compute_turnover_overview(),
        "absences": compute_absence_overview(),
        "departments": DEPARTMENTS,
    }
