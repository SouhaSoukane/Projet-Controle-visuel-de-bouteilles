def draw_pdf_header(c, report, subtitle):

    c.setFillColor(PDF_COLORS["navy"])

    c.rect(
        0,
        PAGE_HEIGHT - 82,
        PAGE_WIDTH,
        82,
        fill=1,
        stroke=0
    )

    pdf_text(
        c,
        "GenAI Quality Lab",
        PDF_MARGIN,
        PAGE_HEIGHT - 32,
        size=19,
        font="QC-Bold",
        color="white"
    )

    pdf_text(
        c,
        "Rapport de contrôle qualité industriel",
        PDF_MARGIN,
        PAGE_HEIGHT - 54,
        size=11,
        color="white"
    )

    pdf_text(
        c,
        subtitle,
        PAGE_WIDTH - PDF_MARGIN,
        PAGE_HEIGHT - 32,
        size=10,
        font="QC-Bold",
        color="white",
        align="right"
    )

    simulation = report[
        "validation_humaine"
    ].get("simulation", False)

    if simulation:

        status = "SIMULATION EXPÉRIMENTALE"

    else:

        status = report[
            "tracabilite"
        ]["statut_rapport"].upper()

    pdf_text(
        c,
        status,
        PAGE_WIDTH - PDF_MARGIN,
        PAGE_HEIGHT - 55,
        size=8,
        font="QC-Bold",
        color="white",
        align="right"
    )
