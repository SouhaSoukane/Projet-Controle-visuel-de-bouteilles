def add_validation_test(
    test_id,
    description,
    category,
    report,
    operator,
    decision,
    comment,
    expected,
    simulation=True,
    expected_error=None
):

    human_validation_tests.append({

        "Test_ID": test_id,

        "Description": description,

        "Categorie_test": category,

        "Rapport": deepcopy(report),

        "Operateur": operator,

        "Decision": decision,

        "Commentaire": comment,

        "Simulation": simulation,

        "Acceptation_attendue": expected,

        "Erreur_attendue": expected_error
    })
