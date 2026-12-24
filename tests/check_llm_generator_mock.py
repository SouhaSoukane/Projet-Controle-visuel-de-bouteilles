import sys
import json

from pathlib import Path
from unittest.mock import patch
from copy import deepcopy

project_root = Path(sys.argv[1])

sys.path.insert(
    0,
    str(project_root / "src")
)

from quality_assistant import llm_generator

from quality_assistant import llm_runtime

from quality_assistant.config import (
    PROVISIONAL_REPORTS_DIR,
    ASSISTANT_METRICS_DIR
)

reference_files = {

    "Conforme":
        "QC-9BAEAA3423F343BF83E0456DF900975B_20261223_102131_842937.json",

    "Défectueux":
        "QC-9B700778BD8545AF90DD55D9A83A969B_20261223_102131_875357.json"
}

checks = {}


def check(name, condition):

    checks[name] = bool(condition)

    status = (
        "Réussi" if condition else "Échoué"
    )

    print(f"{name:<60} {status}")


print("=" * 75)
print("TEST DU GÉNÉRATEUR AVEC RÉPONSES SIMULÉES")
print("=" * 75)

check(
    "Modèle initialement non chargé",
    not llm_runtime.is_llm_loaded()
)

base_sections = [

    "identification",
    "produit",
    "systeme_detection",
    "resultats",
    "justifications",
    "limites",
    "validation_humaine"
]

for category, filename in reference_files.items():

    with (
        PROVISIONAL_REPORTS_DIR / filename
    ).open(
        "r",
        encoding="utf-8"
    ) as file:

        archive = json.load(file)

    report = {

        key: deepcopy(archive[key])

        for key in base_sections
    }

    original_report = deepcopy(report)

    generation = archive["generation_llm"]

    print("\n" + "=" * 75)

    print("PRODUIT", category.upper())

    print("=" * 75)

    # ========================================================
    # Vérification du prompt
    # ========================================================

    messages = llm_generator.build_quality_prompt_v3(
        report
    )

    roles = [
        message["role"]
        for message in messages
    ]

    expected_roles = [
        "system",
        "user",
        "assistant",
        "user",
        "assistant",
        "user"
    ]

    user_message = messages[-1]["content"]

    expected_rules = archive["moteur_regles"]

    check(
        f"{category} - Nombre de messages",
        len(messages) == 6
    )

    check(
        f"{category} - Ordre des rôles",
        roles == expected_roles
    )

    check(
        f"{category} - Deux exemples",
        roles.count("assistant") == 2
    )

    check(
        f"{category} - Décision automatique",
        report["resultats"]["decision_automatique"]
        in user_message
    )

    check(
        f"{category} - Interprétation attendue",
        expected_rules["interpretation"]
        in user_message
    )

    check(
        f"{category} - Action recommandée",
        expected_rules["action_recommandee"]
        in user_message
    )

    check(
        f"{category} - Validation humaine",
        "validation humaine obligatoire"
        in user_message.lower()
    )

    check(
        f"{category} - Nom de fichier absent",
        report["produit"]["image"]
        not in user_message
    )

    check(
        f"{category} - Aucun défaut réel transmis",
        all(
            word not in user_message.lower()
            for word in [
                "contamination",
                "broken_small",
                "broken_large"
            ]
        )
    )

    # ========================================================
    # Simulation d'une réponse llama.cpp
    # ========================================================

    simulated_response = {

        "choices": [

            {
                "message": {

                    "role": "assistant",

                    "content":
                        generation["texte_original"]
                },

                "finish_reason":
                    generation["fin_generation"]
            }
        ],

        "usage": {

            "prompt_tokens":
                generation["tokens_entree"],

            "completion_tokens":
                generation["tokens_generes"],

            "total_tokens": (
                generation["tokens_entree"]
                + generation["tokens_generes"]
            )
        }
    }

    with patch.object(

        llm_generator,

        "get_llm",

        return_value=None

    ) as mocked_loading:

        with patch.object(

            llm_generator.llm,

            "create_chat_completion",

            return_value=simulated_response

        ) as mocked_generation:

            obtained = (
                llm_generator.generate_interpretation(
                    report
                )
            )

            parameters = (
                mocked_generation.call_args.kwargs
            )

            check(
                f"{category} - Un appel de préparation",
                mocked_loading.call_count == 1
            )

            check(
                f"{category} - Un appel de génération",
                mocked_generation.call_count == 1
            )

            check(
                f"{category} - Prompt transmis intact",
                parameters["messages"] == messages
            )

            check(
                f"{category} - Maximum 80 tokens",
                parameters["max_tokens"] == 80
            )

            check(
                f"{category} - Température",
                parameters["temperature"] == 0.0
            )

            check(
                f"{category} - Seed",
                parameters["seed"] == 42
            )

            check(
                f"{category} - Repeat penalty",
                parameters["repeat_penalty"] == 1.1
            )

    # ========================================================
    # Vérification de la réponse récupérée
    # ========================================================

    check(
        f"{category} - Texte récupéré",
        obtained["texte_genere"]
        == generation["texte_original"]
    )

    check(
        f"{category} - Tokens d'entrée",
        obtained["tokens_entree"]
        == generation["tokens_entree"]
    )

    check(
        f"{category} - Tokens générés",
        obtained["tokens_generes"]
        == generation["tokens_generes"]
    )

    check(
        f"{category} - Fin de génération",
        obtained["fin_generation"]
        == generation["fin_generation"]
    )

    check(
        f"{category} - Prompt V3",
        obtained["version_prompt"] == "V3"
    )

    check(
        f"{category} - Modèle attendu",
        obtained["modele"]
        == generation["modele"]
    )

    check(
        f"{category} - Données originales préservées",
        report == original_report
    )

    check(
        f"{category} - Vérification en attente",
        obtained["statut_verification"]
        == "En attente"
    )

# ============================================================
# Vérification de l'absence de chargement réel
# ============================================================

check(
    "Modèle toujours non chargé",
    not llm_runtime.is_llm_loaded()
)

check(
    "Bibliothèque llama_cpp non importée",
    "llama_cpp" not in sys.modules
)

# ============================================================
# Bilan
# ============================================================

total = len(checks)

success = sum(checks.values())

print("\n" + "=" * 75)
print("BILAN DU TEST DU GÉNÉRATEUR")
print("=" * 75)

print("\nNombre de contrôles :", total)

print("Contrôles réussis :", success)

print("Contrôles échoués :", total - success)

print(
    f"Taux de réussite : "
    f"{100 * success / total:.2f} %"
)

print("Réponses simulées : 2")

print("Inférences réelles : 0")

print("Chargement réel de Qwen : Non")

with (
    ASSISTANT_METRICS_DIR
    / "llm_generator_mock_tests.json"
).open(
    "w",
    encoding="utf-8"
) as file:

    json.dump(

        {
            "type_test": "simulation",
            "inferences_reelles": 0,
            "contrôles": checks,
            "nombre_controles": total,
            "controles_reussis": success
        },

        file,

        indent=4,

        ensure_ascii=False
    )

if success != total:

    print("\n=== Contrôles échoués ===\n")

    for name, status in checks.items():

        if not status:
            print("-", name)

    sys.exit(1)

print("\nTest du générateur terminé avec succès.")
