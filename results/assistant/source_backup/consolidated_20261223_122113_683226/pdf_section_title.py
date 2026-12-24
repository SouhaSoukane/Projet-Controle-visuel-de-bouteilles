def pdf_section_title(c, title, y):

    c.setFillColor(PDF_COLORS["primary"])

    c.roundRect(
        PDF_MARGIN,
        y - 3,
        4,
        16,
        2,
        fill=1,
        stroke=0
    )

    pdf_text(
        c,
        title,
        PDF_MARGIN + 12,
        y,
        size=12,
        font="QC-Bold",
        color="primary"
    )
