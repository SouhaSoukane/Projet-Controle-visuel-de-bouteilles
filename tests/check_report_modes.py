import sys
import json
import tempfile
import pandas as pd

from pathlib import Path
from copy import deepcopy
from unittest.mock import patch

root = Path(sys.argv[1])

sys.path.insert(0, str(root / "src"))

from quality_assistant import report_builder
from quality_assistant import llm_generator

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

sections = [
    "identification",
    "produit",
    "systeme_detection",
    "resultats",
    "justifications",
    "limites",
    "validation_humaine"
]

records = []

for category, filename in files.items():

    archive = json.loads(
        (PROVISIONAL_REPORTS_DIR / filename)
        .read_text(encoding="utf-8")
    )

    data = {
        key: deepcopy(archive[key])
        for key in sections
    }

    original = deepcopy(data)

    generation = deepcopy(
        archive["generation_llm"]
    )

    generation["texte_genere"] = (
        generation["texte_original"]
    )

    for mode in ["rapide", "generatif"]:

        with patch.object(
            llm_generator,
            "generate_interpretation",
            return_value=deepcopy(generation)
        ) as mock_generation:

            report = report_builder.build_assistant_report(
                data,
                mode=mode
            )

            expected_calls = int(mode == "generatif")

            checks = {

                "Mode":
                    report["tracabilite"]["mode_fonctionnement"]
                    == mode,

                "Appel générateur":
                    mock_generation.call_count == expected_calls,

                "Résultats conservés":
                    report["resultats"] == original["resultats"],

                "Références conservées":
                    report["justifications"]
                    == original["justifications"],

                "Identifiant conservé":
                    report["identification"]
                    == original["identification"],

                "Texte final identique":
                    report["interpretation_finale"]["texte"]
                    == archive["interpretation_finale"]["texte"],

                "Utilisation LLM":
                    report["generation_llm"]["utilise"]
                    == (mode == "generatif"),

                "Vérification linguistique":
                    report["verification_llm"]["effectuee"]
                    == (mode == "generatif"),

                "Mécanisme de secours":
                    report["verification_llm"][
                        "mecanisme_secours_utilise"
                    ] == (mode == "generatif"),

                "Validation en attente":
                    report["validation_humaine"]["statut"]
                    == "En attente",

                "Rapport provisoire":
                    report["tracabilite"]["statut_rapport"]
                    == "Provisoire",

                "Original préservé":
                    data == original
            }

            # Sauvegarde dans un répertoire temporaire

            with tempfile.TemporaryDirectory() as temp_dir:

                with patch.object(
                    report_builder,
                    "PROVISIONAL_REPORTS_DIR",
                    Path(temp_dir)
                ):

                    path = report_builder.save_assistant_report(
                        report
                    )

                    restored = json.loads(
                        path.read_text(encoding="utf-8")
                    )

                    checks["Fichier créé"] = path.is_file()

                    checks["JSON identique"] = (
                        restored == report
                    )

                    checks["Fichier non vide"] = (
                        path.stat().st_size > 0
                    )

            for name, value in checks.items():

                records.append({
                    "Produit": category,
                    "Mode": mode,
                    "Controle": name,
                    "Reussi": bool(value)
                })

df = pd.DataFrame(records)

summary = df.groupby(
    ["Produit", "Mode"]
)["Reussi"].agg(
    ["count", "sum", "mean"]
)

summary["mean"] *= 100

print("\n=== Résultats par mode ===\n")

print(summary.to_string())

print("\n=== Bilan ===\n")

print("Contrôles :", len(df))
print("Réussis :", df["Reussi"].sum())
print("Échoués :", (~df["Reussi"]).sum())
print(f"Taux de réussite : {df['Reussi'].mean()*100:.2f} %")

print("Inférences réelles : 0")

df.to_csv(
    ASSISTANT_METRICS_DIR /
    "report_modes_functional_tests.csv",
    index=False
)

if not df["Reussi"].all():

    print(df[~df["Reussi"]].to_string(index=False))

    sys.exit(1)

print("\nValidation des deux modes terminée.")
