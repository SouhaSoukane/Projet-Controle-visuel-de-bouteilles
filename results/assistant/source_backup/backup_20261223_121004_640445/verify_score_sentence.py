def verify_score_sentence(sentence, score, threshold):

    sentence = remove_final_punctuation(sentence)

    score_expression = (
        r"le score(?: d'anomalie| obtenu)?"
    )

    threshold_expression = (
        r"(?:au|du) seuil(?: de décision| fixé)?"
    )

    if score < threshold:

        patterns = [

            rf"{score_expression} est inférieur au seuil"
            rf"(?: de décision| fixé)?",

            rf"{score_expression} reste inférieur au seuil"
            rf"(?: de décision| fixé)?",

            rf"{score_expression} (?:est|reste|se situe) "
            rf"en dessous du seuil(?: de décision| fixé)?"
        ]

    elif score > threshold:

        patterns = [

            rf"{score_expression} dépasse le seuil"
            rf"(?: de décision| fixé)?",

            rf"{score_expression} est supérieur au seuil"
            rf"(?: de décision| fixé)?",

            rf"{score_expression} atteint ou dépasse le seuil"
            rf"(?: de décision| fixé)?",

            rf"{score_expression} se situe au-dessus du seuil"
            rf"(?: de décision| fixé)?"
        ]

    else:

        patterns = [

            rf"{score_expression} atteint le seuil"
            rf"(?: de décision| fixé)?",

            rf"{score_expression} est égal au seuil"
            rf"(?: de décision| fixé)?",

            rf"{score_expression} atteint ou dépasse le seuil"
            rf"(?: de décision| fixé)?"
        ]

    return matches_allowed_pattern(
        sentence,
        patterns
    )
