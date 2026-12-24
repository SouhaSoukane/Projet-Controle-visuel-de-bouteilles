"""Configuration de l'assistant de contrôle qualité."""

import json
import re
import math

from pathlib import Path

# ============================================================
# Répertoires du projet
# ============================================================

PACKAGE_DIR = Path(__file__).resolve().parent

SRC_DIR = PACKAGE_DIR.parent

PROJECT_ROOT = SRC_DIR.parent

CONFIG_DIR = PACKAGE_DIR / "configurations"

RESULTS_DIR = PROJECT_ROOT / "results"

MODELS_DIR = RESULTS_DIR / "models"

DETECTOR_DIR = MODELS_DIR / "final_detector"

LLM_DIR = MODELS_DIR / "llm"

ASSISTANT_DIR = RESULTS_DIR / "assistant"

ASSISTANT_METRICS_DIR = ASSISTANT_DIR / "metrics"

ASSISTANT_FIGURES_DIR = ASSISTANT_DIR / "figures"

REFERENCE_IMAGES_DIR = (
    PROJECT_ROOT / "data" / "bottle" / "train" / "good"
)

# ============================================================
# Rapports et traçabilité
# ============================================================

REPORTS_DIR = ASSISTANT_DIR / "reports"

PROVISIONAL_REPORTS_DIR = REPORTS_DIR / "provisional"

SIMULATION_DIR = REPORTS_DIR / "simulations"

SIMULATION_CONFIRMATIONS_DIR = (
    SIMULATION_DIR / "confirmations"
)

SIMULATION_CORRECTIONS_DIR = (
    SIMULATION_DIR / "corrections"
)

AUDIT_DIR = ASSISTANT_DIR / "audit"

PDF_DIR = REPORTS_DIR / "pdf"

PDF_PROVISIONAL_DIR = PDF_DIR / "provisional"

PDF_SIMULATION_DIR = PDF_DIR / "simulations"

PDF_CORRECTIONS_DIR = (
    PDF_SIMULATION_DIR / "corrections"
)

PDF_VALIDATED_DIR = PDF_DIR / "validated"

PDF_PREVIEW_DIR = PDF_DIR / "previews"

PDF_ASSETS_DIR = PDF_DIR / "assets"

PDF_METRICS_DIR = PDF_DIR / "metrics"

# ============================================================
# Lecture des configurations
# ============================================================

def load_json(path):

    if not path.is_file():

        raise FileNotFoundError(
            f"Fichier absent : {path}"
        )

    with path.open("r", encoding="utf-8") as file:

        return json.load(file)


ASSISTANT_CONFIG = load_json(
    CONFIG_DIR / "assistant_config.json"
)

PATTERN_CONFIG = load_json(
    CONFIG_DIR / "verification_patterns.json"
)

PDF_CONFIG = load_json(
    CONFIG_DIR / "pdf_config.json"
)

# ============================================================
# Paramètres du détecteur
# ============================================================

DETECTION_CONFIG = ASSISTANT_CONFIG["detecteur"]

PREPROCESSING_CONFIG = ASSISTANT_CONFIG["pretraitement"]

assistant_k = int(
    DETECTION_CONFIG["nombre_voisins"]
)

assistant_threshold = float(
    DETECTION_CONFIG["seuil_decision"]
)

DEVICE = DETECTION_CONFIG["device"]

if assistant_k <= 0:

    raise ValueError(
        "Nombre de voisins invalide."
    )

if not math.isfinite(assistant_threshold):

    raise ValueError(
        "Seuil de décision invalide."
    )

# ============================================================
# Paramètres du modèle de langage
# ============================================================

LLM_CONFIG = ASSISTANT_CONFIG["llm"]

FINAL_PROMPT_VERSION = LLM_CONFIG["version_prompt"]

LLM_MODEL_PATH = LLM_DIR / LLM_CONFIG["fichier"]

DEFAULT_MODE = (
    ASSISTANT_CONFIG["application"]["mode_par_defaut"]
)

# ============================================================
# Validation humaine
# ============================================================

ALLOWED_DECISIONS = set(
    ASSISTANT_CONFIG[
        "validation_humaine"
    ]["decisions_autorisees"]
)

HUMAN_VALIDATION_REQUIRED = (
    ASSISTANT_CONFIG[
        "validation_humaine"
    ]["obligatoire"]
)

# ============================================================
# Restauration des expressions métier
# ============================================================

def restore_patterns(name):

    restored = []

    for item in PATTERN_CONFIG[name]:

        if item["type"] == "compiled":

            expression = re.compile(
                item["pattern"],
                item["flags"]
            )

        elif item["type"] == "string":

            expression = item["pattern"]

            re.compile(expression)

        else:

            raise ValueError(
                f"Type d'expression inconnu : {name}"
            )

        restored.append(expression)

    return restored


