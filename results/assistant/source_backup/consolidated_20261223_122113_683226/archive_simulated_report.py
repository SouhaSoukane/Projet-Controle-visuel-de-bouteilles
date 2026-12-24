def archive_simulated_report(report):

    identification = report["identification"]

    validation = report["validation_humaine"]

    trace = report["tracabilite"]

    # Vérification du type de rapport

    if validation["simulation"] is not True:

        raise ValueError(
            "Ce répertoire est réservé aux simulations."
        )

    if validation["statut"] != "Validation simulée":

        raise ValueError(
            "Statut de validation incompatible."
        )

    # Sélection du répertoire

    intervention = validation["type_intervention"]

    if intervention == "Confirmation":

        destination = SIMULATION_CONFIRMATIONS_DIR

    elif intervention == "Correction":

        destination = SIMULATION_CORRECTIONS_DIR

    else:

        raise ValueError(
            "Type d'intervention inconnu."
        )

    report_id = identification["rapport_id"]

    validation_id = validation["validation_id"]

    version = trace["version_rapport"]

    # Vérification des identifiants

    for identifier in [report_id, validation_id]:

        if not re.fullmatch(
            r"[A-Za-z0-9_-]+",
            identifier
        ):

            raise ValueError(
                "Identifiant de fichier invalide."
            )

    # Nom unique

    file_name = (

        f"{report_id}_"

        f"v{version}_"

        f"{validation_id}.json"
    )

    output_path = destination / file_name

    # Sérialisation

    serialized_report = json.dumps(

        report,

        ensure_ascii=False,

        indent=4,

        default=convert_json_value,

        allow_nan=False
    )

    expected_content = json.loads(
        serialized_report
    )

    # Prévention des écrasements

    if output_path.exists():

        with open(
            output_path,
            "r",
            encoding="utf-8"
        ) as file:

            existing_content = json.load(file)

        if existing_content != expected_content:

            raise ValueError(
                f"Conflit de contenu pour {file_name}"
            )

        archive_status = "Déjà archivé"

    else:

        with open(
            output_path,
            "x",
            encoding="utf-8"
        ) as file:

            file.write(serialized_report)

        archive_status = "Nouvel archivage"

    # Relecture du fichier

    with open(
        output_path,
        "r",
        encoding="utf-8"
    ) as file:

        restored_report = json.load(file)

    if restored_report != expected_content:

        raise RuntimeError(
            "Différence détectée après sauvegarde."
        )

    # Empreinte du fichier

    checksum = compute_file_sha256(
        output_path
    )

    return {

        "Rapport_ID": report_id,

        "Validation_ID": validation_id,

        "Image": report["produit"]["image"],

        "Intervention": intervention,

        "Version": version,

        "Fichier": file_name,

        "Chemin": str(
            output_path.relative_to(PROJECT_ROOT)
        ),

        "Taille_Kio": round(
            output_path.stat().st_size / 1024,
            3
        ),

        "SHA256": checksum,

        "Statut_archivage": archive_status,

        "Integrite_verifiee": True
    }
