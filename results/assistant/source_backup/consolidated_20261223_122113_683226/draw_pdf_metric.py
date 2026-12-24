def draw_pdf_metric(
    ax,
    values,
    title,
    ylabel,
    suffix,
    decimals=2
):

    bars = ax.bar(

        labels,

        values,

        color=colors_pdf,

        width=0.55
    )

    for bar, value in zip(bars, values):

        ax.annotate(

            f"{value:.{decimals}f} {suffix}",

            xy=(
                bar.get_x() + bar.get_width() / 2,
                value
            ),

            xytext=(0, 6),

            textcoords="offset points",

            ha="center",

            fontsize=11,

            fontweight="bold"
        )

    ax.set_title(
        title,
        fontsize=13,
        fontweight="bold"
    )

    ax.set_ylabel(ylabel)

    ax.set_ylim(
        0,
        max(values) * 1.25
    )

    ax.grid(
        axis="y",
        alpha=0.25
    )

    ax.set_axisbelow(True)
