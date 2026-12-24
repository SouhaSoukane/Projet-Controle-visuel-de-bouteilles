import sys
import json
import time
import numpy as np
import pandas as pd

from pathlib import Path
from copy import deepcopy

project_root = Path(sys.argv[1])

sys.path.insert(
    0,
    str(project_root / "src")
)

from quality_assistant import report_builder

from quality_assistant.config import (

    PROVISIONAL_REPORTS_DIR,

    ASSISTANT_METRICS_DIR
)

# ============================================================
# Paramètres expérimentaux
# ============================================================

N_REPETITIONS = 100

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

test_records = []

performance_records = []

timing_records = []

print("=" * 75)
print("ÉVALUATION DU MODE RAPIDE")
print("=" * 75)

# ============================================================
# Analyse des deux produits
# ============================================================

for category, filename in reference_files.items():

    with (
        PROVISIONAL_REPORTS_DIR / filename
    ).open(
        "r",
        encoding="utf-8"
    ) as file:

        archive = json.load(file)

    report_data = {

        key: deepcopy(archive[key])

        for key in base_sections
    }

    original_data = deepcopy(report_data)

    # Première construction hors chronométrage

    report = report_builder.build_assistant_report(

        report_data,

        mode="rapide"
    )

    print("\n" + "=" * 75)
    print("PRODUIT", category.upper())
    print("=" * 75)

    print(
        "\nImage :",
        report["produit"]["image"]
    )

    print(
        "Décision :",
        report["resultats"]["decision_automatique"]
    )

    print(
        "Score :",
        round(
            report["resultats"]["score_anomalie"],
            6
        )
    )

    print("\n=== Interprétation ===\n")

    print(
        report["interpretation_finale"]["texte"]
    )

    # ========================================================
    # Contrôles fonctionnels
    # ========================================================

    checks = {

        "Mode rapide":
            report["tracabilite"][
                "mode_fonctionnement"
            ] == "rapide",

        "Rapport provisoire":
            report["tracabilite"][
                "statut_rapport"
            ] == "Provisoire",

        "Version initiale":
            report["tracabilite"][
                "version_rapport"
            ] == 1,

        "Identifiant conservé":
            report["identification"]
            == original_data["identification"],

        "Image conservée":
            report["produit"]
            == original_data["produit"],

        "Résultats automatiques conservés":
            report["resultats"]
            == original_data["resultats"],

        "Références conservées":
            report["justifications"]
            == original_data["justifications"],

        "Interprétation identique":
            report["interpretation_finale"]["texte"]
            == archive["interpretation_finale"]["texte"],

        "Origine déterministe":
            report["interpretation_finale"]["origine"]
            == "Moteur déterministe",

        "Recommandations identiques":
            report["interpretation_finale"]["recommandations"]
            == archive["interpretation_finale"]["recommandations"],

        "LLM non utilisé":
            report["generation_llm"]["utilise"] is False,

        "Absence de texte généré":
            report["generation_llm"]["texte_original"]
            is None,

        "Aucun token généré":
            report["generation_llm"]["tokens_generes"]
            == 0,

        "Aucun temps de génération":
            report["generation_llm"]["temps_generation_s"]
            == 0,

        "Vérification linguistique non applicable":
            report["verification_llm"]["effectuee"]
            is False,

        "Aucune acceptation LLM déclarée":
            report["verification_llm"]["texte_accepte"]
            is None,

        "Aucun recours au secours":
            report["verification_llm"][
                "mecanisme_secours_utilise"
            ] is False,

        "Validation humaine obligatoire":
            report["tracabilite"][
                "validation_obligatoire"
            ] is True,

        "Validation en attente":
            report["validation_humaine"]["statut"]
            == "En attente",

        "Décision finale absente":
            report["validation_humaine"][
                "decision_finale"
            ] is None,

        "Historique initial vide":
            report["tracabilite"]["historique"]
            == [],

        "Rapport original préservé":
            report_data == original_data,

        "Qwen non chargé":
            "llama_cpp" not in sys.modules,

        "Générateur non importé":
            "quality_assistant.llm_generator"
            not in sys.modules,

        "Sérialisation JSON":
            json.loads(
                json.dumps(
                    report,
                    allow_nan=False
                )
            ) == report
    }

    print("\n=== Contrôles fonctionnels ===\n")

    for name, value in checks.items():

        status = (
            "Réussi" if value else "Échoué"
        )

        print(f"{name:<52} {status}")

        test_records.append({

            "Produit": category,

            "Controle": name,

            "Reussi": bool(value)
        })

    # ========================================================
    # Mesures temporelles
    # ========================================================

    durations = []

    for repetition in range(N_REPETITIONS):

        start = time.perf_counter_ns()

        repeated_report = (
            report_builder.build_assistant_report(

                report_data,

                mode="rapide"
            )
        )

        elapsed_ms = (

            time.perf_counter_ns() - start

        ) / 1_000_000

        durations.append(elapsed_ms)

        timing_records.append({

            "Produit": category,

            "Repetition": repetition + 1,

            "Temps_ms": elapsed_ms
        })

        if (
            repeated_report["interpretation_finale"]
            != report["interpretation_finale"]
        ):

            raise RuntimeError(
                "Interprétation non reproductible."
            )

        if repeated_report["resultats"] != original_data["resultats"]:

            raise RuntimeError(
                "Résultats modifiés pendant les répétitions."
            )

    if report_data != original_data:

        raise RuntimeError(
            "Rapport original modifié."
        )

    durations = np.array(durations)

    performance_records.append({

        "Produit": category,

        "Repetitions": N_REPETITIONS,

        "Temps_moyen_ms": durations.mean(),

        "Temps_median_ms": np.median(durations),

        "Temps_min_ms": durations.min(),

        "Temps_max_ms": durations.max(),

        "Ecart_type_ms": durations.std(ddof=1),

        "Percentile_95_ms": np.percentile(
            durations,
            95
        )
    })

    print("\n=== Performances ===\n")

    print("Répétitions :", N_REPETITIONS)

    print(
        f"Temps moyen : "
        f"{durations.mean():.4f} ms"
    )

    print(
        f"Temps médian : "
        f"{np.median(durations):.4f} ms"
    )

    print(
        f"Percentile 95 : "
        f"{np.percentile(durations, 95):.4f} ms"
    )

