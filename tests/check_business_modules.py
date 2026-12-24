

import sys
import inspect
import json

from pathlib import Path

project_root = Path(sys.argv[1])

sys.path.insert(
    0,
    str(project_root / "src")
)

from quality_assistant import config
from quality_assistant import quality_rules
from quality_assistant import llm_verifier

checks = {}


def check(name, condition):

    checks[name] = bool(condition)

    status = (
        "Réussi" if condition else "Échoué"
    )

    print(f"{name:<55} {status}")


print("=" * 75)
print("TEST INDÉPENDANT DES MODULES MÉTIER")
print("=" * 75)

# ============================================================
# Moteur de règles
# ============================================================

print("\n=== Moteur de règles ===\n")

rule_functions = [

    "apply_quality_rules",

    "generate_fallback_interpretation"
]

for name in rule_functions:

    check(
        name,
        callable(
            getattr(
                quality_rules,
                name,
                None
            )
        )
    )

# ============================================================
# Vérificateur linguistique
# ============================================================

print("\n=== Vérificateur linguistique ===\n")

verification_functions = [

    "normalize_verifier_text",

    "normalize_quality_text",

    "contains_pattern",

    "matches_allowed_pattern",

    "remove_final_punctuation",

    "split_quality_sentences",

    "detect_repetition",

    "verify_score_sentence",

    "verify_conclusion_sentence",

    "verify_llm_interpretation_v2"
]

for name in verification_functions:

    check(
        name,
        callable(
            getattr(
                llm_verifier,
                name,
                None
            )
        )
    )

# ============================================================
# Configuration restaurée
# ============================================================

print("\n=== Configuration restaurée ===\n")

check(
    "Nombre de voisins",
    quality_rules.assistant_k == 5
)

check(
    "Seuil de décision",
    abs(
        quality_rules.assistant_threshold
        - 5.1258111000061035
    ) <= 1e-6
)

check(
    "70 expressions métier",
    config.NUMBER_OF_PATTERNS == 70
)

check(
    "Validation humaine obligatoire",
    config.HUMAN_VALIDATION_REQUIRED
)

# ============================================================
# Test des fonctions élémentaires
# ============================================================

print("\n=== Traitement linguistique ===\n")

sample_text = (
    "Le score est inférieur au seuil. "
    "Une validation humaine est nécessaire."
)

normalized_text = (
    llm_verifier.normalize_verifier_text(
        sample_text
    )
)

check(
    "Normalisation fonctionnelle",
    isinstance(normalized_text, str)
    and len(normalized_text) > 0
)

sentences = (
    llm_verifier.split_quality_sentences(
        sample_text
    )
)

check(
    "Séparation de deux phrases",
    len(sentences) == 2
)

check(
    "Suppression de la ponctuation finale",
    llm_verifier.remove_final_punctuation(
        "Conforme."
    ) == "Conforme"
)

check(
    "Absence de chargement de Qwen",
    "llama_cpp" not in sys.modules
)

print("\nTexte normalisé :")
print(normalized_text)

# ============================================================
# Bilan
# ============================================================

total = len(checks)

success = sum(checks.values())

failed = total - success

print("\n" + "=" * 75)
print("BILAN")
print("=" * 75)

print("\nNombre de contrôles :", total)
print("Contrôles réussis :", success)
print("Contrôles échoués :", failed)

print(
    f"Taux de réussite : "
    f"{100 * success / total:.2f} %"
)

metrics_dir = (
    project_root
    / "results"
    / "assistant"
    / "metrics"
)

metrics_dir.mkdir(
    parents=True,
    exist_ok=True
)

with (
    metrics_dir /
    "business_modules_import_test.json"
).open(
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        checks,
        file,
        indent=4,
        ensure_ascii=False
    )

if failed:

    print("\nContrôles échoués :")

    for name, value in checks.items():

        if not value:

            print("-", name)

    sys.exit(1)

print("\nImportation indépendante réussie.")
