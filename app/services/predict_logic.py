"""
Feature engineering pour le module prédictif absences.
Transforme l'historique de congés brut en features exploitables par un modèle,
et fournit une baseline + un modèle scikit-learn simple.

Pour le turnover : un modèle RandomForest a été testé et évalué en
validation croisée (5 folds, seed=42) sur le dataset synthétique :
AUC moyen = 0.549 (écart-type 0.025), soit une capacité de discrimination
quasi nulle (0.5 = aléatoire). Le signal simulé n'est pas assez fort pour
justifier un modèle ML à ce stade -> remplacé par une règle métier
transparente (compute_turnover_risk_rule_based). Le code d'entraînement/
diagnostic ML est conservé ci-dessous à titre de documentation de la
démarche de validation, mais n'est plus utilisé en production.
"""
import os
import joblib
from collections import defaultdict

import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, mean_absolute_error, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

from app.core.config import settings
from app.services.predict_data import DEPARTMENTS, generate_dataset, generate_turnover_dataset

# =========================================================================
# ABSENCES — modèle ML (conservé, MAE raisonnable et cohérent)
# =========================================================================

def build_features(dataset: dict) -> pd.DataFrame:
    """
    Construit une ligne de features par employé :
    - département (encodé)
    - ancienneté (mois)
    - nombre total de jours d'absence pris (hors congé annuel)
    - nombre de congés maladie
    - target : nombre de jours d'absence à venir (simulé pour l'entraînement)
    """
    leaves_by_employee = defaultdict(list)
    for leave in dataset["leaves"]:
        leaves_by_employee[leave["employee_id"]].append(leave)

    rows = []
    for emp in dataset["employees"]:
        emp_id = emp["employee_id"]
        emp_leaves = leaves_by_employee.get(emp_id, [])

        total_absence_days = sum(
            l["duration_days"] for l in emp_leaves if l["leave_type"] != "annual"
        )
        sick_count = sum(1 for l in emp_leaves if l["leave_type"] == "sick")
        total_leaves_count = len(emp_leaves)

        rows.append({
            "employee_id": emp_id,
            "department": emp["department"],
            "seniority_months": emp["seniority_months"],
            "total_absence_days": total_absence_days,
            "sick_count": sick_count,
            "total_leaves_count": total_leaves_count,
        })

    df = pd.DataFrame(rows)
    df = pd.get_dummies(df, columns=["department"], prefix="dept")
    return df


def simulate_target(df: pd.DataFrame) -> pd.Series:
    """
    Cible simulée pour l'entraînement : approxime le nombre de jours d'absence
    futurs à partir du comportement passé (bruit ajouté pour réalisme).
    À remplacer par de vraies données historiques une fois le backend fournit
    un vrai historique multi-période.
    """
    import numpy as np
    base = df["total_absence_days"] * 0.8 + df["sick_count"] * 1.5
    noise = np.random.normal(0, 1.0, size=len(df))
    return (base + noise).clip(lower=0)


def train_baseline_model():
    """Entraîne un RandomForestRegressor sur le dataset synthétique et retourne le modèle + son MAE."""
    dataset = generate_dataset(num_employees=200, random_state=42)
    df = build_features(dataset)
    y = simulate_target(df)
    X = df.drop(columns=["employee_id"])

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)

    return model, mae, list(X.columns)


def predict_absences(employee_features: dict, model, feature_columns: list[str]) -> float:
    """Prédit le nombre de jours d'absence pour un employé donné, à partir du modèle entraîné."""
    row = {col: 0 for col in feature_columns}
    for key, value in employee_features.items():
        matching_col = f"dept_{value}" if key == "department" else key
        if matching_col in row:
            row[matching_col] = value if key != "department" else 1
    df_row = pd.DataFrame([row])
    return float(model.predict(df_row)[0])


# =========================================================================
# TURNOVER — règle métier en production (voir justification en en-tête)
# =========================================================================
def compute_turnover_risk_rule_based(
    seniority_months: int,
    sick_count: int,
    total_absence_days: float,
    department: str,
) -> dict:
    """
    Risque de départ — règle métier transparente (pas de ML : AUC=0.549 en
    validation croisée, signal insuffisant, voir diagnose_turnover_signal()).
    Seuils lus depuis Settings (.env), paramétrables sans redéploiement code.
    """
    at_risk_departments = [d.strip() for d in settings.turnover_at_risk_departments.split(",")]

    score = 0.0
    if seniority_months < settings.turnover_seniority_threshold_months:
        score += settings.turnover_seniority_weight
    if sick_count >= settings.turnover_sick_count_threshold:
        score += settings.turnover_sick_weight
    if total_absence_days >= settings.turnover_absence_days_threshold:
        score += settings.turnover_absence_weight
    if department in at_risk_departments:
        score += settings.turnover_department_weight

    score = min(score, 1.0)
    if score < settings.turnover_risk_low_max:
        level = "LOW"
    elif score < settings.turnover_risk_medium_max:
        level = "MEDIUM"
    else:
        level = "HIGH"

    return {"turnover_risk_score": score, "risk_level": level}


