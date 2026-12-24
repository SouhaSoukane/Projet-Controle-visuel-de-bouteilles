"""Exportation des rapports de contrôle qualité au format PDF."""

import os
import io
import re
import time
import hashlib
import unicodedata

import numpy as np
import psutil
import pymupdf

from pathlib import Path
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph

from .config import (

    A4,
    PAGE_HEIGHT,
    PAGE_WIDTH,
    PDF_CONTENT_WIDTH,
    PDF_MARGIN,
    PDF_CORRECTIONS_DIR,
    PDF_PROVISIONAL_DIR,
    PDF_SIMULATION_DIR,
    PDF_VALIDATED_DIR,
    PROJECT_ROOT,
    REFERENCE_IMAGES_DIR,
    load_pdf_colors,
    register_pdf_fonts
)

PDF_COLORS = load_pdf_colors()

REGISTERED_FONTS = register_pdf_fonts()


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

    if not generation.get("utilise", True):

        llm_info = [

            ("Mode de fonctionnement",
             "Rapide"),

            ("Modèle de langage",
             "Non sollicité"),

            ("Méthode de rédaction",
             "Règles métier"),

            ("Vérification linguistique",
             "Non applicable"),

            ("Origine du texte retenu",
             report["interpretation_finale"]["origine"])
        ]

    else:

        llm_info = [

            ("Modèle de langage",
             generation["modele"]),

            ("Stratégie de génération",
             generation["strategie"]),

            ("Contrôles satisfaits",
             f"{verification['controles_reussis']} / "
             f"{verification['nombre_controles']}"),

            ("Temps de génération",
             f"{generation['temps_generation_s']:.2f} s"),

            ("Origine du texte retenu",
             report["interpretation_finale"]["origine"])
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


def generate_complete_quality_pdf(

    report,

    image_path
):

    start_time = time.perf_counter()

    process = psutil.Process(
        os.getpid()
    )

    initial_ram = (
        process.memory_info().rss / 1024**2
    )

    report_id = report[
        "identification"
    ]["rapport_id"]

    validation = report["validation_humaine"]

    simulation = validation.get(
        "simulation",
        False
    )

    # Choix du répertoire

    if simulation:

        destination = PDF_SIMULATION_DIR

    elif validation["statut"] == "En attente":

        destination = PDF_PROVISIONAL_DIR

    elif validation["statut"] == "Validé":

        destination = PDF_VALIDATED_DIR

    else:

        raise ValueError(
            "Statut de validation incompatible."
        )

    destination.mkdir(
        parents=True,
        exist_ok=True
    )

    # Nom du fichier

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    file_name = (

        f"{report_id}_"

        f"v{report['tracabilite']['version_rapport']}_"

        f"{timestamp}.pdf"
    )

    output_path = destination / file_name

    # Construction du PDF en mémoire

    pdf_buffer = io.BytesIO()

    c = canvas.Canvas(

        pdf_buffer,

        pagesize=A4,

        pageCompression=1
    )

    c.setTitle(
        "Rapport de contrôle qualité"
    )

    c.setAuthor(
        "GenAI Quality Lab"
    )

    c.setSubject(
        "Analyse automatique et validation humaine"
    )

    # Construction des pages

    draw_quality_page_one(

        c,

        report,

        image_path
    )

    draw_quality_page_two(

        c,

        report
    )

    c.save()

    pdf_bytes = pdf_buffer.getvalue()


    # Vérification du PDF avant sauvegarde

    with pymupdf.open(

        stream=pdf_bytes,

        filetype="pdf"

    ) as document:

        number_pages = len(document)

        extracted_text = "\n".join(

            page.get_text()

            for page in document
        )

        if number_pages != 2:

            raise ValueError(
                "Le document doit contenir deux pages."
            )

        if report_id not in extracted_text:

            raise ValueError(
                "Identifiant du rapport absent du PDF."
            )

        if report["produit"]["image"] not in extracted_text:

            raise ValueError(
                "Nom de l'image absent du PDF."
            )

        if simulation:

            if "SIMULATION EXPÉRIMENTALE" not in extracted_text:

                raise ValueError(
                    "Mention de simulation absente."
                )


    # Sauvegarde sans écrasement

    with open(output_path, "xb") as file:

        file.write(pdf_bytes)


    # Mesures

    duration = (
        time.perf_counter() - start_time
    )

    final_ram = (
        process.memory_info().rss / 1024**2
    )

    return {

        "Rapport_ID": report_id,

        "Image": report["produit"]["image"],

        "Decision": report[
            "resultats"
        ]["decision_automatique"],

        "Statut": validation["statut"],

        "Nombre_pages": number_pages,

        "Taille_Kio": (
            output_path.stat().st_size / 1024
        ),

        "Temps_generation_s": duration,

        "Variation_RAM_Mio": final_ram - initial_ram,

        "Fichier": output_path.name,

        "Chemin": str(output_path),

        "Verification_structure": True
    }


def generate_correction_pdf(report):

    start_time = time.perf_counter()

    process = psutil.Process(
        os.getpid()
    )

    initial_ram = (
        process.memory_info().rss / 1024**2
    )

    report_id = report[
        "identification"
    ]["rapport_id"]

    validation = report["validation_humaine"]

    image_name = report["produit"]["image"]

    automatic_decision = report[
        "resultats"
    ]["decision_automatique"]

    corrected_decision = validation[
        "decision_finale"
    ]


    error_type = (

        "Faux négatif"

        if automatic_decision == "Conforme"

        else "Faux positif"
    )

    error_code = (

        "FN"

        if error_type == "Faux négatif"

        else "FP"
    )


    timestamp = datetime.now(

        timezone.utc

    ).strftime("%Y%m%d_%H%M%S_%f")


    file_name = (

        f"Correction_{error_code}_"

        f"{Path(image_name).stem}_"

        f"{report_id}_{timestamp}.pdf"
    )

    output_path = PDF_CORRECTIONS_DIR / file_name


    # Construction du document

    pdf_buffer = io.BytesIO()

    c = canvas.Canvas(

        pdf_buffer,

        pagesize=A4,

        pageCompression=1
    )

    c.setTitle(
        "Rapport de correction simulée"
    )

    c.setAuthor(
        "GenAI Quality Lab"
    )

    c.setSubject(
        "Correction d'une décision automatique"
    )


    draw_correction_pdf_page(
        c,
        report
    )

    c.save()

    pdf_bytes = pdf_buffer.getvalue()


    # ========================================================
    # Vérification du document
    # ========================================================

    with pymupdf.open(

        stream=pdf_bytes,

        filetype="pdf"

    ) as document:

        number_pages = len(document)

        extracted_text = document[0].get_text()

        required_elements = [

            report_id,

            image_name,

            automatic_decision,

            corrected_decision,

            error_type,

            validation["operateur"],

            validation["validation_id"],

            "SIMULATION EXPÉRIMENTALE",

            f"{report['resultats']['score_anomalie']:.6f}"
        ]

        missing_elements = [

            element

            for element in required_elements

            if element not in extracted_text
        ]

        if number_pages != 1:

            raise ValueError(
                "Nombre de pages incorrect."
            )

        if missing_elements:

            raise ValueError(
                f"Informations absentes : {missing_elements}"
            )

        if len(document[0].get_images()) == 0:

            raise ValueError(
                "Image du produit absente."
            )


    # Sauvegarde

    with open(output_path, "xb") as file:

        file.write(pdf_bytes)


    duration = (
        time.perf_counter() - start_time
    )

    final_ram = (
        process.memory_info().rss / 1024**2
    )


    return {

        "Rapport_ID": report_id,

        "Image": image_name,

        "Type_erreur": error_type,

        "Decision_initiale": automatic_decision,

        "Decision_corrigee": corrected_decision,

        "Nombre_pages": number_pages,

        "Taille_Kio": (
            output_path.stat().st_size / 1024
        ),

        "Temps_generation_s": duration,

        "Variation_RAM_Mio": final_ram - initial_ram,

        "Verification_structure": True,

        "Fichier": file_name,

        "Chemin": str(output_path)
    }


def normalize_pdf_text(text):

    text = unicodedata.normalize("NFC", text)

    text = text.replace("’", "'")

    text = text.replace("\u00a0", " ")

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def verify_saved_quality_pdf(pdf_path, report, report_type):

    pdf_path = Path(pdf_path)

    identification = report["identification"]

    results = report["resultats"]

    validation = report["validation_humaine"]

    expected_pages = (

        2 if report_type == "Rapport complet"

        else 1
    )

    expected_images = (

        6 if report_type == "Rapport complet"

        else 1
    )

    controls = {

        "Fichier_existant": False,

        "Taille_non_nulle": False,

        "Ouverture_PDF": False,

        "Nombre_pages": False,

        "Format_A4": False,

        "Identifiant_rapport": False,

        "Nom_image": False,

        "Score_anomalie": False,

        "Seuil_decision": False,

        "Ecart_au_seuil": False,

        "Decision_automatique": False,

        "Decision_finale": False,

        "Identifiant_operateur": False,

        "Mention_simulation": False,

        "Nombre_images": False,

        "Pagination": False
    }

    error_message = ""

    checksum = None

    actual_images = 0


    try:

        controls["Fichier_existant"] = (
            pdf_path.is_file()
        )

        if not controls["Fichier_existant"]:

            raise FileNotFoundError(pdf_path)

        controls["Taille_non_nulle"] = (
            pdf_path.stat().st_size > 0
        )

        checksum = hashlib.sha256(
            pdf_path.read_bytes()
        ).hexdigest()


        with pymupdf.open(pdf_path) as document:

            controls["Ouverture_PDF"] = (
                document.is_pdf
                and not document.needs_pass
            )

            controls["Nombre_pages"] = (
                len(document) == expected_pages
            )

            controls["Format_A4"] = all(

                abs(page.rect.width - A4[0]) < 1

                and abs(page.rect.height - A4[1]) < 1

                for page in document
            )


            # Extraction du texte

            pages_text = [

                normalize_pdf_text(page.get_text())

                for page in document
            ]

            text = " ".join(pages_text)


            controls["Identifiant_rapport"] = all(

                identification["rapport_id"] in page_text

                for page_text in pages_text
            )

            controls["Nom_image"] = (

                report["produit"]["image"]

                in pages_text[0]
            )

            controls["Score_anomalie"] = (

                f"{results['score_anomalie']:.6f}"

                in pages_text[0]
            )

            controls["Seuil_decision"] = (

                f"{results['seuil_decision']:.6f}"

                in pages_text[0]
            )

            controls["Ecart_au_seuil"] = (

                f"{results['ecart_au_seuil']:+.6f}"

                in pages_text[0]
            )


            # Vérification des décisions dans leurs zones

            first_page = document[0]

            if report_type == "Rapport complet":

                automatic_zone = pymupdf.Rect(

                    PDF_MARGIN + 195,

                    PAGE_HEIGHT - 668,

                    PAGE_WIDTH - PDF_MARGIN,

                    PAGE_HEIGHT - 498
                )

                final_zone = pymupdf.Rect(

                    PDF_MARGIN,

                    PAGE_HEIGHT - 236,

                    PAGE_WIDTH - PDF_MARGIN,

                    PAGE_HEIGHT - 125
                )

                automatic_text = normalize_pdf_text(

                    first_page.get_text(
                        clip=automatic_zone
                    )
                )

                final_text = normalize_pdf_text(

                    document[-1].get_text(
                        clip=final_zone
                    )
                )

            else:

                automatic_zone = pymupdf.Rect(

                    PDF_MARGIN,

                    PAGE_HEIGHT - 378,

                    PAGE_WIDTH / 2,

                    PAGE_HEIGHT - 300
                )

                final_zone = pymupdf.Rect(

                    PAGE_WIDTH / 2,

                    PAGE_HEIGHT - 378,

                    PAGE_WIDTH - PDF_MARGIN,

                    PAGE_HEIGHT - 300
                )

                automatic_text = normalize_pdf_text(

                    first_page.get_text(
                        clip=automatic_zone
                    )
                )

                final_text = normalize_pdf_text(

                    first_page.get_text(
                        clip=final_zone
                    )
                )


            controls["Decision_automatique"] = (

                results["decision_automatique"]

                in automatic_text
            )

            controls["Decision_finale"] = (

                validation["decision_finale"]

                in final_text
            )

            controls["Identifiant_operateur"] = (

                validation["operateur"] in text
            )

            controls["Mention_simulation"] = all(

                "SIMULATION EXPÉRIMENTALE" in page_text

                for page_text in pages_text
            )


            # Comptage des images affichées

            actual_images = sum(

                len(page.get_image_info())

                for page in document
            )

            controls["Nombre_images"] = (

                actual_images == expected_images
            )


            # Vérification de la pagination

            controls["Pagination"] = all(

                f"Page {i + 1} / {expected_pages}"

                in page_text

                for i, page_text in enumerate(pages_text)
            )


    except Exception as error:

        error_message = (

            f"{type(error).__name__} : {error}"
        )


    return {

        "Controles": controls,

        "SHA256": checksum,

        "Images_detectees": actual_images,

        "Erreur": error_message
    }
