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