# --- Persistance simple du modèle absences (évite le ré-entraînement à chaque appel) ---

_MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "models_store")
os.makedirs(_MODELS_DIR, exist_ok=True)
_ABSENCE_MODEL_PATH = os.path.join(_MODELS_DIR, "absence_model.joblib")

_absence_model_cache: dict = {}


def get_absence_model() -> dict:
    """
    Retourne {"model", "feature_columns", "mae"}, chargé depuis le disque
    si disponible, sinon entraîné une fois puis sauvegardé. Mis en cache
    en mémoire pour ne jamais recharger/ré-entraîner à chaque appel.
    """
    if _absence_model_cache:
        return _absence_model_cache

    if os.path.exists(_ABSENCE_MODEL_PATH):
        data = joblib.load(_ABSENCE_MODEL_PATH)
    else:
        model, mae, feature_columns = train_baseline_model()
        data = {"model": model, "feature_columns": feature_columns, "mae": mae}
        joblib.dump(data, _ABSENCE_MODEL_PATH)

    _absence_model_cache.update(data)
    return _absence_model_cache

# =========================================================================
# TURNOVER — code ML conservé pour documentation / ré-évaluation future
# (NON utilisé en production, voir note en en-tête du fichier)
# =========================================================================

def build_turnover_features(dataset: dict) -> pd.DataFrame:
    leaves_by_employee = defaultdict(list)
    for leave in dataset["leaves"]:
        leaves_by_employee[leave["employee_id"]].append(leave)

    rows = []
    for emp in dataset["employees"]:
        emp_id = emp["employee_id"]
        emp_leaves = leaves_by_employee.get(emp_id, [])
        sick_count = sum(1 for l in emp_leaves if l["leave_type"] == "sick")
        total_absence_days = sum(
            l["duration_days"] for l in emp_leaves if l["leave_type"] != "annual"
        )

        rows.append({
            "employee_id": emp_id,
            "department": emp["department"],
            "seniority_months": emp["seniority_months"],
            "sick_count": sick_count,
            "total_absence_days": total_absence_days,
            "left_company": emp["left_company"],
        })

    df = pd.DataFrame(rows)
    df = pd.get_dummies(df, columns=["department"], prefix="dept")
    return df


def train_turnover_model():
    """
    Entraîne un classifieur de risque de départ (turnover).
    Conservé pour documentation : voir diagnose_turnover_signal() pour
    l'évaluation en validation croisée qui a motivé le passage au rule-based.
    """
    dataset = generate_turnover_dataset(num_employees=300, random_state=42)
    df = build_turnover_features(dataset)
    y = df["left_company"]
    X = df.drop(columns=["employee_id", "left_company"])

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    accuracy = accuracy_score(y_test, y_pred)
    auc = roc_auc_score(y_test, y_proba)

    return model, {"accuracy": accuracy, "auc": auc}, list(X.columns)


def diagnose_turnover_signal():
    """
    Évalue la qualité du signal turnover en validation croisée (5 folds),
    plus fiable qu'un split unique sur un dataset aussi petit et déséquilibré.
    Résultat obtenu (seed=42) : AUC moyen = 0.549, écart-type = 0.025.
    """
    dataset = generate_turnover_dataset(num_employees=300, random_state=42)
    df = build_turnover_features(dataset)
    y = df["left_company"]
    X = df.drop(columns=["employee_id", "left_company"])

    model = RandomForestClassifier(n_estimators=100, random_state=42)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = cross_val_score(model, X, y, cv=cv, scoring="roc_auc")
    print("AUC par fold:", scores)
    print("Moyenne:", scores.mean(), "Écart-type:", scores.std())
    return scores
"""
Diagnostic de robustesse du modèle prédictif absences.

À ajouter dans app/services/predict_logic.py, après train_baseline_model().

IMPORTANT — limite méthodologique à assumer explicitement :
La cible (simulate_target) est calculée directement à partir des features
d'entrée (total_absence_days * 0.8 + sick_count * 1.5 + bruit gaussien).
Le MAE mesure donc la capacité du modèle à retrouver une formule connue,
PAS une vraie capacité prédictive sur un comportement réel. Un MAE bas
ici ne doit jamais être présenté comme une preuve de performance sur des
données réelles — seulement comme une validation que le pipeline
(feature engineering + entraînement + inférence) fonctionne correctement
de bout en bout, en attendant un historique de démonstration plus complet.
"""
from sklearn.model_selection import KFold, cross_val_score
import numpy as np


