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

from quality_assistant.llm_verifier import (
    verify_llm_interpretation_v2
)

# ============================================================
# 1. Rapports expérimentaux de référence
# ============================================================

reference_files = {

    "Conforme":
        "QC-9BAEAA3423F343BF83E0456DF900975B_20261223_102131_842937.json",

    "Défectueux":
        "QC-9B700778BD8545AF90DD55D9A83A969B_20261223_102131_875357.json"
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

control_records = []

summary_records = []

print("=" * 75)
print("REPRODUCTIBILITÉ DU VÉRIFICATEUR LINGUISTIQUE")
print("=" * 75)

# ============================================================
# 2. Vérification des deux rapports
# ============================================================

for category, filename in reference_files.items():

    report_path = (
        PROVISIONAL_REPORTS_DIR / filename
    )

    with report_path.open(
        "r",
        encoding="utf-8"
    ) as file:

        archived = json.load(file)

    report_data = {

        key: deepcopy(archived[key])

        for key in base_sections
    }

    original_data = deepcopy(report_data)

    archived_generation = archived["generation_llm"]

    expected = archived["verification_llm"]

    expected_interpretation = archived[
        "interpretation_finale"
    ]

    # Reconstruction de l'entrée originale

    generation = {

        "texte_genere":
            archived_generation["texte_original"],

        "fin_generation":
            archived_generation["fin_generation"],

        "version_prompt":
            archived_generation["version_prompt"]
    }

    # Exécution du vérificateur restauré

    start = time.perf_counter()

    obtained = verify_llm_interpretation_v2(
        report_data,
        generation
    )

    duration_ms = (
        time.perf_counter() - start
    ) * 1000

    print("\n" + "=" * 75)

    print("PRODUIT", category.upper())

    print("=" * 75)

    print("\n=== Texte original de Qwen ===\n")

    print(generation["texte_genere"])

    print("\n=== Texte final obtenu ===\n")

    print(obtained["texte_final"])

    print("\n=== Comparaison des contrôles ===\n")

    expected_controls = expected[
        "details_controles"
    ]

    obtained_controls = obtained[
        "details_controles"
    ]

    all_control_names = sorted(

        set(expected_controls)
        | set(obtained_controls)
    )

    for control_name in all_control_names:

        expected_value = expected_controls.get(
            control_name
        )

        obtained_value = obtained_controls.get(
            control_name
        )

        identical = (
            control_name in expected_controls
            and control_name in obtained_controls
            and expected_value == obtained_value
        )

        control_records.append({

            "Produit": category,

            "Controle": control_name,

            "Attendu": expected_value,

            "Obtenu": obtained_value,

            "Identique": identical
        })

        status = (
            "Identique"
            if identical
            else "Différent"
        )

        print(f"{control_name:<42} {status}")

    # ========================================================
    # 3. Comparaison des résultats globaux
    # ========================================================

    checks = {

        "Version_identique":
            obtained["version_verificateur"]
            == expected["version"],

        "Nombre_controles_identique":
            obtained["nombre_controles"]
            == expected["nombre_controles"]
            == 16,

        "Nombre_reussis_identique":
            obtained["controles_reussis"]
            == expected["controles_reussis"],

        "Echecs_identiques":
            sorted(obtained["controles_echoues"])
            == sorted(expected["controles_echoues"]),

        "Details_identiques":
            obtained_controls == expected_controls,

        "Acceptation_identique":
            obtained["texte_llm_accepte"]
            == expected["texte_accepte"],

        "Secours_identique":
            obtained["mecanisme_secours_utilise"]
            == expected["mecanisme_secours_utilise"],

        "Texte_final_identique":
            obtained["texte_final"]
            == expected_interpretation["texte"],

        "Origine_identique":
            obtained["origine_texte_final"]
            == expected_interpretation["origine"],

        "Rapport_original_preserve":
            original_data == report_data,

        "Validation_en_attente":
            obtained["validation_humaine"]
            == "En attente",

        "Qwen_non_charge":
            "llama_cpp" not in sys.modules
    }

    print("\n=== Résultats globaux ===\n")

    for name, value in checks.items():

        status = (
            "Réussi" if value else "Échoué"
        )

        print(f"{name:<42} {status}")

    summary_records.append({

        "Produit": category,

        "Controles_attendus":
            expected["nombre_controles"],

        "Controles_reussis_attendus":
            expected["controles_reussis"],

        "Controles_reussis_obtenus":
            obtained["controles_reussis"],

        "Texte_accepte":
            obtained["texte_llm_accepte"],

        "Secours_utilise":
            obtained["mecanisme_secours_utilise"],

        "Texte_final_identique":
            checks["Texte_final_identique"],

        "Tests_reussis": sum(checks.values()),

        "Nombre_tests": len(checks),

        "Reproductible": all(checks.values()),

        "Temps_ms": duration_ms
    })

    print(
        f"\nTemps de vérification : "
        f"{duration_ms:.4f} ms"
    )

# ============================================================
# 4. Synthèse
# ============================================================

df_controls = pd.DataFrame(control_records)

df_summary = pd.DataFrame(summary_records)

print("\n" + "=" * 75)
print("SYNTHÈSE DE LA REPRODUCTIBILITÉ")
print("=" * 75)

print("\n")

print(
    df_summary[
        [
            "Produit",
            "Controles_reussis_attendus",
            "Controles_reussis_obtenus",
            "Reproductible"
        ]
    ].to_string(index=False)
)

identical_count = int(
    df_controls["Identique"].sum()
)

total_count = len(df_controls)

global_success = int(
    df_summary["Tests_reussis"].sum()
)

global_total = int(
    df_summary["Nombre_tests"].sum()
)

print("\n=== Bilan ===\n")

print("Rapports analysés :", len(df_summary))

print(
    "Contrôles linguistiques identiques :",
    identical_count,
    "/",
    total_count
)

print(
    "Tests globaux réussis :",
    global_success,
    "/",
    global_total
)

print(
    f"Taux de reproduction des contrôles : "
    f"{100 * identical_count / total_count:.2f} %"
)

print(
    "Interprétations finales identiques :",
    int(df_summary["Texte_final_identique"].sum()),
    "/",
    len(df_summary)
)

print(
    f"Temps moyen de vérification : "
    f"{df_summary['Temps_ms'].mean():.4f} ms"
)

print("Nouvelle génération Qwen : Non")

# ============================================================
# 5. Sauvegarde
# ============================================================

df_controls.to_csv(

    ASSISTANT_METRICS_DIR /
    "verifier_reproduction_controls.csv",

    index=False
)

df_summary.to_csv(

    ASSISTANT_METRICS_DIR /
    "verifier_reproduction_summary.csv",

    index=False
)

if (
    total_count != 32
    or identical_count != total_count
    or global_success != global_total
):

    sys.exit(1)

print("\nReproductibilité du vérificateur validée.")
