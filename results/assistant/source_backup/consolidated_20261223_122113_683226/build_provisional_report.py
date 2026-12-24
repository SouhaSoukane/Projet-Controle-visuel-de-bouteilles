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