FORBIDDEN_DEFECT_PATTERNS = restore_patterns(
    "FORBIDDEN_DEFECT_PATTERNS"
)

FORBIDDEN_LOCATION_PATTERNS = restore_patterns(
    "FORBIDDEN_LOCATION_PATTERNS"
)

FORBIDDEN_SEVERITY_PATTERNS = restore_patterns(
    "FORBIDDEN_SEVERITY_PATTERNS"
)

FORBIDDEN_ACTION_PATTERNS = restore_patterns(
    "FORBIDDEN_ACTION_PATTERNS"
)

CERTAINTY_PATTERNS = restore_patterns(
    "CERTAINTY_PATTERNS"
)

NEGATIVE_VALIDATION_PATTERNS = restore_patterns(
    "NEGATIVE_VALIDATION_PATTERNS"
)

PATTERN_GROUPS = {

    "defects": FORBIDDEN_DEFECT_PATTERNS,

    "locations": FORBIDDEN_LOCATION_PATTERNS,

    "severity": FORBIDDEN_SEVERITY_PATTERNS,

    "actions": FORBIDDEN_ACTION_PATTERNS,

    "certainty": CERTAINTY_PATTERNS,

    "validation": NEGATIVE_VALIDATION_PATTERNS
}

NUMBER_OF_PATTERNS = sum(
    len(group)
    for group in PATTERN_GROUPS.values()
)

if NUMBER_OF_PATTERNS != (
    ASSISTANT_CONFIG["verification"]["nombre_expressions"]
):

    raise ValueError(
        "Nombre d'expressions métier incohérent."
    )

# ============================================================
# Paramètres graphiques
# ============================================================

PAGE_WIDTH = float(PDF_CONFIG["page_width"])

PAGE_HEIGHT = float(PDF_CONFIG["page_height"])

A4 = (PAGE_WIDTH, PAGE_HEIGHT)

PDF_MARGIN = float(PDF_CONFIG["margin"])

PDF_CONTENT_WIDTH = float(
    PDF_CONFIG["content_width"]
)


def load_pdf_colors():

    from reportlab.lib.colors import Color

    return {

        name: Color(
            red=values["red"],
            green=values["green"],
            blue=values["blue"],
            alpha=values["alpha"]
        )

        for name, values in PDF_CONFIG["colors"].items()
    }


def register_pdf_fonts():

    import matplotlib

    from reportlab.pdfbase import pdfmetrics

    from reportlab.pdfbase.ttfonts import TTFont

    font_directory = (
        Path(matplotlib.get_data_path())
        / "fonts"
        / "ttf"
    )

    registered_fonts = {}

    for name, filename in PDF_CONFIG["fonts"].items():

        font_path = font_directory / filename

        if not font_path.is_file():

            raise FileNotFoundError(
                f"Police introuvable : {font_path}"
            )

        if name not in pdfmetrics.getRegisteredFontNames():

            pdfmetrics.registerFont(
                TTFont(name, str(font_path))
            )

        registered_fonts[name] = str(font_path)

    return registered_fonts


# ============================================================
# Création des répertoires de sortie
# ============================================================

def initialize_directories():

    directories = [

        ASSISTANT_METRICS_DIR,
        ASSISTANT_FIGURES_DIR,
        PROVISIONAL_REPORTS_DIR,
        SIMULATION_CONFIRMATIONS_DIR,
        SIMULATION_CORRECTIONS_DIR,
        AUDIT_DIR,
        PDF_PROVISIONAL_DIR,
        PDF_SIMULATION_DIR,
        PDF_CORRECTIONS_DIR,
        PDF_VALIDATED_DIR,
        PDF_PREVIEW_DIR,
        PDF_ASSETS_DIR,
        PDF_METRICS_DIR
    ]

    for directory in directories:

        directory.mkdir(
            parents=True,
            exist_ok=True
        )

    return directories


# ============================================================
# Vérification des ressources des modèles
# ============================================================

def check_model_resources():

    resources = {

        "resnet18_weights":
            DETECTOR_DIR / "resnet18_weights.pth",

        "resnet18_extractor":
            DETECTOR_DIR / "resnet18_extractor.pt",

        "knn_detector":
            DETECTOR_DIR / "knn_detector.joblib",

        "reference_features":
            DETECTOR_DIR / "reference_features.npy",

        "reference_paths":
            DETECTOR_DIR / "reference_paths.csv",

        "detector_config":
            DETECTOR_DIR / "detector_config.json",

        "qwen_model":
            LLM_MODEL_PATH
    }

    return {

        name: {

            "path": str(path),

            "available": (
                path.is_file()
                and path.stat().st_size > 0
            )
        }

        for name, path in resources.items()
    }
