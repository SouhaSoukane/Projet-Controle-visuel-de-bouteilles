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
