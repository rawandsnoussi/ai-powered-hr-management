"""Génère un jeu de données entièrement synthétique pour les démonstrations."""
import random
from datetime import date, timedelta

DEPARTMENTS = [
    "Engineering", "Operations", "Infrastructure",
    "Data", "Project Management", "People",
    "Sales", "Management"
]

LEAVE_TYPES_WEIGHTED = [
    ("annual", 0.55),
    ("sick", 0.20),
    ("authorized_absence", 0.10),
    ("unpaid", 0.05),
    ("exceptional", 0.05),
    ("maternity", 0.02),
    ("paternity", 0.02),
    ("marriage_employee", 0.01),
]


def _pick_leave_type(rng: random.Random) -> str:
    r = rng.random()
    cumulative = 0.0
    for leave_type, weight in LEAVE_TYPES_WEIGHTED:
        cumulative += weight
        if r <= cumulative:
            return leave_type
    return "annual"


def generate_employee(employee_id: int, rng: random.Random) -> dict:
    department = rng.choice(DEPARTMENTS)
    seniority_months = rng.randint(3, 60)
    return {
        "employee_id": f"emp-{employee_id:03d}",
        "department": department,
        "seniority_months": seniority_months,
    }


def generate_leave_history(employee: dict, rng: random.Random, months_back: int = 12) -> list[dict]:
    """Génère un historique de congés réaliste pour un employé sur N mois."""
    history = []
    today = date.today()
    start_period = today - timedelta(days=months_back * 30)

    # nombre de congés pris dans la période, variable selon profil
    num_leaves = rng.randint(2, 8)

    for _ in range(num_leaves):
        leave_type = _pick_leave_type(rng)
        start_offset = rng.randint(0, months_back * 30)
        leave_start = start_period + timedelta(days=start_offset)

        duration_days = {
            "annual": rng.choice([1, 2, 3, 5]),
            "sick": rng.choice([1, 2, 3]),
            "authorized_absence": 0.5,
            "unpaid": rng.choice([1, 2]),
            "exceptional": rng.choice([1, 2, 3]),
            "maternity": 90,
            "paternity": rng.choice([7, 10]),
            "marriage_employee": 3,
        }.get(leave_type, 1)

        history.append({
            "employee_id": employee["employee_id"],
            "leave_type": leave_type,
            "start_date": leave_start.isoformat(),
            "duration_days": duration_days,
        })

    return history


def generate_dataset(num_employees: int = 80, random_state: int = 42) -> dict:
    """
    Génère le dataset absences (employés + congés).
    random_state fixe la graine pour des résultats reproductibles entre runs.
    """
    rng = random.Random(random_state)
    employees = [generate_employee(i, rng) for i in range(1, num_employees + 1)]
    leaves = []
    for emp in employees:
        leaves.extend(generate_leave_history(emp, rng))
    return {"employees": employees, "leaves": leaves}


def generate_employee_with_turnover(employee_id: int, rng: random.Random) -> dict:
    emp = generate_employee(employee_id, rng)
    leave_history = generate_leave_history(emp, rng)

    sick_count = sum(1 for l in leave_history if l["leave_type"] == "sick")
    total_absence = sum(l["duration_days"] for l in leave_history if l["leave_type"] != "annual")

    base_risk = 0.10
    if emp["seniority_months"] < 12:
        base_risk += 0.15
    if emp["department"] in ["Sales", "Engineering"]:
        base_risk += 0.05
    if sick_count >= 3:
        base_risk += 0.20
    if total_absence >= 8:
        base_risk += 0.15

    emp["left_company"] = 1 if rng.random() < base_risk else 0
    emp["_leave_history"] = leave_history  # réutilisé plus bas, pas régénéré
    return emp


def generate_turnover_dataset(num_employees: int = 300, random_state: int = 42) -> dict:
    """
    Génère le dataset turnover (employés + congés + label left_company).
    random_state fixe la graine pour des résultats reproductibles entre runs.
    """
    rng = random.Random(random_state)
    employees = [generate_employee_with_turnover(i, rng) for i in range(1, num_employees + 1)]
    leaves = []
    for emp in employees:
        leaves.extend(emp.pop("_leave_history"))
    return {"employees": employees, "leaves": leaves}