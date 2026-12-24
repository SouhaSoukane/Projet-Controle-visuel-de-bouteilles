def pdf_box(
    c,
    x,
    y,
    width,
    height,
    background="white",
    border="border",
    radius=8
):

    c.setFillColor(PDF_COLORS[background])

    c.setStrokeColor(PDF_COLORS[border])

    c.setLineWidth(0.7)

    c.roundRect(
        x,
        y,
        width,
        height,
        radius,
        stroke=1,
        fill=1
    )
