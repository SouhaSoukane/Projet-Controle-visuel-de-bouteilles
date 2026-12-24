def verify_conclusion_sentence(sentence, prediction):

    sentence = remove_final_punctuation(sentence)

    if prediction == 0:

        decision_patterns = [

            r"le système classe la bouteille comme conforme",

            r"la bouteille est considérée comme conforme "
            r"par le système",

            r"la bouteille est classée comme conforme "
            r"par le système(?: automatique)?",

            r"le système considère la bouteille comme conforme"
        ]

        validation_patterns = [

            r" sous réserve d'une validation humaine",

            r", sous réserve de validation par un opérateur",

            r" et nécessite une validation humaine",

            r" et doit être validée par un opérateur",

            r" et recommande une validation humaine",

            r" et requiert une validation humaine"
        ]

        allowed_patterns = [

            decision + validation

            for decision in decision_patterns

            for validation in validation_patterns
        ]

    else:

        anomaly_patterns = [

            r"le système signale une anomalie potentielle",

            r"une anomalie potentielle est signalée",

            r"le système détecte une anomalie potentielle"
        ]

        action_patterns = [

            r" et nécessite une inspection complémentaire "
            r"ainsi qu'une validation humaine",

            r" qui nécessite une inspection complémentaire "
            r"et une validation humaine",

            r" et recommande une inspection complémentaire "
            r"avec validation humaine",

            r" et recommande une inspection complémentaire "
            r"ainsi qu'une validation humaine",

            r" et requiert une inspection complémentaire "
            r"et une validation humaine"
        ]

        allowed_patterns = [

            anomaly + action

            for anomaly in anomaly_patterns

            for action in action_patterns
        ]

    return matches_allowed_pattern(
        sentence,
        allowed_patterns
    )
