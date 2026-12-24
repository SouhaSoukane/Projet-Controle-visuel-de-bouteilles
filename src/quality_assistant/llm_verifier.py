"""Fonctions métier de l'assistant de contrôle qualité."""

import re
import math
import json
import uuid
import unicodedata

import numpy as np

from copy import deepcopy

from datetime import datetime, timezone

from .config import (

    assistant_k,

    assistant_threshold,

    FINAL_PROMPT_VERSION,

    ALLOWED_DECISIONS,

    FORBIDDEN_DEFECT_PATTERNS,

    FORBIDDEN_LOCATION_PATTERNS,

    FORBIDDEN_SEVERITY_PATTERNS,

    FORBIDDEN_ACTION_PATTERNS,

    CERTAINTY_PATTERNS,

    NEGATIVE_VALIDATION_PATTERNS
)

from .quality_rules import apply_quality_rules, generate_fallback_interpretation


def normalize_verifier_text(text):

    if not isinstance(text, str):
        return ""

    text = unicodedata.normalize("NFC", text)
    text = text.lower()
    text = text.replace("’", "'")
    text = text.replace("‘", "'")
    text = text.replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def normalize_quality_text(text):

    text = unicodedata.normalize("NFC", text)

    text = text.lower()

    text = text.replace("’", "'")

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def contains_pattern(text, patterns):

    return any(
        re.search(pattern, text, flags=re.IGNORECASE)
        is not None
        for pattern in patterns
    )


def matches_allowed_pattern(text, patterns):

    return any(
        re.fullmatch(pattern, text) is not None
        for pattern in patterns
    )


def remove_final_punctuation(sentence):

    return re.sub(
        r"[.!?]+$",
        "",
        sentence
    ).strip()


def split_quality_sentences(text):

    sentences = re.split(
        r"(?<=[.!?])\s+",
        text.strip()
    )

    return [
        sentence.strip()
        for sentence in sentences
        if sentence.strip()
    ]


def detect_repetition(sentences):

    normalized_sentences = [
        remove_final_punctuation(sentence)
        for sentence in sentences
    ]

    return (
        len(normalized_sentences)
        != len(set(normalized_sentences))
    )


def verify_score_sentence(sentence, score, threshold):

    sentence = remove_final_punctuation(sentence)

    score_expression = (
        r"le score(?: d'anomalie| obtenu)?"
    )

    threshold_expression = (
        r"(?:au|du) seuil(?: de décision| fixé)?"
    )

    if score < threshold:

        patterns = [

            rf"{score_expression} est inférieur au seuil"
            rf"(?: de décision| fixé)?",

            rf"{score_expression} reste inférieur au seuil"
            rf"(?: de décision| fixé)?",

            rf"{score_expression} (?:est|reste|se situe) "
            rf"en dessous du seuil(?: de décision| fixé)?"
        ]

    elif score > threshold:

        patterns = [

            rf"{score_expression} dépasse le seuil"
            rf"(?: de décision| fixé)?",

            rf"{score_expression} est supérieur au seuil"
            rf"(?: de décision| fixé)?",

            rf"{score_expression} atteint ou dépasse le seuil"
            rf"(?: de décision| fixé)?",

            rf"{score_expression} se situe au-dessus du seuil"
            rf"(?: de décision| fixé)?"
        ]

    else:

        patterns = [

            rf"{score_expression} atteint le seuil"
            rf"(?: de décision| fixé)?",

            rf"{score_expression} est égal au seuil"
            rf"(?: de décision| fixé)?",

            rf"{score_expression} atteint ou dépasse le seuil"
            rf"(?: de décision| fixé)?"
        ]

    return matches_allowed_pattern(
        sentence,
        patterns
    )


def verify_conclusion_sentence(sentence, prediction):

    sentence = remove_final_punctuation(sentence)

    if prediction == 0:

        decision_patterns = [

            r"le système classe la bouteille comme conforme",

            r"la bouteille est considérée comme conforme "
            r"par le système",

            r"la bouteille est classée comme conforme "
            r"par le système(?: automatique)?",

            r"le système considère la bouteille comme conforme"
        ]

        validation_patterns = [

            r" sous réserve d'une validation humaine",

            r", sous réserve de validation par un opérateur",

            r" et nécessite une validation humaine",

            r" et doit être validée par un opérateur",

            r" et recommande une validation humaine",

            r" et requiert une validation humaine"
        ]

        allowed_patterns = [

            decision + validation

            for decision in decision_patterns

            for validation in validation_patterns
        ]

    else:

        anomaly_patterns = [

            r"le système signale une anomalie potentielle",

            r"une anomalie potentielle est signalée",

            r"le système détecte une anomalie potentielle"
        ]

        action_patterns = [

            r" et nécessite une inspection complémentaire "
            r"ainsi qu'une validation humaine",

            r" qui nécessite une inspection complémentaire "
            r"et une validation humaine",

            r" et recommande une inspection complémentaire "
            r"avec validation humaine",

            r" et recommande une inspection complémentaire "
            r"ainsi qu'une validation humaine",

            r" et requiert une inspection complémentaire "
            r"et une validation humaine"
        ]

        allowed_patterns = [

            anomaly + action

            for anomaly in anomaly_patterns

            for action in action_patterns
        ]

    return matches_allowed_pattern(
        sentence,
        allowed_patterns
    )


