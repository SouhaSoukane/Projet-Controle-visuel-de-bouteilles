

import sys
import json
import math
import time
import os

import numpy as np
import psutil

from pathlib import Path

project_root = Path(sys.argv[1])

sys.path.insert(
    0,
    str(project_root / "src")
)

from quality_assistant import detector

process = psutil.Process(os.getpid())

checks = {}

results = []

def check(name, condition):

    checks[name] = bool(condition)

    status = (
        "Réussi"
        if condition
        else "Échoué"
    )

    print(f"{name:<56} {status}")


print("=" * 75)
print("TEST INDÉPENDANT DU DÉTECTEUR")
print("=" * 75)

# ============================================================
# 1. Chargement
# ============================================================

check(
    "Détecteur initialement non chargé",
    not detector.detector_is_loaded()
)

ram_before = (
    process.memory_info().rss / 1024**2
)

start = time.perf_counter()

info = detector.initialize_detector()

loading_time = time.perf_counter() - start

ram_after = (
    process.memory_info().rss / 1024**2
)

print("\n=== Informations du détecteur ===\n")

print(
    json.dumps(
        info,
        indent=4,
        ensure_ascii=False
    )
)

print("\n=== Vérification du chargement ===\n")

check(
    "Détecteur chargé",
    info["charge"]
)

check(
    "Exécution sur CPU",
    info["device"] == "cpu"
)

check(
    "Mode évaluation",
    not info["mode_entrainement"]
)

check(
    "167 références",
    info["nombre_references"] == 167
)

check(
    "167 références accessibles",
    info["references_disponibles"] == 167
)

check(
    "Dimensions 167 x 512",
    info["dimensions"] == [167, 512]
)

check(
    "Nombre de voisins",
    info["nombre_voisins"] == 5
)

check(
    "Distance euclidienne",
    info["distance"] == "euclidean"
)

check(
    "Seuil de décision",
    math.isclose(
        info["seuil"],
        5.1258111000061035,
        abs_tol=1e-6,
        rel_tol=0
    )
)

# ============================================================
# 2. Vérification du chargement unique
# ============================================================

extractor_id = id(
    detector.assistant_extractor
)

knn_id = id(
    detector.assistant_knn
)

detector.initialize_detector()

check(
    "Extracteur conservé en mémoire",
    id(detector.assistant_extractor) == extractor_id
)

check(
    "Détecteur k-NN conservé en mémoire",
    id(detector.assistant_knn) == knn_id
)

# ============================================================
# 3. Exemples de référence
# ============================================================

test_cases = [

    {
        "image": "067.png",

        "path": (
            project_root
            / "data/bottle/train/good/067.png"
        ),

        "score": 3.6389528274536134,

        "prediction": 0,

        "decision": "Conforme",

        "voisins": [
            "138.png",
            "079.png",
            "111.png",
            "002.png",
            "139.png"
        ],

        "reference_ids": [
            80, 124, 18, 137, 82
        ]
    },

    {
        "image": "015.png",

        "path": (
            project_root
            / "data/bottle/test/contamination/015.png"
        ),

        "score": 9.444367980957031,

        "prediction": 1,

        "decision": "Défectueux",

        "voisins": [
            "036.png",
            "114.png",
            "032.png",
            "152.png",
            "122.png"
        ],

        "reference_ids": [
            23, 162, 64, 108, 150
        ]
    }
]

# ============================================================
# 4. Reproduction des résultats
# ============================================================

