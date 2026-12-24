def draw_correction_pdf_page(c, report):

    product = report["produit"]

    results = report["resultats"]

    validation = report["validation_humaine"]

    trace = report["tracabilite"]

    automatic_decision = results[
        "decision_automatique"
    ]

    final_decision = validation[
        "decision_finale"
    ]

    score = float(results["score_anomalie"])

    threshold = float(results["seuil_decision"])

    difference = float(results["ecart_au_seuil"])


    # Vérification du type de rapport

    if validation["simulation"] is not True:

        raise ValueError(
            "Le rapport doit correspondre à une simulation."
        )

    if validation["type_intervention"] != "Correction":

        raise ValueError(
            "Le rapport ne correspond pas à une correction."
        )

    if automatic_decision == final_decision:

        raise ValueError(
            "Les deux décisions sont identiques."
        )


    # Identification du type d'erreur

    if (
        automatic_decision == "Conforme"
        and final_decision == "Défectueux"
    ):

        error_type = "Faux négatif"

    elif (
        automatic_decision == "Défectueux"
        and final_decision == "Conforme"
    ):

        error_type = "Faux positif"

    else:

        raise ValueError(
            "Combinaison de décisions incorrecte."
        )


    # Couleurs

    initial_color = (

        "green"

        if automatic_decision == "Conforme"

        else "red"
    )

    initial_background = (

        "light_green"

        if automatic_decision == "Conforme"

        else "light_red"
    )

    final_color = (

        "green"

        if final_decision == "Conforme"

        else "red"
    )

    final_background = (

        "light_green"

        if final_decision == "Conforme"

        else "light_red"
    )


    # ========================================================
    # En-tête
    # ========================================================

    draw_pdf_header(

        c,

        report,

        "Rapport de correction"
    )


    # ========================================================
    # Identification du produit
    # ========================================================

    pdf_text(

        c,

        f"Produit : {product['categorie']}",

        PDF_MARGIN,

        736,

        size=10,

        font="QC-Bold"
    )

    pdf_text(

        c,

        f"Image : {product['image']}",

        PAGE_WIDTH - PDF_MARGIN,

        736,

        size=10,

        align="right"
    )


    # ========================================================
    # Résultats du détecteur
    # ========================================================

    pdf_section_title(

        c,

        "Résultat initial du détecteur",

        704
    )


    image_path = Path(product["chemin"])

    if not image_path.is_absolute():

        image_path = PROJECT_ROOT / image_path

    if not image_path.is_file():

        raise FileNotFoundError(image_path)

    if image_path.name != product["image"]:

        raise ValueError(
            "Image incompatible avec le rapport."
        )


    # Image du produit

    pdf_box(

        c,

        PDF_MARGIN,

        535,

        155,

        150
    )

    c.drawImage(

        ImageReader(str(image_path)),

        PDF_MARGIN + 8,

        543,

        width=139,

        height=134,

        preserveAspectRatio=True,

        anchor="c",

        mask="auto"
    )


    # Informations numériques

    box_x = PDF_MARGIN + 170

    box_width = PDF_CONTENT_WIDTH - 170

    pdf_box(

        c,

        box_x,

        535,

        box_width,

        150,

        background="background"
    )


    information = [

        ("Modèle", "ResNet18 + k-NN"),

        ("Score d'anomalie", f"{score:.6f}"),

        ("Seuil de décision", f"{threshold:.6f}"),

        ("Écart au seuil", f"{difference:+.6f}"),

        ("Type d'erreur", error_type)
    ]


    for i, (label, value) in enumerate(information):

        y = 663 - i * 26

        pdf_text(

            c,

            label,

            box_x + 14,

            y,

            size=9,

            color="secondary_text"
        )

        pdf_text(

            c,

            value,

            box_x + box_width - 14,

            y,

            size=10,

            font="QC-Bold",

            color=(
                "orange"
                if label == "Type d'erreur"
                else "navy"
            ),

            align="right"
        )


    # ========================================================
    # Indicateur graphique
    # ========================================================

    pdf_section_title(

        c,

        "Position du score avant correction",

        504
    )

    draw_anomaly_indicator(

        c,

        score,

        threshold,

        PDF_MARGIN + 12,

        453,

        PDF_CONTENT_WIDTH - 24
    )


    # ========================================================
    # Comparaison des décisions
    # ========================================================

    pdf_section_title(

        c,

        "Comparaison des décisions",

        397
    )

    decision_width = (
        PDF_CONTENT_WIDTH - 16
    ) / 2


    # Décision automatique

    pdf_box(

        c,

        PDF_MARGIN,

        300,

        decision_width,

        78,

        background=initial_background,

        border=initial_color
    )

    pdf_text(

        c,

        "DÉCISION AUTOMATIQUE",

        PDF_MARGIN + decision_width / 2,

        354,

        size=9,

        font="QC-Bold",

        color=initial_color,

        align="center"
    )

    pdf_text(

        c,

        automatic_decision,

        PDF_MARGIN + decision_width / 2,

        321,

        size=17,

        font="QC-Bold",

        color=initial_color,

        align="center"
    )


    # Décision corrigée

    final_x = (

        PDF_MARGIN

        + decision_width

        + 16
    )

    pdf_box(

        c,

        final_x,

        300,

        decision_width,

        78,

        background=final_background,

        border=final_color
    )

    pdf_text(

        c,

        "DÉCISION SIMULÉE APRÈS CORRECTION",

        final_x + decision_width / 2,

        354,

        size=8,

        font="QC-Bold",

        color=final_color,

        align="center"
    )

    pdf_text(

        c,

        final_decision,

        final_x + decision_width / 2,

        321,

        size=17,

        font="QC-Bold",

        color=final_color,

        align="center"
    )


    # ========================================================
    # Justification de la correction
    # ========================================================

    pdf_section_title(

        c,

        "Justification de l'intervention simulée",

        270
    )

    pdf_box(

        c,

        PDF_MARGIN,

        181,

        PDF_CONTENT_WIDTH,

        70,

        background="light_blue"
    )

    pdf_paragraph(

        c,

        validation["commentaire"],

        PDF_MARGIN + 12,

        238,

        PDF_CONTENT_WIDTH - 24,

        size=9,

        leading=13,

        max_height=48
    )


    # ========================================================
    # Traçabilité
    # ========================================================

    pdf_section_title(

        c,

        "Traçabilité de l'intervention",

        153
    )

    validation_date = datetime.fromisoformat(

        validation["date_validation"]

    ).astimezone(timezone.utc).strftime(

        "%d/%m/%Y à %H:%M:%S UTC"
    )


    pdf_text(

        c,

        f"Opérateur : {validation['operateur']}",

        PDF_MARGIN,

        130,

        size=9
    )

    pdf_text(

        c,

        f"Version : {trace['version_rapport']}",

        PAGE_WIDTH - PDF_MARGIN,

        130,

        size=9,

        align="right"
    )

    pdf_text(

        c,

        f"Date de validation : {validation_date}",

        PDF_MARGIN,

        112,

        size=9
    )

    pdf_text(

        c,

        f"Validation : {validation['validation_id']}",

        PDF_MARGIN,

        94,

        size=8,

        color="secondary_text"
    )


    # Mention méthodologique

    pdf_paragraph(

        c,

        (
            "La correction est simulée à partir des annotations "
            "du jeu de données MVTec Bottle. Les résultats "
            "originaux du détecteur sont conservés."
        ),

        PDF_MARGIN,

        80,

        PDF_CONTENT_WIDTH,

        size=8,

        leading=11,

        font="QC-Italic",

        color="secondary_text",

        max_height=32
    )


    draw_pdf_footer(

        c,

        report,

        page=1,

        total_pages=1
    )

    c.showPage()
