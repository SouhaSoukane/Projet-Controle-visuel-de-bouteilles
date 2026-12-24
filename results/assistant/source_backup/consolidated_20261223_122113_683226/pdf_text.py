def pdf_text(
    c,
    text,
    x,
    y,
    size=10,
    font="QC-Regular",
    color="text",
    align="left"
):

    c.setFont(font, size)

    c.setFillColor(PDF_COLORS[color])

    if align == "center":

        c.drawCentredString(
            x, y, str(text)
        )

    elif align == "right":

        c.drawRightString(
            x, y, str(text)
        )

    else:

        c.drawString(
            x, y, str(text)
        )
