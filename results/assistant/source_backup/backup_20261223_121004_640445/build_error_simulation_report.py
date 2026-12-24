def build_error_simulation_report(row):

    report_id = "QC-SIM-" + uuid4().hex.upper()

    creation_date = datetime.now(
        timezone.utc
    ).isoformat()

    score = float(row["Score_anomalie"])

    threshold = float(row["Seuil"])

    prediction = int(row["Prediction"])

    # Vérification de la cohérence numérique

    if prediction != int(score >= threshold):

        raise ValueError(
            "Prédiction incompatible avec le seuil."
        )

    report = {

        "identification": {

            "rapport_id": report_id,

            "date_creation_utc": creation_date,

            "type_rapport":
                "Simulation de correction",

            "source_resultats":
                selected_results_file,

            "simulation": True
        },

        "produit": {

            "categorie": "Bouteille",

            "image": str(row["Image"]),

            "chemin": str(row["Chemin_image"])
        },

        "systeme_detection": {

            "modele": "ResNet18_kNN_Bottle",

            "extracteur": "ResNet18",

            "algorithme": "k-NN",

            "nombre_voisins": 5,

            "distance": "Euclidienne",

            "device": "cpu"
        },

        "resultats": {

            "score_anomalie": score,

            "seuil_decision": threshold,

            "ecart_au_seuil": score - threshold,

            "prediction": prediction,

            "decision_automatique":
                str(row["Decision_automatique"]),

            "alerte_anomalie": bool(prediction)
        },

        "validation_humaine": {

            "statut": "En attente",

            "decision_finale": None,

            "operateur": None,

            "commentaire": None,

            "date_validation": None
        },

        "tracabilite": {

            "statut_rapport": "Provisoire",

            "version_rapport": 1,

            "date_creation_utc": creation_date,

            "validation_obligatoire": True,

            "decision_modifiee": None,

            "historique": []
        }
    }

    return report
