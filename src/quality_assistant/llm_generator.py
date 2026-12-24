"""Génération d'interprétations avec Qwen2.5."""

import os
import time
import psutil

from copy import deepcopy

from .quality_rules import (
    apply_quality_rules
)

from .llm_runtime import (
    llm,
    get_llm,
    get_llm_info,
    is_llm_loaded
)

from .config import (
    LLM_CONFIG,
    FINAL_PROMPT_VERSION
)

process = psutil.Process(os.getpid())



def build_quality_prompt_v3(report_data):

    # Vérification du rapport structuré

    verified_report = apply_quality_rules(report_data)

    results = verified_report["resultats"]

    rules = verified_report["moteur_regles"]

    # Instructions générales

    system_prompt = """
Tu es un assistant de contrôle qualité industriel.

Rédige exactement deux phrases courtes en français.

Explique la relation entre le score et le seuil, puis présente
la conclusion automatique et la validation humaine nécessaire.

Respecte les exemples fournis.

Aucun titre, aucune liste, aucun chiffre.

Ne précise jamais la nature, la localisation ou la gravité
d'un défaut.

Une anomalie détectée reste potentielle.
""".strip()

    # Premier exemple fictif

    example_user_1 = """
Produit : pièce métallique.
Score inférieur au seuil.
Décision automatique : conforme.
Action : validation par un opérateur.
""".strip()

    example_assistant_1 = """
Le score d'anomalie est inférieur au seuil de décision.
La pièce métallique est considérée comme conforme par
le système et nécessite une validation humaine.
""".strip().replace("\n", " ")

    # Deuxième exemple fictif

    example_user_2 = """
Produit : composant mécanique.
Score supérieur au seuil.
Décision automatique : défectueux.
Action : inspection complémentaire.
""".strip()

    example_assistant_2 = """
Le score d'anomalie dépasse le seuil de décision.
Le système signale une anomalie potentielle sur le composant
mécanique et recommande une inspection complémentaire
ainsi qu'une validation humaine.
""".strip().replace("\n", " ")

    # Véritable produit à analyser

    user_prompt = f"""
Produit : bouteille.
{rules["interpretation"]}
Décision automatique : {results["decision_automatique"]}.
Action : {rules["action_recommandee"]}.
Validation humaine obligatoire.
""".strip()

    # Construction du contexte conversationnel

    messages = [

        {
            "role": "system",
            "content": system_prompt
        },

        {
            "role": "user",
            "content": example_user_1
        },

        {
            "role": "assistant",
            "content": example_assistant_1
        },

        {
            "role": "user",
            "content": example_user_2
        },

        {
            "role": "assistant",
            "content": example_assistant_2
        },

        {
            "role": "user",
            "content": user_prompt
        }
    ]

    return messages


def generate_quality_interpretation_v3(
    report_data,
    max_tokens=80
):

    messages = build_quality_prompt_v3(report_data)

    ram_before = (
        process.memory_info().rss / 1024**3
    )

    start_time = time.perf_counter()

    response = llm.create_chat_completion(

        messages=messages,

        max_tokens=max_tokens,

        temperature=0.0,

        repeat_penalty=1.1,

        seed=42
    )

    duration = time.perf_counter() - start_time

    ram_after = (
        process.memory_info().rss / 1024**3
    )

    choice = response["choices"][0]

    generated_text = (
        choice["message"]["content"] or ""
    ).strip()

    usage = response["usage"]

    generated_tokens = usage["completion_tokens"]

    return {

        "modele": "Qwen2.5-1.5B-Instruct",

        "quantification": "Q4_K_M",

        "device": "CPU",

        "version_prompt": "V3",

        "strategie": "Few-shot prompting",

        "nombre_exemples": 2,

        "texte_genere": generated_text,

        "tokens_entree": usage["prompt_tokens"],

        "tokens_generes": generated_tokens,

        "tokens_totaux": usage["total_tokens"],

        "temps_generation_s": duration,

        "tokens_par_seconde": (
            generated_tokens / duration
            if duration > 0 else 0
        ),

        "fin_generation": choice["finish_reason"],

        "ram_avant_gio": ram_before,

        "ram_processus_gio": ram_after,

        "statut_verification": "En attente"
    }


def generate_interpretation(
    report_data,
    max_tokens=None
):

    if max_tokens is None:

        max_tokens = LLM_CONFIG["max_tokens"]

    if (
        isinstance(max_tokens, bool)
        or not isinstance(max_tokens, int)
        or max_tokens <= 0
    ):

        raise ValueError(
            "Le nombre de tokens doit être un entier positif."
        )

    # Vérification avant le chargement du LLM

    verified_report = apply_quality_rules(
        deepcopy(report_data)
    )

    already_loaded = is_llm_loaded()

    start_total = time.perf_counter()

    # Préparation et chargement du modèle si nécessaire

    start_loading = time.perf_counter()

    get_llm()

    loading_duration = (
        time.perf_counter() - start_loading
    )

    # Génération avec la fonction expérimentale originale

    generation = generate_quality_interpretation_v3(

        verified_report,

        max_tokens=max_tokens
    )

    total_duration = (
        time.perf_counter() - start_total
    )

    # Informations complémentaires de traçabilité

    generation["modele_deja_charge"] = (
        already_loaded
    )

    generation["temps_preparation_modele_s"] = (
        loading_duration
    )

    generation["temps_total_llm_s"] = (
        total_duration
    )

    return generation
