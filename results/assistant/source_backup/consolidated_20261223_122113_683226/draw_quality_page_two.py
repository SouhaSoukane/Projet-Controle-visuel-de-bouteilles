def draw_quality_page_two(c, report):

    detection = report["systeme_detection"]

    references = report[
        "justifications"
    ]["references"]

    generation = report["generation_llm"]

    verification = report["verification_llm"]

    validation = report["validation_humaine"]

    trace = report["tracabilite"]


    # --------------------------------------------------------
    # En-tête
    # --------------------------------------------------------

    draw_pdf_header(

        c,

        report,

        "02  /  Justification et traçabilité"
    )


    # --------------------------------------------------------
    # Références conformes
    # --------------------------------------------------------

    pdf_section_title(

        c,

        "Les cinq références conformes les plus proches",

        725
    )

    if len(references) != 5:

        raise ValueError(
            "Le rapport doit contenir cinq références."
        )

    spacing = 7

    box_width = (
        PDF_CONTENT_WIDTH - 4 * spacing
    ) / 5

    for i, reference in enumerate(references):

        x = PDF_MARGIN + i * (
            box_width + spacing
        )

        image_path = (

            REFERENCE_IMAGES_DIR

            / reference["image"]
        )

        if not image_path.is_file():

            raise FileNotFoundError(image_path)

        pdf_box(

            c,

            x,

            578,

            box_width,

            127
        )

        pdf_text(

            c,

            f"Voisin {reference['rang']}",

            x + box_width / 2,

            690,

            size=8,

            font="QC-Bold",

            color="primary",

            align="center"
        )

        c.drawImage(

            ImageReader(str(image_path)),

            x + 7,

            609,

            width=box_width - 14,

            height=76,

            preserveAspectRatio=True,

            anchor="c",

            mask="auto"
        )

        pdf_text(

            c,

            reference["image"],

            x + box_width / 2,

            599,

            size=8,

            align="center"
        )

        pdf_text(

            c,

            f"d = {reference['distance']:.4f}",

            x + box_width / 2,

            586,

            size=8,

            font="QC-Bold",

            color="primary",

            align="center"
        )


    # --------------------------------------------------------
    # Configuration du détecteur
    # --------------------------------------------------------

    pdf_section_title(
        c,
        "Configuration du détecteur",
        548
    )

    pdf_box(
        c,
        PDF_MARGIN,
        438,
        PDF_CONTENT_WIDTH,
        91,
        background="background"
    )

    detection_info = [

        (
            "Extracteur",
            detection["extracteur"]
        ),

        (
            "Algorithme",
            detection["algorithme"]
        ),

        (
            "Distance",
            detection["distance"]
        ),

        (
            "Nombre de voisins",
            detection["nombre_voisins"]
        ),

        (
            "Références disponibles",
            detection["nombre_references"]
        ),

        (
            "Résolution d'entrée",
            " × ".join(
                map(str, detection["resolution_entree"])
            )
        )
    ]

    for i, (label, value) in enumerate(detection_info):

        column = i // 3

        row = i % 3

        x = (
            PDF_MARGIN
            + 12
            + column * 242
        )

        y = 507 - row * 25

        pdf_text(
            c,
            label,
            x,
            y,
            size=8,
            color="secondary_text"
        )

        pdf_text(
            c,
            value,
            x + 136,
            y,
            size=9,
            font="QC-Bold"
        )


    # --------------------------------------------------------
    # Assistance générative
    # --------------------------------------------------------

    pdf_section_title(
        c,
        "Assistance rédactionnelle et vérification",
        408
    )

    pdf_box(
        c,
        PDF_MARGIN,
        282,
        PDF_CONTENT_WIDTH,
        108,
        background="light_blue"
    )

    llm_info = [

        (
            "Modèle de langage",
            generation["modele"]
        ),

        (
            "Stratégie de génération",
            generation["strategie"]
        ),

        (
            "Contrôles satisfaits",
            f"{verification['controles_reussis']} / "
            f"{verification['nombre_controles']}"
        ),

        (
            "Temps de génération",
            f"{generation['temps_generation_s']:.2f} s"
        ),

        (
            "Origine du texte retenu",
            report["interpretation_finale"]["origine"]
        )
    ]

    for i, (label, value) in enumerate(llm_info):

        y = 371 - i * 19

        pdf_text(
            c,
            label,
            PDF_MARGIN + 12,
            y,
            size=9
        )

        pdf_text(
            c,
            value,
            PAGE_WIDTH - PDF_MARGIN - 12,
            y,
            size=9,
            font="QC-Bold",
            color="primary",
            align="right"
        )


    # --------------------------------------------------------
    # Validation humaine
    # --------------------------------------------------------

    pdf_section_title(
        c,
        "Validation humaine",
        254
    )

    pdf_box(
        c,
        PDF_MARGIN,
        125,
        PDF_CONTENT_WIDTH,
        111,
        background="light_orange",
        border="orange"
    )

    operator = (
        validation.get("operateur")
        or "En attente"
    )

    final_decision = (
        validation.get("decision_finale")
        or "En attente"
    )

    intervention = (
        validation.get("type_intervention")
        or "En attente"
    )

    comment = (
        validation.get("commentaire")
        or "Aucun commentaire enregistré."
    )

    validation_date = validation.get(
        "date_validation"
    )

    if validation_date:

        validation_date = datetime.fromisoformat(
            validation_date
        ).astimezone(timezone.utc).strftime(
            "%d/%m/%Y à %H:%M UTC"
        )

    else:

        validation_date = "En attente"


    pdf_text(

        c,

        f"Statut : {validation['statut']}",

        PDF_MARGIN + 12,

        216,

        size=10,

        font="QC-Bold",

        color="navy"
    )

    pdf_text(

        c,

        f"Opérateur : {operator}",

        PDF_MARGIN + 12,

        196,

        size=9
    )

    pdf_text(

        c,

        f"Décision finale : {final_decision}",

        PDF_MARGIN + 245,

        196,

        size=9,

        font="QC-Bold"
    )

    pdf_text(

        c,

        f"Intervention : {intervention}",

        PDF_MARGIN + 12,

        178,

        size=9
    )

    pdf_text(

        c,

        f"Date : {validation_date}",

        PDF_MARGIN + 245,

        178,

        size=8
    )

    pdf_paragraph(

        c,

        f"Commentaire : {comment}",

        PDF_MARGIN + 12,

        164,

        PDF_CONTENT_WIDTH - 24,

        size=8,

        leading=11,

        max_height=33
    )


    # --------------------------------------------------------
    # Limites
    # --------------------------------------------------------

    pdf_text(

        c,

        "Limites du système de détection",

        PDF_MARGIN,

        104,

        size=10,

        font="QC-Bold",

        color="primary"
    )

    pdf_paragraph(

        c,

        (
            "Le détecteur ne détermine ni la nature exacte "
            "du défaut, ni sa localisation, ni sa gravité. "
            "Toute anomalie signalée nécessite une vérification "
            "par un opérateur."
        ),

        PDF_MARGIN,

        94,

        PDF_CONTENT_WIDTH,

        size=8,

        leading=11,

        color="secondary_text",

        max_height=33
    )

    pdf_text(

        c,

        f"Version du rapport : {trace['version_rapport']}",

        PDF_MARGIN,

        51,

        size=8,

        color="secondary_text"
    )

    draw_pdf_footer(
        c,
        report,
        page=2,
        total_pages=2
    )

    c.showPage()
