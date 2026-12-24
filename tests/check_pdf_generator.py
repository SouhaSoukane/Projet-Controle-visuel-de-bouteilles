import sys
import json
import pandas as pd
import pymupdf

from pathlib import Path
from copy import deepcopy
from unittest.mock import patch

root = Path(sys.argv[1])

sys.path.insert(0, str(root / "src"))

from quality_assistant import pdf_generator
from quality_assistant import report_builder
from quality_assistant import llm_generator

from quality_assistant.config import (
    PROVISIONAL_REPORTS_DIR,
    ASSISTANT_METRICS_DIR,
    PDF_DIR
)

test_dir = PDF_DIR / "integration_tests"

test_dir.mkdir(parents=True, exist_ok=True)

cases = {

    "Conforme": {

        "report":
        "QC-9BAEAA3423F343BF83E0456DF900975B_20261223_102131_842937.json",

        "image":
        root / "data/bottle/train/good/067.png"
    },

    "Défectueux": {

        "report":
        "QC-9B700778BD8545AF90DD55D9A83A969B_20261223_102131_875357.json",

        "image":
        root / "data/bottle/test/contamination/015.png"
    }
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

for category, case in cases.items():

    archive = json.loads(

        (PROVISIONAL_REPORTS_DIR / case["report"])
        .read_text(encoding="utf-8")
    )

    data = {

        key: deepcopy(archive[key])

        for key in sections
    }

    generation = deepcopy(
        archive["generation_llm"]
    )

    generation["texte_genere"] = (
        generation["texte_original"]
    )

    for mode in ["rapide", "generatif"]:

        print("\n" + "=" * 65)
        print(category, "-", mode)
        print("=" * 65)

        with patch.object(

            llm_generator,

            "generate_interpretation",

            return_value=deepcopy(generation)

        ):

            report = report_builder.build_assistant_report(
                deepcopy(data),
                mode=mode
            )

        destination = test_dir / mode

        destination.mkdir(
            parents=True,
            exist_ok=True
        )

        with patch.object(

            pdf_generator,

            "PDF_PROVISIONAL_DIR",

            destination

        ):

            result = (
                pdf_generator.generate_complete_quality_pdf(
                    report,
                    case["image"]
                )
            )

        pdf_path = Path(result["Chemin"])

        with pymupdf.open(pdf_path) as document:

            text = "\n".join(
                page.get_text()
                for page in document
            )

            pages = len(document)

            images = sum(
                len(page.get_images())
                for page in document
            )

        if mode == "rapide":

            mode_valid = (

                "Rapide" in text

                and "Non sollicité" in text

                and "Non applicable" in text

                and "Qwen2.5" not in text
            )

        else:

            mode_valid = (

                "Qwen2.5" in text

                and "Few-shot" in text
            )

        checks = {

            "Fichier_existant":
                pdf_path.is_file(),

            "Taille_valide":
                pdf_path.stat().st_size > 0,

            "Deux_pages":
                pages == 2,

            "Six_images":
                images == 6,

            "Identifiant":
                report["identification"]["rapport_id"]
                in text,

            "Image":
                report["produit"]["image"]
                in text,

            "Decision":
                report["resultats"]["decision_automatique"]
                in text,

            "Score":
                f"{report['resultats']['score_anomalie']:.6f}"
                in text,

            "Seuil":
                f"{report['resultats']['seuil_decision']:.6f}"
                in text,

            "Mode_correct":
                mode_valid,

            "Origine_texte":
                report["interpretation_finale"]["origine"]
                in text,

            "Structure":
                result["Verification_structure"]
        }

        records.append({

            "Produit": category,

            "Mode": mode,

            "Pages": pages,

            "Images": images,

            "Taille_Kio": result["Taille_Kio"],

            "Temps_s": result["Temps_generation_s"],

            "Controles": len(checks),

            "Reussis": sum(checks.values()),

            "Valide": all(checks.values()),

            "Chemin": str(pdf_path)
        })

        print("\nPages :", pages)
        print("Images :", images)

        print(
            "Contrôles réussis :",
            sum(checks.values()),
            "/",
            len(checks)
        )

        print(
            f"Temps : {result['Temps_generation_s']:.3f} s"
        )

        for name, value in checks.items():

            if not value:
                print("Contrôle échoué :", name)

df = pd.DataFrame(records)

df.to_csv(

    ASSISTANT_METRICS_DIR /
    "pdf_module_integration_tests.csv",

    index=False
)

print("\n" + "=" * 70)
print("BILAN DES EXPORTATIONS PDF")
print("=" * 70)

print("\nDocuments générés :", len(df))

print("Documents valides :", df["Valide"].sum())

print("Pages :", df["Pages"].sum())

print("Images intégrées :", df["Images"].sum())

print("Contrôles :", df["Controles"].sum())

print("Contrôles réussis :", df["Reussis"].sum())

print(
    f"Taux de réussite : "
    f"{100 * df['Reussis'].sum() / df['Controles'].sum():.2f} %"
)

print(
    f"Temps total : {df['Temps_s'].sum():.3f} s"
)

print("Inférences Qwen : 0")

print("\nRépertoire :", test_dir)

if not df["Valide"].all():

    sys.exit(1)
