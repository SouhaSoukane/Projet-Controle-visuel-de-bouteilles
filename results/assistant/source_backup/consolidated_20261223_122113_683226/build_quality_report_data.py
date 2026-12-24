def build_quality_report_data(analysis_result):

    """
    Construit les données structurées d'un rapport
    à partir des résultats du détecteur.
    """

    # --------------------------------------------------------
    # 1. Vérification de la cohérence des résultats
    # --------------------------------------------------------

    score = float(
        analysis_result["score_anomalie"]
    )

    threshold = float(
        analysis_result["seuil"]
    )

    prediction = int(
        analysis_result["prediction"]
    )

    gap = score - threshold

    neighbors = analysis_result["voisins"]

    distances = [
        float(neighbor["distance"])
        for neighbor in neighbors
    ]

    if len(distances) != assistant_k:
        raise ValueError(
            "Nombre de voisins incorrect."
        )

    if not np.isfinite(
        [score, threshold, *distances]
    ).all():
        raise ValueError(
            "Valeurs numériques invalides."
        )

    if any(d < 0 for d in distances):
        raise ValueError(
            "Distance négative détectée."
        )

    if not np.isclose(
        threshold,
        assistant_threshold,
        atol=1e-6,
        rtol=0
    ):
        raise ValueError(
            "Seuil différent du seuil de référence."
        )

    if not np.isclose(
        score,
        np.mean(distances),
        atol=1e-5,
        rtol=1e-6
    ):
        raise ValueError(
            "Score incompatible avec les distances."
        )

    if prediction != int(score >= threshold):
        raise ValueError(
            "Décision incompatible avec le seuil."
        )

    expected_decision = detector_config[
        "classes"
    ][str(prediction)]

    if analysis_result["decision"] != expected_decision:
        raise ValueError(
            "Libellé de décision incohérent."
        )

    # --------------------------------------------------------
    # 2. Identifiant unique du rapport
    # --------------------------------------------------------

    report_id = (
        "QC-" + uuid.uuid4().hex.upper()
    )

    # --------------------------------------------------------
    # 3. Construction du rapport
    # --------------------------------------------------------

    report_data = {

        "identification": {

            "rapport_id": report_id,

            "date_analyse_utc":
                analysis_result["date_analyse_utc"],

            "type_rapport":
                "Contrôle qualité industriel"
        },

        "produit": {

            "categorie":
                analysis_result["produit"],

            "image":
                analysis_result["image"],

            "dimensions_originales":
                analysis_result["dimensions_originales"]
        },

        "systeme_detection": {

            "modele":
                analysis_result["modele"],

            "extracteur": "ResNet18",

            "algorithme": "k-NN",

            "distance": "Euclidienne",

            "nombre_voisins": len(neighbors),

            "nombre_references":
                analysis_result["nombre_references"],

            "resolution_entree":
                analysis_result["dimensions_entree"],

            "device":
                analysis_result["device"]
        },

        "resultats": {

            "score_anomalie": score,

            "seuil_decision": threshold,

            "ecart_au_seuil": gap,

            "prediction": prediction,

            "decision_automatique":
                expected_decision,

            "alerte_anomalie":
                bool(prediction == 1),

            "temps_analyse_s":
                analysis_result["temps_analyse_s"]
        },

        "justifications": {

            "methode_calcul":
                "Moyenne des distances aux cinq voisins",

            "distance_minimale": min(distances),

            "distance_maximale": max(distances),

            "distance_moyenne": float(
                np.mean(distances)
            ),

            "references": [
                {
                    "rang": neighbor["rang"],
                    "reference_id": neighbor["reference_id"],
                    "image": neighbor["image"],
                    "distance": neighbor["distance"]
                }
                for neighbor in neighbors
            ]
        },

        "limites": {

            "categorie_defaut_identifiee": False,

            "localisation_defaut_disponible": False,

            "probabilite_confiance_disponible": False
        },

        "validation_humaine": {

            "statut": "En attente",

            "decision_finale": None,

            "operateur": None,

            "commentaire": None,

            "date_validation": None
        }
    }

    return report_data