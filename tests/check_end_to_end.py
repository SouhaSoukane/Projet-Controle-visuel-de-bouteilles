import sys
import os
import json
import time
import math
import psutil
import pymupdf
import pandas as pd

from pathlib import Path
from copy import deepcopy
from unittest.mock import patch

root = Path(sys.argv[1])

sys.path.insert(0, str(root / "src"))

process = psutil.Process(os.getpid())

ram_initial = process.memory_info().rss / 1024**2

start_global = time.perf_counter()

# ============================================================
# 1. Importation des modules
# ============================================================

from quality_assistant import config
from quality_assistant import detector
from quality_assistant import quality_rules
from quality_assistant import llm_verifier
from quality_assistant import llm_runtime
from quality_assistant import llm_generator
from quality_assistant import report_builder
from quality_assistant import human_validation
from quality_assistant import pdf_generator

print("=" * 70)
print("TEST GLOBAL DE RESTAURATION")
print("=" * 70)

print("\nModules importés : 9 / 9")

# ============================================================
# 2. Initialisation du détecteur
# ============================================================

start = time.perf_counter()

info = detector.initialize_detector()

loading_time = time.perf_counter() - start

print("\nDétecteur :", info["modele"])

print("Device :", info["device"])

print("Références :", info["references_disponibles"])

print(f"Temps de chargement : {loading_time:.4f} s")

# ============================================================
# 3. Images expérimentales
# ============================================================

cases = [

    {
        "image": root / "data/bottle/train/good/067.png",
        "decision": "Conforme",
        "score": 3.6389528274536134
    },

    {
        "image": root / "data/bottle/test/contamination/015.png",
        "decision": "Défectueux",
        "score": 9.444367980957031
    }
]

output_dir = (

    config.ASSISTANT_DIR
    / "integration_tests"
    / "end_to_end"
)

output_dir.mkdir(parents=True, exist_ok=True)

records = []

control_records = []

# ============================================================
# 4. Exécution de la chaîne complète
# ============================================================

