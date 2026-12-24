"""Détection des anomalies sur les bouteilles industrielles."""

import json
import math
import time
import uuid
import threading

from pathlib import Path
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
import torch

import matplotlib.pyplot as plt

from PIL import Image, UnidentifiedImageError

from torchvision import transforms
from torchvision.transforms import InterpolationMode

from sklearn.utils.validation import check_is_fitted

from .config import (

    PROJECT_ROOT,

    DETECTOR_DIR,

    ASSISTANT_FIGURES_DIR,

    DETECTION_CONFIG,

    PREPROCESSING_CONFIG,

    assistant_k,

    assistant_threshold,

    DEVICE
)

# ============================================================
# Variables internes du détecteur
# ============================================================

assistant_extractor = None
assistant_knn = None
assistant_references = None
assistant_transform = None
assistant_reference_features = None
detector_config = None

_detector_loaded = False

_detector_lock = threading.Lock()

# ============================================================
# Reconstruction du prétraitement
# ============================================================

def build_preprocessing(config):

    preprocessing = config["preprocessing"]

    if preprocessing["color_mode"] != "RGB":

        raise ValueError(
            "Mode de couleur incorrect."
        )

    if preprocessing["interpolation"] != "bilinear":

        raise ValueError(
            "Interpolation incorrecte."
        )

    if preprocessing["image_size"] != [224, 224]:

        raise ValueError(
            "Résolution d'entrée incorrecte."
        )

    if preprocessing["channels"] != 3:

        raise ValueError(
            "Nombre de canaux incorrect."
        )

    for key in ["mean", "std"]:

        if not np.allclose(
            preprocessing[key],
            PREPROCESSING_CONFIG[key],
            atol=1e-8,
            rtol=0
        ):

            raise ValueError(
                f"Normalisation incohérente : {key}"
            )

    if preprocessing["antialias"] != PREPROCESSING_CONFIG["antialias"]:

        raise ValueError(
            "Paramètre antialias incohérent."
        )

    return transforms.Compose([

        transforms.Resize(

            tuple(preprocessing["image_size"]),

            interpolation=InterpolationMode.BILINEAR,

            antialias=preprocessing["antialias"]
        ),

        transforms.ToTensor(),

        transforms.Normalize(

            mean=preprocessing["mean"],

            std=preprocessing["std"]
        )
    ])


# ============================================================
# Chargement des références
# ============================================================

def load_references():

    references = pd.read_csv(
        DETECTOR_DIR / "reference_paths.csv"
    )

    required_columns = {

        "reference_id",

        "path",

        "category"
    }

    if not required_columns.issubset(
        references.columns
    ):

        raise ValueError(
            "Colonnes des références manquantes."
        )

    if len(references) != DETECTION_CONFIG[
        "nombre_references"
    ]:

        raise ValueError(
            "Nombre de références incorrect."
        )

    if references["path"].isna().any():

        raise ValueError(
            "Chemin de référence manquant."
        )

    if references["path"].duplicated().any():

        raise ValueError(
            "Chemins de référence dupliqués."
        )

    if not references["category"].eq("good").all():

        raise ValueError(
            "Référence non conforme détectée."
        )

    if not np.array_equal(
        references["reference_id"].to_numpy(),
        np.arange(len(references))
    ):

        raise ValueError(
            "Ordre des références incohérent."
        )

    references["absolute_path"] = references[
        "path"
    ].apply(

        lambda path: str(
            PROJECT_ROOT / path
        )
    )

    references["exists"] = references[
        "absolute_path"
    ].apply(

        lambda path: Path(path).is_file()
    )

    missing_count = int(
        (~references["exists"]).sum()
    )

    if missing_count:

        raise FileNotFoundError(
            f"{missing_count} références introuvables."
        )

    return references


# ============================================================
# Chargement du détecteur
# ============================================================

