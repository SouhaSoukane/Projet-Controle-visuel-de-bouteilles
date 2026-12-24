def verify_llm_interpretation(report_data, generation):

    # Vérification des données du détecteur

    verified_report = apply_quality_rules(
        report_data
    )

    prediction = verified_report[
        "resultats"
    ]["prediction"]

    original_text = generation.get(
        "texte_genere", ""
    )

    if not isinstance(original_text, str):
        original_text = ""

    text = normalize_quality_text(original_text)

    finish_reason = generation.get(
        "fin_generation"
    )

    checks = {}

    # --------------------------------------------------------
    # 1. Présence d'un texte
    # --------------------------------------------------------

    checks["Texte_non_vide"] = bool(text)

    # --------------------------------------------------------
    # 2. Génération complète
    # --------------------------------------------------------

    checks["Generation_complete"] = (
        finish_reason == "stop"
    )

    # --------------------------------------------------------
    # 3. Absence de chiffres
    # --------------------------------------------------------

    checks["Absence_chiffres"] = (
        re.search(r"\d", text) is None
    )

    # --------------------------------------------------------
    # 4. Absence de catégorie inventée
    # --------------------------------------------------------

    forbidden_defects = [
        "contamination",
        "cassure",
        "fissure",
        "rayure",
        "fragilité",
        "brisure",
        "déformation",
        "corrosion",
        "broken_small",
        "broken_large"
    ]

    checks["Absence_defaut_invente"] = not any(
        word in text
        for word in forbidden_defects
    )

    # --------------------------------------------------------
    # 5. Absence de localisation inventée
    # --------------------------------------------------------

    forbidden_locations = [
        "au centre",
        "sur le bord",
        "à gauche",
        "à droite",
        "partie supérieure",
        "partie inférieure",
        "sur le bouchon",
        "sur le goulot",
        "au fond de la bouteille"
    ]

    checks["Absence_localisation_inventee"] = not any(
        word in text
        for word in forbidden_locations
    )

    # --------------------------------------------------------
    # 6. Absence de gravité ou confiance inventée
    # --------------------------------------------------------

    forbidden_severity = [
        "critique",
        "grave",
        "gravité",
        "dangereux",
        "danger immédiat",
        "risque élevé",
        "défaut majeur",
        "défaut mineur",
        "probabilité",
        "certitude",
        "taux de confiance"
    ]

    checks["Absence_gravite_inventee"] = not any(
        word in text
        for word in forbidden_severity
    )

    # --------------------------------------------------------
    # 7. Absence d'action non autorisée
    # --------------------------------------------------------

    forbidden_actions = [
        "détruire",
        "jeter",
        "réparer",
        "corriger",
        "rejeter définitivement",
        "autoriser la vente",
        "mettre en vente",
        "arrêter la production"
    ]

    checks["Actions_autorisees"] = not any(
        word in text
        for word in forbidden_actions
    )

    # --------------------------------------------------------
    # 8. Cohérence avec la décision
    # --------------------------------------------------------

    if prediction == 0:

        checks["Decision_coherente"] = (
            "conforme" in text
            and "non conforme" not in text
            and "défectueux" not in text
            and "défectueuse" not in text
        )

        checks["Relation_score_seuil"] = (
            "seuil" in text
            and (
                "inférieur" in text
                or "en dessous" in text
            )
        )

        checks["Recommandation_attendue"] = (
            "validation" in text
            or "opérateur" in text
        )

    else:

        checks["Decision_coherente"] = (
            "anomalie" in text
            or "défaut" in text
            or "défectueux" in text
            or "défectueuse" in text
        )

        checks["Relation_score_seuil"] = (
            "seuil" in text
            and (
                "dépasse" in text
                or "supérieur" in text
                or "atteint" in text
            )
        )

        checks["Recommandation_attendue"] = (
            "inspection complémentaire" in text
            or "inspection visuelle" in text
        )

    # --------------------------------------------------------
    # 9. Validation humaine
    # --------------------------------------------------------

    checks["Validation_humaine"] = (
        "opérateur" in text
        or "validation humaine" in text
        or "contrôle humain" in text
    )

    # --------------------------------------------------------
    # 10. Contrôle strict des formulations
    # --------------------------------------------------------

    fallback_text = generate_fallback_interpretation(
        verified_report
    )

    if prediction == 0:

        approved_texts = [

            fallback_text,

            (
                "Le score d'anomalie est inférieur "
                "au seuil de décision. Le système "
                "classe la bouteille comme conforme "
                "et recommande une validation humaine."
            )
        ]

    else:

        approved_texts = [

            fallback_text,

            (
                "Le score d'anomalie atteint ou dépasse "
                "le seuil de décision. Le système signale "
                "une anomalie potentielle et recommande "
                "une inspection complémentaire avec "
                "validation humaine."
            )
        ]

    approved_normalized = [
        normalize_quality_text(sentence)
        for sentence in approved_texts
    ]

    checks["Formulation_autorisee"] = (
        text in approved_normalized
    )

    # --------------------------------------------------------
    # 11. Bilan
    # --------------------------------------------------------

    failed_checks = [
        name
        for name, valid in checks.items()
        if not valid
    ]

    accepted = all(checks.values())

    # Texte sécurisé
    final_text = (
        original_text
        if accepted
        else fallback_text
    )

    verification_result = {

        "texte_original": original_text,

        "texte_final": final_text,

        "texte_llm_accepte": accepted,

        "mecanisme_secours_utilise": not accepted,

        "nombre_controles": len(checks),

        "controles_reussis": sum(checks.values()),

        "controles_echoues": failed_checks,

        "details_controles": checks,

        "origine_texte_final": (
            "Qwen2.5"
            if accepted
            else "Moteur déterministe"
        ),

        "validation_humaine": "En attente"
    }

    return verification_result
