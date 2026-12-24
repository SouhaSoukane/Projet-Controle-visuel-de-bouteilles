"""Construction des rapports de contrôle qualité."""

import json
import time
import uuid

from pathlib import Path
from copy import deepcopy
from datetime import datetime, timezone

from .config import (

    FINAL_PROMPT_VERSION,

    DEFAULT_MODE,

    PROVISIONAL_REPORTS_DIR
)

from .quality_rules import (

    apply_quality_rules,

    generate_fallback_interpretation
)

from .llm_verifier import (

    verify_llm_interpretation_v2
)


def build_provisional_report(
    report_data,
    generation
):

    # Vérification des résultats numériques

    report = apply_quality_rules(
        deepcopy(report_data)
    )

    # Vérification du texte généré

    verification = verify_llm_interpretation_v2(
        report,
        deepcopy(generation)
    )

    # Informations sur la génération

    report["generation_llm"] = {

        "modele": generation["modele"],

        "quantification": generation["quantification"],

        "device": generation["device"],

        "version_prompt": generation.get(
            "version_prompt",
            FINAL_PROMPT_VERSION
        ),

        "strategie": generation.get(
            "strategie",
            "Few-shot prompting"
        ),

        "texte_original": generation["texte_genere"],

        "tokens_entree": int(
            generation["tokens_entree"]
        ),

        "tokens_generes": int(
            generation["tokens_generes"]
        ),

        "temps_generation_s": float(
            generation["temps_generation_s"]
        ),

        "fin_generation": generation["fin_generation"],

        "ram_processus_gio": float(
            generation["ram_processus_gio"]
        )
    }

    # Résultats du vérificateur

    report["verification_llm"] = {

        "version": verification["version_verificateur"],

        "nombre_controles":
            verification["nombre_controles"],

        "controles_reussis":
            verification["controles_reussis"],

        "controles_echoues":
            verification["controles_echoues"],

        "details_controles":
            verification["details_controles"],

        "texte_accepte":
            verification["texte_llm_accepte"],

        "mecanisme_secours_utilise":
            verification["mecanisme_secours_utilise"]
    }

    # Interprétation retenue

    report["interpretation_finale"] = {

        "texte": verification["texte_final"],

        "origine": verification["origine_texte_final"],

        "action_recommandee":
            report["moteur_regles"]["action_recommandee"],

        "recommandations":
            report["moteur_regles"]["recommandations"]
    }

    # Prévention de l'écrasement d'une validation existante

    if report["validation_humaine"]["statut"] != "En attente":

        raise ValueError(
            "Le rapport possède déjà une validation humaine."
        )

    # Informations de traçabilité

    report["tracabilite"] = {

        "statut_rapport": "Provisoire",

        "version_rapport": 1,

        "date_creation_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "validation_obligatoire": True,

        "decision_modifiee": None,

        "historique": []
    }

    return report


# ============================================================
# Construction du rapport en mode rapide
# ============================================================

def build_fast_report(report_data):

    report = apply_quality_rules(
        deepcopy(report_data)
    )

    validation = report["validation_humaine"]

    if validation["statut"] != "En attente":

        raise ValueError(
            "Ce rapport possède déjà une validation."
        )

    if validation["decision_finale"] is not None:

        raise ValueError(
            "Une décision finale est déjà enregistrée."
        )

    rules = report["moteur_regles"]

    interpretation = generate_fallback_interpretation(
        report
    )

    # Aucune génération linguistique

    report["generation_llm"] = {

        "utilise": False,

        "modele": None,

        "quantification": None,

        "device": None,

        "version_prompt": None,

        "strategie": None,

        "texte_original": None,

        "tokens_entree": 0,

        "tokens_generes": 0,

        "temps_generation_s": 0.0,

        "fin_generation": None,

        "ram_processus_gio": None
    }

    # Aucun contrôle linguistique du LLM

    report["verification_llm"] = {

        "effectuee": False,

        "version": None,

        "nombre_controles": 0,

        "controles_reussis": 0,

        "controles_echoues": [],

        "details_controles": {},

        "texte_accepte": None,

        "mecanisme_secours_utilise": False
    }

    # Interprétation déterministe directe

    report["interpretation_finale"] = {

        "texte": interpretation,

        "origine": "Moteur déterministe",

        "action_recommandee":
            rules["action_recommandee"],

        "recommandations":
            deepcopy(rules["recommandations"])
    }

    # Traçabilité

    report["tracabilite"] = {

        "statut_rapport": "Provisoire",

        "version_rapport": 1,

        "date_creation_utc":
            datetime.now(timezone.utc).isoformat(),

        "validation_obligatoire": True,

        "decision_modifiee": None,

        "historique": [],

        "mode_fonctionnement": "rapide"
    }

    return report


