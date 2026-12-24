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
