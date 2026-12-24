def draw_pdf_footer(c, report, page, total_pages):

    c.setStrokeColor(PDF_COLORS["border"])

    c.setLineWidth(0.7)

    c.line(
        PDF_MARGIN,
        41,
        PAGE_WIDTH - PDF_MARGIN,
        41
    )

    report_id = report[
        "identification"
    ]["rapport_id"]

    pdf_text(
        c,
        report_id,
        PDF_MARGIN,
        26,
        size=7.5,
        color="secondary_text"
    )

    pdf_text(
        c,
        f"Page {page} / {total_pages}",
        PAGE_WIDTH - PDF_MARGIN,
        26,
        size=8,
        color="secondary_text",
        align="right"
    )

    if report["validation_humaine"].get(
        "simulation", False
    ):

        pdf_text(
            c,
            "Document expérimental — Validation humaine simulée",
            PDF_MARGIN,
            13,
            size=7,
            font="QC-Italic",
            color="secondary_text"
        )
