
import sys
import math

from pathlib import Path

project_root = Path(sys.argv[1])

sys.path.insert(
    0,
    str(project_root / "src")
)

from quality_assistant import config

from reportlab.lib.units import mm

print("=" * 70)
print("TEST INDÉPENDANT DU MODULE CONFIG")
print("=" * 70)

checks = {}


def check(name, condition):

    checks[name] = bool(condition)

    status = "Réussi" if condition else "Échoué"

    print(f"{name:<52} {status}")


print("\n=== Configuration générale ===\n")

check(
    "Répertoire du projet",
    config.PROJECT_ROOT == project_root.resolve()
)

check(
    "Nombre de voisins",
    config.assistant_k == 5
)

check(
    "Seuil du détecteur",
    math.isclose(
        config.assistant_threshold,
        5.1258111000061035,
        rel_tol=0,
        abs_tol=1e-6
    )
)

check(
    "Exécution sur CPU",
    config.DEVICE == "cpu"
)

check(
    "Prompt V3",
    config.FINAL_PROMPT_VERSION == "V3"
)

check(
    "Mode rapide par défaut",
    config.DEFAULT_MODE == "rapide"
)

check(
    "Validation humaine obligatoire",
    config.HUMAN_VALIDATION_REQUIRED is True
)

check(
    "Décisions autorisées",
    config.ALLOWED_DECISIONS == {
        "Conforme",
        "Défectueux"
    }
)

# ============================================================
# Vérification des contraintes métier
# ============================================================

print("\n=== Contraintes métier ===\n")

expected_patterns = {

    "defects": 14,
    "locations": 12,
    "severity": 8,
    "actions": 12,
    "certainty": 14,
    "validation": 10
}

for category, expected in expected_patterns.items():

    check(
        f"Expressions {category}",
        len(
            config.PATTERN_GROUPS[category]
        ) == expected
    )

check(
    "Nombre total d'expressions",
    config.NUMBER_OF_PATTERNS == 70
)

# ============================================================
# Vérification graphique
# ============================================================

print("\n=== Configuration graphique ===\n")

pdf_colors = config.load_pdf_colors()

registered_fonts = config.register_pdf_fonts()

check(
    "Nombre de couleurs",
    len(pdf_colors) == 14
)

check(
    "Nombre de polices",
    len(registered_fonts) == 3
)

check(
    "Largeur A4",
    math.isclose(
        config.PAGE_WIDTH / mm,
        210,
        abs_tol=0.01
    )
)

check(
    "Hauteur A4",
    math.isclose(
        config.PAGE_HEIGHT / mm,
        297,
        abs_tol=0.01
    )
)

check(
    "Marges du rapport",
    math.isclose(
        config.PDF_MARGIN / mm,
        18,
        abs_tol=0.01
    )
)

check(
    "Largeur utile",
    math.isclose(
        config.PDF_CONTENT_WIDTH / mm,
        174,
        abs_tol=0.01
    )
)

# ============================================================
# Vérification des ressources
# ============================================================

print("\n=== Ressources des modèles ===\n")

resources = config.check_model_resources()

for name, resource in resources.items():

    check(
        name,
        resource["available"]
    )

check(
    "Répertoire des images de référence",
    config.REFERENCE_IMAGES_DIR.is_dir()
)

# ============================================================
# Répertoires de sortie
# ============================================================

print("\n=== Répertoires de sortie ===\n")

directories = config.initialize_directories()

check(
    "Création des répertoires",
    all(
        directory.is_dir()
        for directory in directories
    )
)

check(
    "Qwen non chargé automatiquement",
    "llama_cpp" not in sys.modules
)

# ============================================================
# Bilan
# ============================================================

total = len(checks)

success = sum(checks.values())

failed = total - success

print("\n" + "=" * 70)
print("BILAN DU TEST INDÉPENDANT")
print("=" * 70)

print("\nNombre de contrôles :", total)
print("Contrôles réussis :", success)
print("Contrôles échoués :", failed)

print(
    f"Taux de réussite : "
    f"{100 * success / total:.2f} %"
)

print(
    "Expressions restaurées :",
    config.NUMBER_OF_PATTERNS
)

print(
    "Répertoires de sortie :",
    len(directories)
)

if failed:

    print("\nContrôles à corriger :")

    for name, result in checks.items():

        if not result:

            print("-", name)

    sys.exit(1)

print("\nModule de configuration opérationnel.")