def diagnose_absence_model_stability():
    """
    Cross-validation (5 folds) du modèle absences pour vérifier la stabilité
    du MAE, au lieu de se fier à un seul split train/test.
    """
    from app.services.predict_data import generate_dataset
    from app.services.predict_logic import build_features, simulate_target
    from sklearn.ensemble import RandomForestRegressor

    dataset = generate_dataset(num_employees=200, random_state=42)
    df = build_features(dataset)
    y = simulate_target(df)
    X = df.drop(columns=["employee_id"])

    model = RandomForestRegressor(n_estimators=100, random_state=42)
    cv = KFold(n_splits=5, shuffle=True, random_state=42)
    scores = -cross_val_score(model, X, y, cv=cv, scoring="neg_mean_absolute_error")

    print("MAE par fold:", scores)
    print("Moyenne:", scores.mean(), "Écart-type:", scores.std())
    print(
        "\nRAPPEL: ce MAE mesure la capacité à retrouver une formule simulée, "
        "pas une vraie performance prédictive (voir docstring)."
    )
    return scores


def sanity_check_absence_model(model, feature_columns: list[str]) -> dict:
    """
    Vérifie des propriétés de bon sens du modèle, indépendamment de la
    métrique globale — utile pour détecter un modèle qui "triche" ou se
    comporte de façon absurde sur des cas limites.

    Retourne un dict de résultats {nom_du_test: (passed: bool, détail)}.
    """
    from app.services.predict_logic import predict_absences

    results = {}

    # Test 1 : jamais de prédiction négative
    base_case = {
        "department": "Engineering",
        "seniority_months": 12,
        "total_absence_days": 3,
        "sick_count": 1,
        "total_leaves_count": 2,
    }
    pred = predict_absences(base_case, model, feature_columns)
    results["no_negative_prediction"] = (pred >= 0, f"prédiction={pred:.2f}")

    # Test 2 : monotonie — plus de sick_count => prédiction plus haute (ou égale)
    low_sick = {**base_case, "sick_count": 0}
    high_sick = {**base_case, "sick_count": 5}
    pred_low = predict_absences(low_sick, model, feature_columns)
    pred_high = predict_absences(high_sick, model, feature_columns)
    results["monotonic_sick_count"] = (
        pred_high >= pred_low,
        f"sick=0 -> {pred_low:.2f}, sick=5 -> {pred_high:.2f}",
    )

    # Test 3 : monotonie — plus de total_absence_days => prédiction plus haute (ou égale)
    low_absence = {**base_case, "total_absence_days": 0}
    high_absence = {**base_case, "total_absence_days": 15}
    pred_low_abs = predict_absences(low_absence, model, feature_columns)
    pred_high_abs = predict_absences(high_absence, model, feature_columns)
    results["monotonic_absence_days"] = (
        pred_high_abs >= pred_low_abs,
        f"absence=0 -> {pred_low_abs:.2f}, absence=15 -> {pred_high_abs:.2f}",
    )

    # Test 4 : robustesse sur toutes les valeurs de département connues
    from app.services.predict_data import DEPARTMENTS
    dept_predictions = {}
    all_valid = True
    for dept in DEPARTMENTS:
        case = {**base_case, "department": dept}
        try:
            p = predict_absences(case, model, feature_columns)
            dept_predictions[dept] = round(p, 2)
            if p < 0:
                all_valid = False
        except Exception as exc:
            all_valid = False
            dept_predictions[dept] = f"ERREUR: {exc}"
    results["all_departments_valid"] = (all_valid, dept_predictions)

    # Test 5 : cas extrême (nouvel employé, aucun historique)
    new_employee = {
        "department": "Direction",
        "seniority_months": 0,
        "total_absence_days": 0,
        "sick_count": 0,
        "total_leaves_count": 0,
    }
    pred_new = predict_absences(new_employee, model, feature_columns)
    results["new_employee_no_crash"] = (pred_new >= 0, f"prédiction={pred_new:.2f}")

    return results


def run_full_absence_diagnostics():
    """Lance cross-validation + sanity checks et affiche un résumé clair."""
    from app.services.predict_logic import train_baseline_model

    print("=" * 60)
    print("1. STABILITÉ (cross-validation 5 folds)")
    print("=" * 60)
    diagnose_absence_model_stability()

    print("\n" + "=" * 60)
    print("2. SANITY CHECKS (comportement métier de bon sens)")
    print("=" * 60)
    model, mae, feature_columns = train_baseline_model()
    results = sanity_check_absence_model(model, feature_columns)

    all_passed = True
    for test_name, (passed, detail) in results.items():
        status = "OK " if passed else "FAIL"
        print(f"[{status}] {test_name}: {detail}")
        if not passed:
            all_passed = False

    print("\n" + ("TOUS LES TESTS PASSENT" if all_passed else "AU MOINS UN TEST A ÉCHOUÉ"))
    return all_passed