# ============================================================
# Construction du rapport en mode génératif
# ============================================================

def build_generative_report(report_data):

    # Import différé du générateur

    from .llm_generator import generate_interpretation

    generation = generate_interpretation(
        deepcopy(report_data)
    )

    report = build_provisional_report(

        deepcopy(report_data),

        generation
    )

    report["generation_llm"]["utilise"] = True

    report["verification_llm"]["effectuee"] = True

    report["tracabilite"][
        "mode_fonctionnement"
    ] = "generatif"

    # Mesures complémentaires du LLM

    for key in [

        "modele_deja_charge",

        "temps_preparation_modele_s",

        "temps_total_llm_s"
    ]:

        if key in generation:

            report["generation_llm"][key] = (
                generation[key]
            )

    return report


# ============================================================
# Interface commune de construction
# ============================================================

def build_assistant_report(
    report_data,
    mode=DEFAULT_MODE
):

    if mode not in ("rapide", "generatif"):

        raise ValueError(
            "Mode autorisé : rapide ou generatif."
        )

    if not isinstance(report_data, dict):

        raise TypeError(
            "Le rapport doit être un dictionnaire."
        )

    if "tracabilite" in report_data:

        raise ValueError(
            "Un rapport déjà construit doit être conservé."
        )

    validation = report_data.get(
        "validation_humaine"
    )

    if not isinstance(validation, dict):

        raise ValueError(
            "Informations de validation absentes."
        )

    if (
        validation.get("statut") != "En attente"

        or validation.get("decision_finale") is not None

        or validation.get("date_validation") is not None
    ):

        raise ValueError(
            "Le rapport possède déjà une validation."
        )

    start = time.perf_counter()

    if mode == "rapide":

        report = build_fast_report(
            report_data
        )

    else:

        report = build_generative_report(
            report_data
        )

    duration = time.perf_counter() - start

    report["performances"] = {

        "temps_detection_s": float(
            report["resultats"]["temps_analyse_s"]
        ),

        "temps_generation_llm_s": float(
            report["generation_llm"]["temps_generation_s"]
        ),

        "temps_construction_rapport_s": duration
    }

    return report


# ============================================================
# Chaîne complète depuis une image
# ============================================================

def analyze_and_build_report(
    image_input,
    mode=DEFAULT_MODE
):

    if mode not in ("rapide", "generatif"):

        raise ValueError(
            "Mode de fonctionnement incorrect."
        )

    start = time.perf_counter()

    from .detector import create_detection_report

    report_data = create_detection_report(
        image_input
    )

    report = build_assistant_report(

        report_data,

        mode=mode
    )

    report["performances"][
        "temps_total_avant_export_s"
    ] = time.perf_counter() - start

    return report


# ============================================================
# Sauvegarde JSON du rapport provisoire
# ============================================================

def save_assistant_report(report):

    if report["tracabilite"]["statut_rapport"] != "Provisoire":

        raise ValueError(
            "Seuls les rapports provisoires sont acceptés."
        )

    if report["validation_humaine"]["statut"] != "En attente":

        raise ValueError(
            "Le rapport a déjà été traité."
        )

    report_id = report["identification"]["rapport_id"]

    if (
        not isinstance(report_id, str)
        or not report_id.startswith("QC-")
        or len(report_id) != 35
        or any(
            char not in "0123456789ABCDEF"
            for char in report_id[3:]
        )
    ):

        raise ValueError(
            "Identifiant du rapport invalide."
        )

    mode = report["tracabilite"]["mode_fonctionnement"]

    if mode not in ("rapide", "generatif"):

        raise ValueError(
            "Mode de fonctionnement incorrect."
        )

    PROVISIONAL_REPORTS_DIR.mkdir(

        parents=True,

        exist_ok=True
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    filename = (
        f"{report_id}_{mode}_{timestamp}.json"
    )

    output_path = (
        PROVISIONAL_REPORTS_DIR / filename
    )

    content = json.dumps(

        report,

        ensure_ascii=False,

        indent=4,

        allow_nan=False
    )

    # Création exclusive pour éviter les écrasements

    with output_path.open(
        "x",
        encoding="utf-8"
    ) as file:

        file.write(content)

    restored_report = json.loads(

        output_path.read_text(
            encoding="utf-8"
        )
    )

    if restored_report != report:

        raise RuntimeError(
            "Le rapport restauré est différent."
        )

    return output_path
