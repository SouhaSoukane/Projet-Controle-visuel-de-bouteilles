def compute_validation_metrics(
    y_true,
    y_pred,
    scenario
):

    matrix = confusion_matrix(

        y_true,

        y_pred,

        labels=[0, 1]
    )

    tn, fp, fn, tp = matrix.ravel()

    metrics = {

        "Scenario": scenario,

        "Nombre_images": len(y_true),

        "Vrais_positifs": int(tp),

        "Vrais_negatifs": int(tn),

        "Faux_positifs": int(fp),

        "Faux_negatifs": int(fn),

        "Nombre_erreurs": int(fp + fn),

        "Accuracy": accuracy_score(
            y_true, y_pred
        ),

        "Precision": precision_score(
            y_true,
            y_pred,
            zero_division=0
        ),

        "Recall": recall_score(
            y_true,
            y_pred,
            zero_division=0
        ),

        "Specificite": (
            tn / (tn + fp)
            if tn + fp > 0 else np.nan
        ),

        "F1_score": f1_score(
            y_true,
            y_pred,
            zero_division=0
        )
    }

    return metrics, matrix