for case in test_cases:

    name = case["image"]

    print("\n" + "=" * 75)

    print("ANALYSE DE L'IMAGE", name)

    print("=" * 75)

    result = detector.analyze_image(
        case["path"]
    )

    score = result["score_anomalie"]

    difference = abs(
        score - case["score"]
    )

    neighbors = [

        item["image"]

        for item in result["voisins"]
    ]

    neighbor_ids = [

        item["reference_id"]

        for item in result["voisins"]
    ]

    print(f"\nScore attendu : {case['score']:.9f}")

    print(f"Score obtenu : {score:.9f}")

    print(f"Différence absolue : {difference:.9f}")

    print("Décision :", result["decision"])

    print("Voisins :", neighbors)

    print(
        f"Temps : {result['temps_analyse_s']:.4f} s"
    )

    print("\n=== Contrôles ===\n")

    check(
        f"{name} - Score à 1e-6",
        difference <= 1e-6
    )

    check(
        f"{name} - Prédiction",
        result["prediction"] == case["prediction"]
    )

    check(
        f"{name} - Décision",
        result["decision"] == case["decision"]
    )

    check(
        f"{name} - Nombre de voisins",
        len(result["voisins"]) == 5
    )

    check(
        f"{name} - Identité et ordre des voisins",
        neighbors == case["voisins"]
    )

    check(
        f"{name} - Identifiants des voisins",
        neighbor_ids == case["reference_ids"]
    )

    mean_distance = float(

        np.mean([

            neighbor["distance"]

            for neighbor in result["voisins"]
        ])
    )

    check(
        f"{name} - Moyenne des distances",
        math.isclose(
            score,
            mean_distance,
            abs_tol=1e-6,
            rel_tol=0
        )
    )

    check(
        f"{name} - Validation en attente",
        result["validation_humaine"] == "En attente"
    )

    # Construction du rapport structuré

    report = detector.build_quality_report_data(
        result
    )

    check(
        f"{name} - Rapport structuré",
        isinstance(report, dict)
    )

    check(
        f"{name} - Décision du rapport",
        report["resultats"]["decision_automatique"]
        == case["decision"]
    )

    check(
        f"{name} - Score du rapport",
        math.isclose(
            report["resultats"]["score_anomalie"],
            score,
            abs_tol=1e-6,
            rel_tol=0
        )
    )

    check(
        f"{name} - Identifiant du rapport",
        report["identification"]["rapport_id"]
        .startswith("QC-")
    )

    results.append({

        "image": name,

        "score_attendu": case["score"],

        "score_obtenu": score,

        "difference_absolue": difference,

        "decision": result["decision"],

        "voisins_identiques":
            neighbors == case["voisins"],

        "temps_analyse_s":
            result["temps_analyse_s"]
    })

# ============================================================
# 5. Gestion des entrées invalides
# ============================================================

print("\n" + "=" * 75)
print("GESTION DES ENTRÉES INVALIDES")
print("=" * 75)

invalid_cases = [

    (
        "Image absente",
        None,
        ValueError
    ),

    (
        "Tableau vide",
        np.array([], dtype=np.uint8),
        ValueError
    ),

    (
        "Type numérique incorrect",
        np.zeros(
            (224, 224, 3),
            dtype=np.float32
        ),
        ValueError
    ),

    (
        "Nombre de canaux incorrect",
        np.zeros(
            (224, 224, 2),
            dtype=np.uint8
        ),
        ValueError
    ),

    (
        "Fichier inexistant",
        project_root / "image_inexistante_qc.png",
        FileNotFoundError
    ),

    (
        "Objet non pris en charge",
        12345,
        TypeError
    )
]

for name, value, expected_error in invalid_cases:

    try:

        detector.analyze_image(value)

        check(name, False)

    except expected_error:

        check(name, True)

    except Exception as error:

        check(name, False)

        print(
            "Erreur inattendue :",
            repr(error)
        )

# ============================================================
# 6. Vérification de l'indépendance du LLM
# ============================================================

check(
    "Qwen non chargé",
    "llama_cpp" not in sys.modules
)

# ============================================================
# 7. Synthèse
# ============================================================

total = len(checks)

success = sum(checks.values())

failed = total - success

print("\n" + "=" * 75)
print("BILAN DU TEST DE RESTAURATION")
print("=" * 75)

print("\nNombre de contrôles :", total)

print("Contrôles réussis :", success)

print("Contrôles échoués :", failed)

print(
    f"Taux de réussite : "
    f"{100 * success / total:.2f} %"
)

print(
    f"\nTemps de chargement : "
    f"{loading_time:.4f} s"
)

print(
    f"RAM avant chargement : "
    f"{ram_before:.3f} Mio"
)

print(
    f"RAM après chargement : "
    f"{ram_after:.3f} Mio"
)

print(
    f"Variation RAM : "
    f"{ram_after - ram_before:.3f} Mio"
)

print(
    f"Temps moyen d'analyse : "
    f"{np.mean([r['temps_analyse_s'] for r in results]):.4f} s"
)

# ============================================================
# 8. Sauvegarde des résultats
# ============================================================

metrics_dir = (
    project_root
    / "results"
    / "assistant"
    / "metrics"
)

metrics_dir.mkdir(
    parents=True,
    exist_ok=True
)

output_data = {

    "nombre_controles": total,

    "controles_reussis": success,

    "controles_echoues": failed,

    "taux_reussite": 100 * success / total,

    "temps_chargement_s": loading_time,

    "ram_avant_mio": ram_before,

    "ram_apres_mio": ram_after,

    "controles": checks,

    "resultats": results
}

with (
    metrics_dir /
    "detector_independent_test.json"
).open(
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        output_data,
        file,
        ensure_ascii=False,
        indent=4
    )

if failed:

    print("\nContrôles échoués :")

    for name, status in checks.items():

        if not status:

            print("-", name)

    sys.exit(1)

print("\nRestauration du détecteur validée.")
