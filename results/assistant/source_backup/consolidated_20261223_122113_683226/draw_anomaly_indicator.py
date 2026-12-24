def draw_anomaly_indicator(
    c,
    score,
    threshold,
    x,
    y,
    width
):

    score = float(score)

    threshold = float(threshold)

    if (
        not np.isfinite(score)
        or not np.isfinite(threshold)
        or score < 0
        or threshold <= 0
    ):

        raise ValueError(
            "Score ou seuil invalide."
        )

    # Échelle commune aux rapports courants

    max_value = max(
        15.0,
        score * 1.15,
        threshold * 1.25
    )

    bar_height = 12

    threshold_x = (
        x + width * threshold / max_value
    )

    score_x = (
        x + width * score / max_value
    )

    # Zone conforme

    c.setFillColor(PDF_COLORS["green"])

    c.rect(
        x,
        y,
        threshold_x - x,
        bar_height,
        fill=1,
        stroke=0
    )

    # Zone d'anomalie potentielle

    c.setFillColor(PDF_COLORS["red"])

    c.rect(
        threshold_x,
        y,
        x + width - threshold_x,
        bar_height,
        fill=1,
        stroke=0
    )

    # Seuil de décision

    c.setStrokeColor(PDF_COLORS["navy"])

    c.setLineWidth(1.2)

    c.setDash(3, 2)

    c.line(
        threshold_x,
        y - 9,
        threshold_x,
        y + 22
    )

    c.setDash()

    # Marqueur du score

    c.setFillColor(PDF_COLORS["navy"])

    c.setStrokeColor(PDF_COLORS["white"])

    c.setLineWidth(1.5)

    c.circle(
        score_x,
        y + bar_height / 2,
        6,
        fill=1,
        stroke=1
    )

    # Étiquettes

    label_x = min(
        max(score_x, x + 40),
        x + width - 40
    )

    pdf_text(

        c,

        f"Score = {score:.4f}",

        label_x,

        y + 27,

        size=9,

        font="QC-Bold",

        color="navy",

        align="center"
    )

    pdf_text(

        c,

        f"Seuil = {threshold:.4f}",

        threshold_x,

        y - 22,

        size=8,

        font="QC-Bold",

        color="primary",

        align="center"
    )

    pdf_text(
        c,
        "0",
        x,
        y - 22,
        size=8,
        color="secondary_text"
    )

    pdf_text(
        c,
        f"{max_value:.1f}",
        x + width,
        y - 22,
        size=8,
        color="secondary_text",
        align="right"
    )
