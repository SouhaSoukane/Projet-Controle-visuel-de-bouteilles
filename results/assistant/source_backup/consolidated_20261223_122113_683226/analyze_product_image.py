def analyze_product_image(image_input):

    """
    Analyse une image de bouteille avec ResNet18 + k-NN.

    Entrées acceptées :
        - Chemin vers une image
        - Objet PIL.Image
        - Tableau NumPy uint8

    Retour :
        Dictionnaire contenant les résultats mesurés.
    """

    start_time = time.perf_counter()

    # --------------------------------------------------------
    # 1. Vérification et chargement de l'image
    # --------------------------------------------------------

    if image_input is None:
        raise ValueError("Aucune image fournie.")

    if isinstance(image_input, (str, Path)):

        image_path = Path(image_input)

        if not image_path.is_file():
            raise FileNotFoundError(
                f"Image introuvable : {image_path}"
            )

        try:
            with Image.open(image_path) as img:
                image = img.convert("RGB")

        except (UnidentifiedImageError, OSError) as exc:
            raise ValueError(
                "Le fichier ne contient pas une image valide."
            ) from exc

        image_name = image_path.name

    elif isinstance(image_input, Image.Image):

        image_name = Path(
            getattr(image_input, "filename", "")
            or "image_utilisateur.png"
        ).name

        image = image_input.convert("RGB")

    elif isinstance(image_input, np.ndarray):

        if image_input.dtype != np.uint8:
            raise ValueError(
                "L'image NumPy doit être au format uint8."
            )

        if image_input.size == 0:
            raise ValueError("L'image NumPy est vide.")

        if not (
            image_input.ndim == 2
            or (
                image_input.ndim == 3
                and image_input.shape[2] in (3, 4)
            )
        ):
            raise ValueError(
                "Dimensions de l'image non prises en charge."
            )

        image = Image.fromarray(
            image_input
        ).convert("RGB")

        image_name = "image_utilisateur.png"

    else:
        raise TypeError(
            "Format non pris en charge."
        )

    original_width, original_height = image.size

    # --------------------------------------------------------
    # 2. Prétraitement
    # --------------------------------------------------------

    image_tensor = (
        assistant_transform(image)
        .unsqueeze(0)
        .to(DEVICE)
    )

    if not torch.isfinite(image_tensor).all():
        raise ValueError(
            "Valeurs invalides après prétraitement."
        )

    # --------------------------------------------------------
    # 3. Extraction des caractéristiques
    # --------------------------------------------------------

    with torch.inference_mode():

        image_features = (
            assistant_extractor(image_tensor)
            .flatten(1)
            .cpu()
            .numpy()
        )

    if image_features.shape != (1, 512):
        raise ValueError(
            "Dimensions des caractéristiques incorrectes."
        )

    if not np.isfinite(image_features).all():
        raise ValueError(
            "Caractéristiques invalides."
        )

    # --------------------------------------------------------
    # 4. Recherche des plus proches voisins
    # --------------------------------------------------------

    distances, indices = assistant_knn.kneighbors(
        image_features,
        n_neighbors=assistant_k
    )

    # --------------------------------------------------------
    # 5. Calcul du score et de la prédiction
    # --------------------------------------------------------

    anomaly_score = float(
        distances[0].mean()
    )

    threshold = float(assistant_threshold)

    threshold_gap = anomaly_score - threshold

    prediction = int(
        anomaly_score >= threshold
    )

    decision = detector_config["classes"][
        str(prediction)
    ]

    # --------------------------------------------------------
    # 6. Informations sur les voisins
    # --------------------------------------------------------

    neighbors = []

    for rank, (idx, distance) in enumerate(
        zip(indices[0], distances[0]),
        start=1
    ):

        reference = assistant_references.iloc[
            int(idx)
        ]

        neighbors.append({

            "rang": rank,

            "reference_id": int(idx),

            "image": Path(
                reference["path"]
            ).name,

            "chemin": str(
                reference["path"]
            ),

            "distance": float(distance),

            "categorie": str(
                reference["category"]
            )
        })

    # --------------------------------------------------------
    # 7. Temps d'analyse
    # --------------------------------------------------------

    analysis_time = (
        time.perf_counter() - start_time
    )

    # --------------------------------------------------------
    # 8. Résultat structuré
    # --------------------------------------------------------

    result = {

        "image": image_name,

        "produit": "Bouteille",

        "date_analyse_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "modele": detector_config["model_name"],

        "device": str(DEVICE),

        "dimensions_originales": [
            original_width,
            original_height
        ],

        "dimensions_entree": (
            detector_config["preprocessing"]["image_size"]
        ),

        "nombre_references": int(
            len(assistant_references)
        ),

        "nombre_voisins": int(assistant_k),

        "score_anomalie": anomaly_score,

        "seuil": threshold,

        "ecart_au_seuil": threshold_gap,

        "prediction": prediction,

        "decision": decision,

        "voisins": neighbors,

        "temps_analyse_s": analysis_time,

        "validation_humaine": "En attente"
    }

    return result