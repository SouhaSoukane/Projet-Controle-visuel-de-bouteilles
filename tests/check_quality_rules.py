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

# ============================================================
# 1. Récupération des rapports originaux
# ============================================================

expected_reports = {

    "Conforme":
        "QC-9BAEAA3423F343BF83E0456DF900975B",

    "Défectueux":
        "QC-9B700778BD8545AF90DD55D9A83A969B"
}

reports = {}

base_sections = [

    "identification",

    "produit",

    "systeme_detection",

    "resultats",

    "justifications",

    "limites",

    "validation_humaine"
]

for category, report_id in expected_reports.items():

    files = sorted(

        PROVISIONAL_REPORTS_DIR.glob(
            f"{report_id}*.json"
        )
    )

    if not files:

        raise FileNotFoundError(
            f"Rapport introuvable : {report_id}"
        )

    with files[-1].open(
        "r",
        encoding="utf-8"
    ) as file:

        full_report = json.load(file)

    if full_report["identification"]["rapport_id"] != report_id:

        raise ValueError(
            "Identifiant du rapport incohérent."
        )

    reports[category] = {

        key: deepcopy(full_report[key])

        for key in base_sections
    }

    print(
        category,
        "-",
        reports[category]["produit"]["image"]
    )

normal = reports["Conforme"]

defective = reports["Défectueux"]

# ============================================================
# 2. Construction des scénarios
# ============================================================

scenarios = []


def add_test(name, report, expected):

    scenarios.append({

        "name": name,

        "report": deepcopy(report),

        "expected": expected
    })


add_test(
    "Rapport conforme valide",
    normal,
    True
)

add_test(
    "Rapport défectueux valide",
    defective,
    True
)

# Score modifié

modified = deepcopy(normal)

modified["resultats"]["score_anomalie"] += 2

add_test(
    "Score modifié",
    modified,
    False
)

# Prédiction inversée

modified = deepcopy(normal)

modified["resultats"]["prediction"] = 1

add_test(
    "Prédiction inversée",
    modified,
    False
)

# Seuil incorrect

modified = deepcopy(defective)

modified["resultats"]["seuil_decision"] += 1

add_test(
    "Seuil incorrect",
    modified,
    False
)

# Voisin manquant

modified = deepcopy(normal)

modified["justifications"]["references"].pop()

add_test(
    "Voisin manquant",
    modified,
    False
)

# Distance négative

modified = deepcopy(defective)

modified["justifications"]["references"][0][
    "distance"
] = -1.0

add_test(
    "Distance négative",
    modified,
    False
)

# Écart au seuil incorrect

modified = deepcopy(normal)

modified["resultats"]["ecart_au_seuil"] = 100

add_test(
    "Écart au seuil incorrect",
    modified,
    False
)

# Score non numérique

modified = deepcopy(normal)

modified["resultats"]["score_anomalie"] = "invalide"

add_test(
    "Score non numérique",
    modified,
    False
)

# Décision textuelle incorrecte

modified = deepcopy(defective)

modified["resultats"][
    "decision_automatique"
] = "Conforme"

add_test(
    "Décision textuelle incorrecte",
    modified,
    False
)

# ============================================================
# 3. Exécution des tests
# ============================================================

records = []

start = time.perf_counter()

for index, scenario in enumerate(
    scenarios,
    start=1
):

    report = scenario["report"]

    original = deepcopy(report)

    unexpected_error = False

    accepted = False

    output_valid = True

    test_start = time.perf_counter()

    try:

        enriched = apply_quality_rules(
            report
        )

        accepted = True

        rules = enriched["moteur_regles"]

        expected_rule = (

            "REGLE_01"

            if original["resultats"]["prediction"] == 0

            else "REGLE_02"
        )

        output_valid = (

            rules["regle_appliquee"] == expected_rule

            and rules["coherence_numerique"] is True

            and rules["validation_humaine_requise"] is True

            and bool(rules["recommandations"])
        )

        message = "Rapport accepté"

    except ValueError as error:

        accepted = False

        message = str(error)

    except Exception as error:

        unexpected_error = True

        message = (
            f"{type(error).__name__} : {error}"
        )

    duration_ms = (
        time.perf_counter() - test_start
    ) * 1000

    original_preserved = report == original

    success = (

        accepted == scenario["expected"]

        and not unexpected_error

        and original_preserved

        and output_valid
    )

    records.append({

        "Test_ID": index,

        "Test": scenario["name"],

        "Acceptation_attendue":
            scenario["expected"],

        "Acceptation_obtenue":
            accepted,

        "Original_preserve":
            original_preserved,

        "Erreur_inattendue":
            unexpected_error,

        "Test_reussi":
            success,

        "Temps_ms":
            duration_ms,

        "Message":
            message
    })

total_time = (
    time.perf_counter() - start
) * 1000

df_tests = pd.DataFrame(records)

print("\n" + "=" * 70)
print("TESTS FONCTIONNELS DU MOTEUR DE RÈGLES")
print("=" * 70)

print(

    df_tests[
        [
            "Test_ID",
            "Test",
            "Test_reussi",
            "Original_preserve"
        ]
    ].to_string(index=False)
)

# ============================================================
# 4. Bilan
# ============================================================

success_count = int(
    df_tests["Test_reussi"].sum()
)

total_count = len(df_tests)

print("\n=== Bilan ===\n")

print("Nombre de tests :", total_count)

print("Tests réussis :", success_count)

print(
    "Tests échoués :",
    total_count - success_count
)

print(
    f"Taux de réussite : "
    f"{100 * success_count / total_count:.2f} %"
)

print(
    "Rapports originaux conservés :",
    int(df_tests["Original_preserve"].sum())
)

print(
    "Erreurs inattendues :",
    int(df_tests["Erreur_inattendue"].sum())
)

print(
    f"Temps total : {total_time:.4f} ms"
)

print(
    f"Temps moyen : "
    f"{df_tests['Temps_ms'].mean():.4f} ms"
)

# ============================================================
# 5. Sauvegarde
# ============================================================

df_tests.to_csv(

    ASSISTANT_METRICS_DIR /
    "quality_rules_functional_tests.csv",

    index=False
)

if success_count != total_count:

    print("\n=== Détail des échecs ===\n")

    print(

        df_tests.loc[

            ~df_tests["Test_reussi"],

            ["Test", "Message"]
        ].to_string(index=False)
    )

    sys.exit(1)

print("\nComportement du moteur de règles validé.")
