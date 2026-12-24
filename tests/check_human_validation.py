import sys
import json
import pandas as pd

from pathlib import Path
from copy import deepcopy

root = Path(sys.argv[1])

sys.path.insert(0, str(root / "src"))

from quality_assistant.human_validation import (
    validate_quality_report
)

from quality_assistant.config import (
    PROVISIONAL_REPORTS_DIR,
    ASSISTANT_METRICS_DIR
)

files = {
    "Conforme":
    "QC-9BAEAA3423F343BF83E0456DF900975B_20261223_102131_842937.json",

    "Défectueux":
    "QC-9B700778BD8545AF90DD55D9A83A969B_20261223_102131_875357.json"
}

records = []

def check(category, name, condition):

    records.append({
        "Produit": category,
        "Controle": name,
        "Reussi": bool(condition)
    })

for category, filename in files.items():

    report = json.loads(
        (PROVISIONAL_REPORTS_DIR / filename)
        .read_text(encoding="utf-8")
    )

    original = deepcopy(report)

    opposite = (
        "Défectueux"
        if category == "Conforme"
        else "Conforme"
    )

    # Confirmation

    confirmed = validate_quality_report(
        deepcopy(report),
        operator_id="OP_TEST_001",
        final_decision=category,
        comment="Confirmation simulée.",
        simulation=True
    )

    check(
        category,
        "Confirmation",
        confirmed["validation_humaine"][
            "decision_finale"
        ] == category
    )

    # Correction

    correction_input = deepcopy(report)

    corrected = validate_quality_report(
        correction_input,
        operator_id="OP_TEST_002",
        final_decision=opposite,
        comment="Correction expérimentale simulée.",
        simulation=True
    )

    check(
        category,
        "Correction",
        corrected["validation_humaine"][
            "decision_finale"
        ] == opposite
    )

    check(
        category,
        "Décision automatique conservée",
        corrected["resultats"] == original["resultats"]
    )

    check(
        category,
        "Original préservé",
        correction_input == original
    )

    check(
        category,
        "Identifiant conservé",
        corrected["identification"]
        == original["identification"]
    )

    check(
        category,
        "Historique enregistré",
        len(corrected["tracabilite"]["historique"]) == 1
    )

    check(
        category,
        "Version incrémentée",
        corrected["tracabilite"]["version_rapport"] == 2
    )

    check(
        category,
        "Opérateur enregistré",
        corrected["validation_humaine"]["operateur"]
        == "OP_TEST_002"
    )

    check(
        category,
        "Interprétation conservée",
        corrected["interpretation_finale"]
        == original["interpretation_finale"]
    )

    # Scénarios invalides

    invalid_cases = [

        ("Opérateur vide",
         report, "", category, ""),

        ("Décision inconnue",
         report, "OP_TEST", "Inconnue", ""),

        ("Correction sans justification",
         report, "OP_TEST", opposite, ""),

        ("Double validation",
         confirmed, "OP_TEST", category, ""),

        ("Justification vide",
         report, "OP_TEST", opposite, "   ")
    ]

    for name, data, operator, decision, comment in invalid_cases:

        try:

            validate_quality_report(
                deepcopy(data),
                operator_id=operator,
                final_decision=decision,
                comment=comment,
                simulation=True
            )

            rejected = False

        except (ValueError, TypeError):

            rejected = True

        check(category, name, rejected)

df = pd.DataFrame(records)

print("=" * 70)
print("TEST DE VALIDATION HUMAINE")
print("=" * 70)

print(
    df.pivot(
        index="Controle",
        columns="Produit",
        values="Reussi"
    ).to_string()
)

print("\n=== Bilan ===\n")

print("Contrôles :", len(df))
print("Réussis :", df["Reussi"].sum())
print("Échoués :", (~df["Reussi"]).sum())

print(
    f"Taux de réussite : "
    f"{df['Reussi'].mean() * 100:.2f} %"
)

df.to_csv(
    ASSISTANT_METRICS_DIR /
    "human_validation_module_tests.csv",
    index=False
)

if not df["Reussi"].all():

    sys.exit(1)

print("\nModule de validation humaine validé.")
