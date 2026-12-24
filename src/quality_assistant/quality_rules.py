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


def apply_quality_rules(report_data):

    """
    Vérifie les résultats du détecteur et construit
    les recommandations déterministes.
    """

    # Copie pour préserver le rapport initial
    enriched_report = deepcopy(report_data)

    results = enriched_report["resultats"]
    justifications = enriched_report["justifications"]

    score = float(results["score_anomalie"])
    threshold = float(results["seuil_decision"])
    gap = float(results["ecart_au_seuil"])

    prediction = results["prediction"]

    references = justifications["references"]

    # ========================================================
    # 1. Vérification des valeurs numériques
    # ========================================================

    if not np.isfinite([score, threshold, gap]).all():
        raise ValueError(
            "Valeurs numériques invalides."
        )

    if score < 0:
        raise ValueError(
            "Le score d'anomalie ne peut pas être négatif."
        )

    if threshold <= 0:
        raise ValueError(
            "Seuil de décision invalide."
        )

    if not np.isclose(
        threshold,
        assistant_threshold,
        atol=1e-6,
        rtol=0
    ):
        raise ValueError(
            "Le seuil ne correspond pas au détecteur."
        )

    # ========================================================
    # 2. Vérification de l'écart au seuil
    # ========================================================

    expected_gap = score - threshold

    if not np.isclose(
        gap,
        expected_gap,
        atol=1e-6,
        rtol=0
    ):
        raise ValueError(
            "Écart au seuil incohérent."
        )

    # ========================================================
    # 3. Vérification des voisins
    # ========================================================

    if len(references) != assistant_k:
        raise ValueError(
            "Nombre de références incorrect."
        )

    distances = [
        float(ref["distance"])
        for ref in references
    ]

    if not np.isfinite(distances).all():
        raise ValueError(
            "Distances invalides."
        )

    if any(distance < 0 for distance in distances):
        raise ValueError(
            "Une distance négative a été détectée."
        )

    if not np.isclose(
        np.mean(distances),
        score,
        atol=1e-5,
        rtol=1e-6
    ):
        raise ValueError(
            "Score incompatible avec les cinq distances."
        )

    # Vérification des statistiques du rapport

    expected_stats = {
        "distance_minimale": min(distances),
        "distance_maximale": max(distances),
        "distance_moyenne": np.mean(distances)
    }

    for key, expected_value in expected_stats.items():

        if not np.isclose(
            justifications[key],
            expected_value,
            atol=1e-5,
            rtol=1e-6
        ):
            raise ValueError(
                f"Statistique incohérente : {key}"
            )

    # ========================================================
    # 4. Vérification de la classification
    # ========================================================

    expected_prediction = int(score >= threshold)

    if prediction != expected_prediction:
        raise ValueError(
            "Prédiction incompatible avec le seuil."
        )

    expected_decision = (
        "Défectueux"
        if expected_prediction == 1
        else "Conforme"
    )

    if results["decision_automatique"] != expected_decision:
        raise ValueError(
            "Décision automatique incohérente."
        )

    if results["alerte_anomalie"] != bool(expected_prediction):
        raise ValueError(
            "État de l'alerte incohérent."
        )

    # ========================================================
    # 5. Application des règles métier
    # ========================================================

    if prediction == 0:

        rule_id = "REGLE_01"

        interpretation = (
            "Le score d'anomalie est inférieur "
            "au seuil de décision."
        )

        conclusion = (
            "Le système de détection classe "
            "automatiquement le produit comme conforme."
        )

        recommendations = [
            "Soumettre le résultat à la validation "
            "de l'opérateur.",

            "Conserver les résultats de l'analyse "
            "pour assurer la traçabilité.",

            "Effectuer une inspection complémentaire "
            "en cas de doute visuel."
        ]

        action = "Validation par un opérateur"

    else:

        rule_id = "REGLE_02"

        interpretation = (
            "Le score d'anomalie atteint ou dépasse "
            "le seuil de décision."
        )

        conclusion = (
            "Le système de détection signale "
            "une anomalie potentielle."
        )

        recommendations = [
            "Effectuer une inspection visuelle "
            "complémentaire du produit.",

            "Comparer le produit analysé avec "
            "les références conformes disponibles.",

            "Soumettre le produit à une validation "
            "humaine avant toute décision définitive.",

            "Documenter les observations de l'opérateur."
        ]

        action = "Inspection complémentaire"

    # ========================================================
    # 6. Définition des limites
    # ========================================================

    restrictions = [

        "Ne pas inventer une catégorie de défaut.",

        "Ne pas inventer une localisation du défaut.",

        "Ne pas attribuer une cause industrielle "
        "sans mesure complémentaire.",

        "Ne pas produire un pourcentage de confiance "
        "non calibré.",

        "Ne pas déduire la gravité du défaut "
        "à partir du score.",

        "Ne pas prononcer une décision définitive "
        "à la place de l'opérateur."
    ]

    # ========================================================
    # 7. Enrichissement du rapport
    # ========================================================

    enriched_report["moteur_regles"] = {

        "version": "1.0",

        "regle_appliquee": rule_id,

        "coherence_numerique": True,

        "interpretation": interpretation,

        "conclusion_automatique": conclusion,

        "action_recommandee": action,

        "recommandations": recommendations,

        "restrictions": restrictions,

        "validation_humaine_requise": True
    }

    return enriched_report


def generate_fallback_interpretation(report_data):

    # Vérification préalable des données

    verified_report = apply_quality_rules(
        report_data
    )

    prediction = verified_report[
        "resultats"
    ]["prediction"]

    if prediction == 0:

        text = (
            "Le score d'anomalie est inférieur au seuil "
            "de décision. La bouteille est classée comme "
            "conforme par le système automatique, "
            "sous réserve de validation par un opérateur."
        )

    else:

        text = (
            "Le score d'anomalie atteint ou dépasse "
            "le seuil de décision, ce qui signale "
            "une anomalie potentielle. Une inspection "
            "complémentaire et une validation humaine "
            "sont recommandées."
        )

    return text