def initialize_detector():

    global assistant_extractor
    global assistant_knn
    global assistant_references
    global assistant_transform
    global assistant_reference_features
    global detector_config
    global _detector_loaded

    with _detector_lock:

        if _detector_loaded:

            return get_detector_info()

        start = time.perf_counter()

        # Configuration originale

        with (
            DETECTOR_DIR / "detector_config.json"
        ).open(
            "r",
            encoding="utf-8"
        ) as file:

            config = json.load(file)

        if config["n_neighbors"] != assistant_k:

            raise ValueError(
                "Nombre de voisins incohérent."
            )

        if not math.isclose(

            config["threshold"],

            assistant_threshold,

            rel_tol=0,

            abs_tol=1e-6
        ):

            raise ValueError(
                "Seuil de décision incohérent."
            )

        if config["metric"] != "euclidean":

            raise ValueError(
                "Distance incorrecte."
            )

        if config["score_method"] != "mean_neighbor_distance":

            raise ValueError(
                "Méthode de calcul du score incorrecte."
            )

        if config["classes"] != {
            "0": "Conforme",
            "1": "Défectueux"
        }:

            raise ValueError(
                "Classes du détecteur incohérentes."
            )

        # Extracteur ResNet18

        extractor = torch.jit.load(

            str(
                DETECTOR_DIR /
                "resnet18_extractor.pt"
            ),

            map_location=DEVICE
        )

        extractor.eval()

        # Détecteur k-NN

        knn = joblib.load(
            DETECTOR_DIR / "knn_detector.joblib"
        )

        check_is_fitted(knn)

        if knn.n_neighbors != assistant_k:

            raise ValueError(
                "Nombre de voisins du k-NN incorrect."
            )

        if knn.effective_metric_ != "euclidean":

            raise ValueError(
                "Métrique du k-NN incorrecte."
            )

        # Caractéristiques de référence

        features = np.load(

            DETECTOR_DIR / "reference_features.npy",

            allow_pickle=False
        )

        if features.shape != (167, 512):

            raise ValueError(
                "Dimensions des références incorrectes."
            )

        if not np.isfinite(features).all():

            raise ValueError(
                "Caractéristiques non finies."
            )

        if knn._fit_X.shape != features.shape:

            raise ValueError(
                "Dimensions internes du k-NN incohérentes."
            )

        if not np.allclose(

            knn._fit_X,

            features,

            atol=1e-6,

            rtol=0
        ):

            raise ValueError(
                "Caractéristiques du k-NN incohérentes."
            )

        # Références et prétraitement

        references = load_references()

        preprocessing = build_preprocessing(
            config
        )

        # Test de l'extracteur

        dummy_input = torch.zeros(
            1, 3, 224, 224,
            device=DEVICE
        )

        with torch.inference_mode():

            output = extractor(
                dummy_input
            ).flatten(1)

        if tuple(output.shape) != (1, 512):

            raise ValueError(
                "Sortie ResNet18 incorrecte."
            )

        if not torch.isfinite(output).all():

            raise ValueError(
                "Sortie ResNet18 non finie."
            )

        # Affectation après validation complète

        assistant_extractor = extractor

        assistant_knn = knn

        assistant_references = references

        assistant_transform = preprocessing

        assistant_reference_features = features

        detector_config = config

        _detector_loaded = True

        info = get_detector_info()

        info["temps_chargement_s"] = (
            time.perf_counter() - start
        )

        return info


# ============================================================
# Informations du détecteur
# ============================================================

def get_detector_info():

    if not _detector_loaded:

        return {
            "charge": False
        }

    return {

        "charge": True,

        "modele": detector_config["model_name"],

        "device": str(DEVICE),

        "mode_entrainement": (
            assistant_extractor.training
        ),

        "nombre_references": len(
            assistant_references
        ),

        "dimensions": list(
            assistant_reference_features.shape
        ),

        "nombre_voisins": assistant_k,

        "distance": assistant_knn.effective_metric_,

        "seuil": assistant_threshold,

        "references_disponibles": int(
            assistant_references["exists"].sum()
        )
    }


# ============================================================
# Vérification de l'initialisation
# ============================================================

def detector_is_loaded():

    return _detector_loaded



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


def visualize_product_analysis(
    image_path,
    result,
    save_name=None
):

    fig, axes = plt.subplots(
        2, 3,
        figsize=(14, 9)
    )

    axes = axes.flatten()

    decision_color = (
        "#2E7D32"
        if result["prediction"] == 0
        else "#C62828"
    )

    # Image analysée

    with Image.open(image_path) as img:

        original = img.convert("RGB")

    axes[0].imshow(original)

    axes[0].set_title(
        f"Produit analysé — {result['decision']}\n"
        f"Score = {result['score_anomalie']:.4f}",
        fontsize=12,
        fontweight="bold",
        color=decision_color
    )

    axes[0].axis("off")

    # Affichage des cinq voisins

    for i, neighbor in enumerate(
        result["voisins"],
        start=1
    ):

        neighbor_path = (
            PROJECT_ROOT / neighbor["chemin"]
        )

        with Image.open(neighbor_path) as img:

            neighbor_image = img.convert("RGB")

        axes[i].imshow(neighbor_image)

        axes[i].set_title(
            f"Voisin {neighbor['rang']} — "
            f"{neighbor['image']}\n"
            f"Distance = {neighbor['distance']:.4f}",
            fontsize=11
        )

        axes[i].axis("off")

    # Titre général

    fig.suptitle(
        "Analyse automatique du produit et "
        "références conformes",
        fontsize=17,
        fontweight="bold"
    )

    # Informations complémentaires

    fig.text(
        0.5,
        0.025,

        f"Score = {result['score_anomalie']:.4f}"
        f"  |  Seuil = {result['seuil']:.4f}"
        f"  |  Écart = {result['ecart_au_seuil']:+.4f}"
        f"  |  Validation humaine en attente",

        ha="center",
        fontsize=12,
        color=decision_color
    )

    plt.tight_layout(
        rect=[0, 0.06, 1, 0.93]
    )

    if save_name:

        plt.savefig(
            ASSISTANT_FIGURES_DIR / save_name,
            dpi=300,
            bbox_inches="tight"
        )

    plt.show()
    plt.close(fig)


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


# ============================================================
# Interface publique du détecteur
# ============================================================

def analyze_image(image_input):

    initialize_detector()

    return analyze_product_image(
        image_input
    )


def create_detection_report(image_input):

    result = analyze_image(image_input)

    return build_quality_report_data(
        result
    )