# ============================================================
# Synthèse générale
# ============================================================

df_tests = pd.DataFrame(test_records)

df_performance = pd.DataFrame(
    performance_records
)

df_timings = pd.DataFrame(
    timing_records
)

print("\n" + "=" * 75)
print("BILAN DU MODE RAPIDE")
print("=" * 75)

total = len(df_tests)

success = int(
    df_tests["Reussi"].sum()
)

print("\nNombre de contrôles :", total)

print("Contrôles réussis :", success)

print("Contrôles échoués :", total - success)

print(
    f"Taux de réussite : "
    f"{100 * success / total:.2f} %"
)

print(
    "Constructions chronométrées :",
    len(df_timings)
)

print(
    f"Temps moyen global : "
    f"{df_timings['Temps_ms'].mean():.4f} ms"
)

print("Générations Qwen : 0")

print("\n=== Performances par produit ===\n")

print(
    df_performance.round(5).to_string(
        index=False
    )
)

# ============================================================
# Sauvegarde des mesures
# ============================================================

df_tests.to_csv(

    ASSISTANT_METRICS_DIR /
    "fast_report_functional_tests.csv",

    index=False
)

df_performance.to_csv(

    ASSISTANT_METRICS_DIR /
    "fast_report_performance.csv",

    index=False
)

df_timings.to_csv(

    ASSISTANT_METRICS_DIR /
    "fast_report_individual_timings.csv",

    index=False
)

print("\nRésultats sauvegardés avec succès.")

if success != total:

    sys.exit(1)
