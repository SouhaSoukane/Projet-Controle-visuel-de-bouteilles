import sys
import json
import time
import os
import psutil

from pathlib import Path

project_root = Path(sys.argv[1])

sys.path.insert(
    0,
    str(project_root / "src")
)

process = psutil.Process(
    os.getpid()
)

ram_before = (
    process.memory_info().rss / 1024**2
)

start = time.perf_counter()

from quality_assistant import llm_runtime

elapsed = time.perf_counter() - start

ram_after = (
    process.memory_info().rss / 1024**2
)

info = llm_runtime.get_llm_info()

print("=" * 70)
print("TEST DU CHARGEMENT DIFFÉRÉ DE QWEN")
print("=" * 70)

print(
    json.dumps(
        info,
        indent=4,
        ensure_ascii=False
    )
)

checks = {

    "Module importé":
        llm_runtime is not None,

    "Modèle disponible sur disque":
        info["fichier_disponible"],

    "Qwen non chargé":
        not llm_runtime.is_llm_loaded(),

    "Bibliothèque llama_cpp non importée":
        "llama_cpp" not in sys.modules,

    "Modèle attendu":
        info["modele"]
        == "Qwen2.5-1.5B-Instruct",

    "Quantification Q4_K_M":
        info["quantification"] == "Q4_K_M",

    "Exécution CPU":
        info["device"] == "cpu",

    "Deux threads":
        info["threads"] == 2,

    "Contexte de 4096 tokens":
        info["contexte"] == 4096,

    "Aucun temps de chargement enregistré":
        info["temps_chargement_s"] is None,

    "Interface de génération disponible":
        callable(
            llm_runtime.llm.create_chat_completion
        )
}

print("\n=== Contrôles ===\n")

for name, value in checks.items():

    status = (
        "Réussi" if value else "Échoué"
    )

    print(f"{name:<52} {status}")

total = len(checks)

success = sum(checks.values())

print("\n=== Bilan ===\n")

print("Nombre de contrôles :", total)

print("Contrôles réussis :", success)

print("Contrôles échoués :", total - success)

print(
    f"Taux de réussite : "
    f"{100 * success / total:.2f} %"
)

print(
    f"\nTemps d'importation : "
    f"{elapsed:.6f} s"
)

print(
    f"Variation RAM : "
    f"{ram_after - ram_before:.4f} Mio"
)

print("Nouvelle génération réalisée : Non")

metrics_dir = (
    project_root
    / "results"
    / "assistant"
    / "metrics"
)

with (
    metrics_dir /
    "llm_lazy_loading_test.json"
).open(
    "w",
    encoding="utf-8"
) as file:

    json.dump(

        {
            "controles": checks,
            "temps_importation_s": elapsed,
            "variation_ram_mio": ram_after - ram_before
        },

        file,

        indent=4,

        ensure_ascii=False
    )

if success != total:

    sys.exit(1)

print("\nChargement différé validé.")
