def get_detection_image_path(row):

    if "Chemin" in row.index and pd.notna(row["Chemin"]):

        candidate = Path(str(row["Chemin"]))

        if not candidate.is_absolute():

            candidate = PROJECT_ROOT / candidate

        if candidate.exists():

            return candidate

    return (

        PROJECT_ROOT

        / "data"

        / "bottle"

        / "test"

        / str(row["Defaut"])

        / str(row["Image"])
    )
