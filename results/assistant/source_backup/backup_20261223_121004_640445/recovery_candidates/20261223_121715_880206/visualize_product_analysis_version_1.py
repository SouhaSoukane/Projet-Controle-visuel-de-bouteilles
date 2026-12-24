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