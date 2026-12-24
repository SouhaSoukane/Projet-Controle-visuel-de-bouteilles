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
