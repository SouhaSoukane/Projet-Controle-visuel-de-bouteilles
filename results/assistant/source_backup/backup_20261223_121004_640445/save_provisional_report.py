def save_provisional_report(report):

    report_id = report["identification"]["rapport_id"]

    if report["validation_humaine"]["statut"] != "En attente":

        raise ValueError(
            "Le rapport doit être en attente de validation."
        )

    if report["tracabilite"]["statut_rapport"] != "Provisoire":

        raise ValueError(
            "Le statut du rapport est incorrect."
        )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    output_path = (
        PROVISIONAL_REPORTS_DIR
        / f"{report_id}_{timestamp}.json"
    )

    # Sauvegarde sans écrasement

    with open(
        output_path,
        "x",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4,
            default=convert_json_value,
            allow_nan=False
        )

    # Vérification après sauvegarde

    with open(
        output_path,
        "r",
        encoding="utf-8"
    ) as file:

        restored_report = json.load(file)

    assert (
        restored_report["identification"]["rapport_id"]
        == report_id
    )

    assert (
        restored_report["resultats"]["decision_automatique"]
        == report["resultats"]["decision_automatique"]
    )

    assert (
        restored_report["validation_humaine"]["statut"]
        == "En attente"
    )

    return output_path
