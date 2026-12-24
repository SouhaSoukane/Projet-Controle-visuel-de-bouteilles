def draw_quality_page_one(
    c,
    report,
    image_path
):

    identification = report["identification"]

    product = report["produit"]

    results = report["resultats"]

    interpretation = report["interpretation_finale"]

    decision = results["decision_automatique"]

    score = results["score_anomalie"]

    threshold = results["seuil_decision"]

    difference = results["ecart_au_seuil"]

    # Couleurs selon la décision

    is_normal = decision == "Conforme"

    decision_color = (
        "green" if is_normal else "red"
    )

    decision_background = (
        "light_green" if is_normal else "light_red"
    )


    # --------------------------------------------------------
    # En-tête
    # --------------------------------------------------------

    draw_pdf_header(
        c,
        report,
        "01  /  Résultats de l'analyse"
    )


    # --------------------------------------------------------
    # Identification
    # --------------------------------------------------------

    pdf_text(
        c,
        f"Produit : {product['categorie']}",
        PDF_MARGIN,
        737,
        size=10,
        font="QC-Bold"
    )

    pdf_text(
        c,
        f"Image : {product['image']}",
        PAGE_WIDTH - PDF_MARGIN,
        737,
        size=10,
        align="right"
    )

    analysis_date = datetime.fromisoformat(
        identification["date_analyse_utc"]
    ).astimezone(timezone.utc)

    pdf_text(

        c,

        "Date d'analyse : "
        + analysis_date.strftime("%d/%m/%Y à %H:%M:%S UTC"),

        PDF_MARGIN,

        720,

        size=9,

        color="secondary_text"
    )


    # --------------------------------------------------------
    # Image et résultats
    # --------------------------------------------------------

    pdf_section_title(
        c,
        "Résultat du contrôle automatique",
        690
    )

    pdf_box(
        c,
        PDF_MARGIN,
        498,
        180,
        170
    )

    image_path = Path(image_path)

    if not image_path.is_file():

        raise FileNotFoundError(image_path)

    if image_path.name != product["image"]:

        raise ValueError(
            "L'image ne correspond pas au rapport."
        )

    c.drawImage(

        ImageReader(str(image_path)),

        PDF_MARGIN + 12,

        506,

        width=156,

        height=154,

        preserveAspectRatio=True,

        anchor="c",

        mask="auto"
    )


    # Encadré des résultats

    box_x = PDF_MARGIN + 195

    box_width = PDF_CONTENT_WIDTH - 195

    pdf_box(
        c,
        box_x,
        498,
        box_width,
        170,
        background=decision_background,
        border=decision_color
    )

    pdf_text(
        c,
        "DÉCISION AUTOMATIQUE",
        box_x + 15,
        643,
        size=9,
        font="QC-Bold",
        color=decision_color
    )

    pdf_text(
        c,
        decision,
        box_x + 15,
        613,
        size=20,
        font="QC-Bold",
        color=decision_color
    )

    score_rows = [

        ("Score d'anomalie", f"{score:.6f}"),

        ("Seuil de décision", f"{threshold:.6f}"),

        ("Écart au seuil", f"{difference:+.6f}"),

        (
            "Temps d'analyse",
            f"{results['temps_analyse_s']:.3f} s"
        )
    ]

    for i, (label, value) in enumerate(score_rows):

        row_y = 583 - i * 22

        pdf_text(
            c,
            label,
            box_x + 15,
            row_y,
            size=9
        )

        pdf_text(
            c,
            value,
            box_x + box_width - 15,
            row_y,
            size=10,
            font="QC-Bold",
            align="right"
        )


    # --------------------------------------------------------
    # Indicateur du score
    # --------------------------------------------------------

    pdf_section_title(
        c,
        "Position du score par rapport au seuil",
        466
    )

    draw_anomaly_indicator(

        c,

        score,

        threshold,

        PDF_MARGIN + 12,

        410,

        PDF_CONTENT_WIDTH - 24
    )

    pdf_text(
        c,
        "Le score représente une distance et non une probabilité de défaut.",
        PDF_MARGIN,
        366,
        size=8,
        font="QC-Italic",
        color="secondary_text"
    )


    # --------------------------------------------------------
    # Interprétation retenue
    # --------------------------------------------------------

    pdf_section_title(
        c,
        "Interprétation du résultat",
        336
    )

    pdf_box(
        c,
        PDF_MARGIN,
        232,
        PDF_CONTENT_WIDTH,
        86,
        background="light_blue"
    )

    pdf_paragraph(

        c,

        interpretation["texte"],

        PDF_MARGIN + 13,

        305,

        PDF_CONTENT_WIDTH - 26,

        size=10,

        leading=14,

        max_height=55
    )

    pdf_text(

        c,

        f"Origine : {interpretation['origine']}",

        PDF_MARGIN + 13,

        241,

        size=8,

        font="QC-Italic",

        color="secondary_text"
    )


    # --------------------------------------------------------
    # Recommandations
    # --------------------------------------------------------

    pdf_section_title(
        c,
        "Recommandations à l'opérateur",
        205
    )

    y_position = 187

    for i, recommendation in enumerate(

        interpretation["recommandations"],

        start=1
    ):

        y_position = pdf_paragraph(

            c,

            f"{i}. {recommendation}",

            PDF_MARGIN + 5,

            y_position,

            PDF_CONTENT_WIDTH - 10,

            size=9,

            leading=13
        )

        y_position -= 5

    if y_position < 90:

        raise ValueError(
            "Les recommandations dépassent la zone prévue."
        )


    # --------------------------------------------------------
    # Action recommandée
    # --------------------------------------------------------

    pdf_box(

        c,

        PDF_MARGIN,

        54,

        PDF_CONTENT_WIDTH,

        32,

        background="light_orange",

        border="orange"
    )

    pdf_text(

        c,

        "Action recommandée : "
        + interpretation["action_recommandee"],

        PDF_MARGIN + 12,

        66,

        size=10,

        font="QC-Bold",

        color="navy"
    )


    # Pied de page

    draw_pdf_footer(
        c,
        report,
        page=1,
        total_pages=2
    )

    c.showPage()