for case in cases:

    image_path = case["image"]

    print("\n" + "=" * 70)

    print("ANALYSE :", image_path.name)

    print("=" * 70)

    start_product = time.perf_counter()

    # Détection et construction du rapport

    report = report_builder.analyze_and_build_report(
        image_path,
        mode="rapide"
    )

    original = deepcopy(report)

    analysis_duration = (
        time.perf_counter() - start_product
    )

    # Sauvegarde JSON

    with patch.object(

        report_builder,

        "PROVISIONAL_REPORTS_DIR",

        output_dir

    ):

        json_path = report_builder.save_assistant_report(
            report
        )

    restored = json.loads(
        json_path.read_text(encoding="utf-8")
    )

    # Validation simulée

    start_validation = time.perf_counter()

    validated = human_validation.validate_quality_report(

        report,

        operator_id="OP_INTEGRATION_TEST",

        final_decision=report[
            "resultats"
        ]["decision_automatique"],

        comment="Confirmation simulée du test d'intégration.",

        simulation=True
    )

    validation_duration = (
        time.perf_counter() - start_validation
    )

    # Export PDF

    with patch.object(

        pdf_generator,

        "PDF_SIMULATION_DIR",

        output_dir

    ):

        pdf_result = (
            pdf_generator.generate_complete_quality_pdf(

                validated,

                image_path
            )
        )

    pdf_path = Path(pdf_result["Chemin"])

    product_duration = (
        time.perf_counter() - start_product
    )

    # Vérification du PDF

    with pymupdf.open(pdf_path) as document:

        pdf_text = "\n".join(
            page.get_text()
            for page in document
        )

        pages = len(document)

        images = sum(
            len(page.get_images())
            for page in document
        )

    results = report["resultats"]

    checks = {

        "Détecteur chargé":
            detector.detector_is_loaded(),

        "Score reproduit":
            math.isclose(
                results["score_anomalie"],
                case["score"],
                abs_tol=1e-6,
                rel_tol=0
            ),

        "Décision correcte":
            results["decision_automatique"]
            == case["decision"],

        "Cinq voisins":
            len(
                report["justifications"]["references"]
            ) == 5,

        "Cohérence numérique":
            report["moteur_regles"][
                "coherence_numerique"
            ],

        "Rapport provisoire":
            report["tracabilite"][
                "statut_rapport"
            ] == "Provisoire",

        "Mode rapide":
            report["tracabilite"][
                "mode_fonctionnement"
            ] == "rapide",

        "Texte déterministe":
            report["interpretation_finale"][
                "origine"
            ] == "Moteur déterministe",

        "Qwen non chargé":
            not llm_runtime.is_llm_loaded(),

        "JSON sauvegardé":
            json_path.is_file(),

        "JSON restauré":
            restored == original,

        "Original préservé":
            report == original,

        "Décision finale":
            validated["validation_humaine"][
                "decision_finale"
            ] == case["decision"],

        "Simulation identifiable":
            validated["validation_humaine"][
                "simulation"
            ] is True,

        "Historique enregistré":
            len(
                validated["tracabilite"]["historique"]
            ) == 1,

        "PDF sauvegardé":
            pdf_path.is_file(),

        "Deux pages":
            pages == 2,

        "Six images":
            images == 6,

        "Identifiant dans le PDF":
            report["identification"][
                "rapport_id"
            ] in pdf_text,

        "Mention de simulation":
            "SIMULATION EXPÉRIMENTALE" in pdf_text,

        "Mode rapide dans PDF":
            "Rapide" in pdf_text
    }

    for name, value in checks.items():

        control_records.append({

            "Image": image_path.name,

            "Controle": name,

            "Reussi": bool(value)
        })

    print("\nDécision :", results["decision_automatique"])

    print(
        f"Score : {results['score_anomalie']:.6f}"
    )

    print(
        f"Analyse et rapport : "
        f"{analysis_duration:.4f} s"
    )

    print(
        f"Validation simulée : "
        f"{validation_duration * 1000:.4f} ms"
    )

    print(
        f"Export PDF : "
        f"{pdf_result['Temps_generation_s']:.4f} s"
    )

    print(
        f"Temps total produit : "
        f"{product_duration:.4f} s"
    )

    print(
        "Contrôles réussis :",
        sum(checks.values()),
        "/",
        len(checks)
    )

    for name, value in checks.items():

        if not value:

            print("Échec :", name)

    records.append({

        "Image": image_path.name,

        "Decision":
            results["decision_automatique"],

        "Score":
            results["score_anomalie"],

        "Temps_analyse_rapport_s":
            analysis_duration,

        "Temps_validation_ms":
            validation_duration * 1000,

        "Temps_PDF_s":
            pdf_result["Temps_generation_s"],

        "Temps_total_s":
            product_duration,

        "Taille_PDF_Kio":
            pdf_result["Taille_Kio"],

        "Controles_reussis":
            sum(checks.values()),

        "Nombre_controles":
            len(checks),

        "Succes":
            all(checks.values())
    })

# ============================================================
# 5. Bilan global
# ============================================================

df_results = pd.DataFrame(records)

df_controls = pd.DataFrame(control_records)

ram_final = process.memory_info().rss / 1024**2

total_duration = time.perf_counter() - start_global

print("\n" + "=" * 70)
print("BILAN GLOBAL DE RESTAURATION")
print("=" * 70)

print("\nProduits analysés :", len(df_results))

print("Documents PDF générés :", len(df_results))

print("Contrôles :", len(df_controls))

print("Contrôles réussis :", df_controls["Reussi"].sum())

print(
    f"Taux de réussite : "
    f"{100 * df_controls['Reussi'].mean():.2f} %"
)

print(
    f"Temps moyen par produit : "
    f"{df_results['Temps_total_s'].mean():.4f} s"
)

print(
    f"Temps global avec initialisation : "
    f"{total_duration:.4f} s"
)

print(f"RAM initiale : {ram_initial:.2f} Mio")

print(f"RAM finale : {ram_final:.2f} Mio")

print(
    f"Variation RAM : "
    f"{ram_final - ram_initial:.2f} Mio"
)

print("GPU utilisé : Non")

print("Qwen chargé :", llm_runtime.is_llm_loaded())

print("\nRépertoire :", output_dir)

# Sauvegarde

df_results.to_csv(

    config.ASSISTANT_METRICS_DIR /
    "end_to_end_performance.csv",

    index=False
)

df_controls.to_csv(

    config.ASSISTANT_METRICS_DIR /
    "end_to_end_controls.csv",

    index=False
)

if not df_controls["Reussi"].all():

    sys.exit(1)

print("\nRestauration globale du mode rapide validée.")
