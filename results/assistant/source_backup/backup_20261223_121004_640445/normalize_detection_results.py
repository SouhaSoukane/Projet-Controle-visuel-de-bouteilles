def normalize_detection_results(df):

    result = (
        df[comparison_columns]
        .sort_values(["Defaut", "Image"])
        .reset_index(drop=True)
        .copy()
    )

    result["Score_anomalie"] = pd.to_numeric(
        result["Score_anomalie"]
    )

    return result
