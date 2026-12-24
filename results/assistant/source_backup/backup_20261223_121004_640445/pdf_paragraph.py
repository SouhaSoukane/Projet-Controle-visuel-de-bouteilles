def pdf_paragraph(
    c,
    text,
    x,
    y,
    width,
    size=10,
    leading=15,
    color="text",
    font="QC-Regular",
    max_height=None
):

    style = ParagraphStyle(

        name="QualityParagraph",

        fontName=font,

        fontSize=size,

        leading=leading,

        textColor=PDF_COLORS[color],

        spaceAfter=0,

        spaceBefore=0
    )

    safe_text = escape(str(text)).replace(
        "\n", "<br/>"
    )

    paragraph = Paragraph(
        safe_text,
        style
    )

    _, height = paragraph.wrap(
        width,
        PAGE_HEIGHT
    )

    if max_height is not None and height > max_height:

        raise ValueError(
            "Le texte dépasse l'espace disponible dans le PDF."
        )

    paragraph.drawOn(
        c,
        x,
        y - height
    )

    return y - height
