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
