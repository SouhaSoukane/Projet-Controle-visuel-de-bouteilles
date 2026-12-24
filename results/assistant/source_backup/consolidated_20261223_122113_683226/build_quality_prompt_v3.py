def build_quality_prompt_v3(report_data):

    # Vérification du rapport structuré

    verified_report = apply_quality_rules(report_data)

    results = verified_report["resultats"]

    rules = verified_report["moteur_regles"]

    # Instructions générales

    system_prompt = """
Tu es un assistant de contrôle qualité industriel.

Rédige exactement deux phrases courtes en français.

Explique la relation entre le score et le seuil, puis présente
la conclusion automatique et la validation humaine nécessaire.

Respecte les exemples fournis.

Aucun titre, aucune liste, aucun chiffre.

Ne précise jamais la nature, la localisation ou la gravité
d'un défaut.

Une anomalie détectée reste potentielle.
""".strip()

    # Premier exemple fictif

    example_user_1 = """
Produit : pièce métallique.
Score inférieur au seuil.
Décision automatique : conforme.
Action : validation par un opérateur.
""".strip()

    example_assistant_1 = """
Le score d'anomalie est inférieur au seuil de décision.
La pièce métallique est considérée comme conforme par
le système et nécessite une validation humaine.
""".strip().replace("\n", " ")

    # Deuxième exemple fictif

    example_user_2 = """
Produit : composant mécanique.
Score supérieur au seuil.
Décision automatique : défectueux.
Action : inspection complémentaire.
""".strip()

    example_assistant_2 = """
Le score d'anomalie dépasse le seuil de décision.
Le système signale une anomalie potentielle sur le composant
mécanique et recommande une inspection complémentaire
ainsi qu'une validation humaine.
""".strip().replace("\n", " ")

    # Véritable produit à analyser

    user_prompt = f"""
Produit : bouteille.
{rules["interpretation"]}
Décision automatique : {results["decision_automatique"]}.
Action : {rules["action_recommandee"]}.
Validation humaine obligatoire.
""".strip()

    # Construction du contexte conversationnel

    messages = [

        {
            "role": "system",
            "content": system_prompt
        },

        {
            "role": "user",
            "content": example_user_1
        },

        {
            "role": "assistant",
            "content": example_assistant_1
        },

        {
            "role": "user",
            "content": example_user_2
        },

        {
            "role": "assistant",
            "content": example_assistant_2
        },

        {
            "role": "user",
            "content": user_prompt
        }
    ]

    return messages