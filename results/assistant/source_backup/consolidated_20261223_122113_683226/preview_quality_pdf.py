def preview_quality_pdf(

    pdf_path,

    category,

    zoom=1.5
):

    pdf_path = Path(pdf_path)

    if not pdf_path.is_file():

        raise FileNotFoundError(pdf_path)

    previews = []

    with pymupdf.open(pdf_path) as document:

        print("=" * 70)

        print(
            f"PRÉVISUALISATION — {category.upper()}"
        )

        print("=" * 70)

        print("\nFichier :", pdf_path.name)

        print("Nombre de pages :", len(document))

        for page_number, page in enumerate(

            document,

            start=1
        ):

            matrix = pymupdf.Matrix(
                zoom,
                zoom
            )

            pixmap = page.get_pixmap(

                matrix=matrix,

                alpha=False
            )

            image = PILImage.open(

                io.BytesIO(

                    pixmap.tobytes("png")
                )
            ).copy()

            # Sauvegarde de la prévisualisation

            preview_path = (

                PDF_PREVIEW_DIR

                / f"{pdf_path.stem}_page_{page_number}.png"
            )

            image.save(preview_path)

            previews.append(preview_path)

            print(f"\nPage {page_number}\n")

            display(image)

    return previews