def verify_llm_interpretation_v2(
    report_data,
    generation
):

    # Vérification numérique du rapport

    verified_report = apply_quality_rules(
        deepcopy(report_data)
    )

    results = verified_report["resultats"]

    prediction = int(results["prediction"])

    score = float(results["score_anomalie"])

    threshold = float(results["seuil_decision"])

    # Récupération du texte

    original_text = generation.get(
        "texte_genere",
        ""
    )

    text = normalize_verifier_text(
        original_text
    )

    sentences = split_quality_sentences(text)

    # Récupération du texte déterministe

    fallback_text = generate_fallback_interpretation(
        verified_report
    )

    normalized_fallback = normalize_verifier_text(
        fallback_text
    )

    exact_fallback = (
        text == normalized_fallback
    )

    # Vérification des deux phrases

    valid_score_sentence = False

    valid_conclusion_sentence = False

    if len(sentences) == 2:

        valid_score_sentence = verify_score_sentence(
            sentences[0],
            score,
            threshold
        )

        valid_conclusion_sentence = (
            verify_conclusion_sentence(
                sentences[1],
                prediction
            )
        )

    # Les textes déterministes d'origine restent autorisés

    if exact_fallback:

        valid_score_sentence = True

        valid_conclusion_sentence = True

    # Vérification de la validation humaine

    positive_validation = contains_pattern(

        text,

        [
            r"\bvalidation humaine\b",
            r"\bvalidation par un opérateur\b",
            r"\bvalidée par un opérateur\b",
            r"\bcontrôle humain\b"
        ]
    )

    negative_validation = contains_pattern(
        text,
        NEGATIVE_VALIDATION_PATTERNS
    )

    # Vérification de l'inspection complémentaire

    inspection_required = (

        prediction == 0

        or "inspection complémentaire" in text
    )

    # Construction des contrôles

    controls = {

        "Texte_non_vide":
            bool(text),

        "Generation_complete":
            generation.get("fin_generation") == "stop",

        "Nombre_phrases":
            len(sentences) == 2,

        "Ponctuation_complete":
            text.endswith("."),

        "Absence_chiffres":
            re.search(r"\d", text) is None,

        "Absence_defaut_invente":
            not contains_pattern(
                text,
                FORBIDDEN_DEFECT_PATTERNS
            ),

        "Absence_localisation_inventee":
            not contains_pattern(
                text,
                FORBIDDEN_LOCATION_PATTERNS
            ),

        "Absence_gravite_inventee":
            not contains_pattern(
                text,
                FORBIDDEN_SEVERITY_PATTERNS
            ),

        "Actions_autorisees":
            not contains_pattern(
                text,
                FORBIDDEN_ACTION_PATTERNS
            ),

        "Absence_certitude_injustifiee":
            not contains_pattern(
                text,
                CERTAINTY_PATTERNS
            ),

        "Relation_score_seuil":
            valid_score_sentence,

        "Conclusion_compatible":
            valid_conclusion_sentence,

        "Inspection_si_necessaire":
            inspection_required,

        "Validation_humaine":
            positive_validation,

        "Absence_negation_validation":
            not negative_validation,

        "Absence_repetition_exacte":
            not detect_repetition(sentences)
    }

    # Conversion en booléens Python

    controls = {

        key: bool(value)

        for key, value in controls.items()
    }

    accepted = all(
        controls.values()
    )

    failed_controls = [

        name

        for name, status in controls.items()

        if not status
    ]

    # Sélection du texte final

    if accepted:

        final_text = original_text.strip()

        origin = "Qwen2.5"

    else:

        final_text = fallback_text

        origin = "Moteur déterministe"

    return {

        "version_verificateur": "2.0",

        "texte_original": original_text,

        "texte_final": final_text,

        "texte_llm_accepte": accepted,

        "mecanisme_secours_utilise": not accepted,

        "nombre_controles": len(controls),

        "controles_reussis": sum(controls.values()),

        "controles_echoues": failed_controls,

        "details_controles": controls,

        "origine_texte_final": origin,

        "validation_humaine": "En attente"
    }
