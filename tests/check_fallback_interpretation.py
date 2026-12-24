import sys
import json
import time
import pandas as pd

from pathlib import Path
from copy import deepcopy

project_root = Path(sys.argv[1])

sys.path.insert(
    0,
    str(project_root / "src")
)

from quality_assistant.config import (
    PROVISIONAL_REPORTS_DIR,
    ASSISTANT_METRICS_DIR
)

from quality_assistant.quality_rules import (

    apply_quality_rules,

    generate_fallback_interpretation
)

expected_reports = {

    "Conforme":
        "QC-9BAEAA3423F343BF83E0456DF900975B",

    "Défectueux":
        "QC-9B700778BD8545AF90DD55D9A83A969B"
}

base_sections = [

    "identification",

    "produit",

    "systeme_detection",

    "resultats",

    "justifications",

    "limites",

    "validation_humaine"
]

records = []

for category, report_id in expected_reports.items():

    files = sorted(

        PROVISIONAL_REPORTS_DIR.glob(
            f"{report_id}*.json"
        )
    )

    if not files:

        raise FileNotFoundError(report_id)

    with files[-1].open(
        "r",
        encoding="utf-8"
    ) as file:

        archived_report = json.load(file)

    report_data = {

        key: deepcopy(archived_report[key])

        for key in base_sections
    }

    original_data = deepcopy(report_data)

    archived_interpretation = archived_report[
        "interpretation_finale"
    ]

    expected_text = archived_interpretation[
        "texte"
    ]

    # Reconstruction du résultat

    start = time.perf_counter()

    enriched_report = apply_quality_rules(
        report_data
    )

    generated_text = generate_fallback_interpretation(
        enriched_report
    )

    elapsed_ms = (
        time.perf_counter() - start
    ) * 1000

    rules = enriched_report["moteur_regles"]

    checks = {

        "Texte non vide":
            isinstance(generated_text, str)
            and bool(generated_text.strip()),

        "Texte identique":
            generated_text == expected_text,

        "Décision conservée":
            enriched_report["resultats"][
                "decision_automatique"
            ] == category,

        "Action recommandée identique":
            rules["action_recommandee"]
            == archived_interpretation[
                "action_recommandee"
            ],

        "Recommandations identiques":
            rules["recommandations"]
            == archived_interpretation[
                "recommandations"
            ],

        "Validation humaine obligatoire":
            rules["validation_humaine_requise"] is True,

        "Données originales conservées":
            report_data == original_data,

        "Qwen non chargé":
            "llama_cpp" not in sys.modules
    }

    print("\n" + "=" * 70)

    print("PRODUIT", category.upper())

    print("=" * 70)

    print("\n=== Texte précédemment sauvegardé ===\n")

    print(expected_text)

    print("\n=== Texte restauré ===\n")

    print(generated_text)

    print("\n=== Contrôles ===\n")

    for name, value in checks.items():

        status = (
            "Réussi" if value else "Échoué"
        )

        print(f"{name:<45} {status}")

        records.append({

            "Produit": category,

            "Controle": name,

            "Reussi": bool(value)
        })

    print(
        f"\nTemps de reconstruction : "
        f"{elapsed_ms:.4f} ms"
    )

# ============================================================
# Bilan
# ============================================================

df_results = pd.DataFrame(records)

df_results.to_csv(

    ASSISTANT_METRICS_DIR /
    "fallback_functional_tests.csv",

    index=False
)

total = len(df_results)

success = int(
    df_results["Reussi"].sum()
)

print("\n" + "=" * 70)
print("BILAN DU MÉCANISME DE SECOURS")
print("=" * 70)

print("\nNombre de produits :", len(expected_reports))

print("Nombre de contrôles :", total)

print("Contrôles réussis :", success)

print("Contrôles échoués :", total - success)

print(
    f"Taux de réussite : "
    f"{100 * success / total:.2f} %"
)

if success != total:

    sys.exit(1)

print("\nReproductibilité du mécanisme de secours validée.")
