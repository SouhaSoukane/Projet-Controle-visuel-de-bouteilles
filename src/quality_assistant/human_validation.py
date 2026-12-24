"""Validation humaine des rapports de contrôle qualité."""

import uuid

from uuid import uuid4
from copy import deepcopy
from datetime import datetime, timezone

from .config import ALLOWED_DECISIONS


def validate_quality_report(
    report,
    operator_id,
    final_decision,
    comment="",
    simulation=False
):

    # Conservation du rapport original

    validated_report = deepcopy(report)

    # --------------------------------------------------------
    # 1. Vérification du statut
    # --------------------------------------------------------

    if (
        validated_report["validation_humaine"]["statut"]
        != "En attente"
    ):

        raise ValueError(
            "Ce rapport a déjà été traité."
        )

    if (
        validated_report["tracabilite"]["statut_rapport"]
        != "Provisoire"
    ):

        raise ValueError(
            "Le rapport doit être provisoire."
        )

    # --------------------------------------------------------
    # 2. Vérification de l'opérateur
    # --------------------------------------------------------

    if not isinstance(operator_id, str):

        raise ValueError(
            "Identifiant opérateur invalide."
        )

    operator_id = operator_id.strip()

    if not operator_id:

        raise ValueError(
            "L'identifiant de l'opérateur est obligatoire."
        )

    # --------------------------------------------------------
    # 3. Vérification de la décision
    # --------------------------------------------------------

    if (
        not isinstance(final_decision, str)
        or final_decision not in ALLOWED_DECISIONS
    ):

        raise ValueError(
            "La décision doit être Conforme ou Défectueux."
        )

    # --------------------------------------------------------
    # 4. Vérification du commentaire
    # --------------------------------------------------------

    if not isinstance(comment, str):

        raise ValueError(
            "Le commentaire doit être une chaîne de caractères."
        )

    comment = comment.strip()

    if not isinstance(simulation, bool):

        raise ValueError(
            "Le mode simulation doit être un booléen."
        )

    # --------------------------------------------------------
    # 5. Récupération de la décision automatique
    # --------------------------------------------------------

    automatic_decision = (
        validated_report["resultats"]["decision_automatique"]
    )

    if automatic_decision not in ALLOWED_DECISIONS:

        raise ValueError(
            "Décision automatique invalide."
        )

    decision_changed = (
        automatic_decision != final_decision
    )

    # Justification obligatoire en cas de correction

    if decision_changed and not comment:

        raise ValueError(
            "Une correction doit être justifiée par un commentaire."
        )

    # --------------------------------------------------------
    # 6. Identification de l'intervention
    # --------------------------------------------------------

    intervention_type = (
        "Correction"
        if decision_changed
        else "Confirmation"
    )

    validation_date = datetime.now(
        timezone.utc
    ).isoformat()

    validation_id = (
        "VAL-" + uuid4().hex.upper()
    )

    validation_status = (
        "Validation simulée"
        if simulation
        else "Validé"
    )

    # --------------------------------------------------------
    # 7. Mise à jour de la validation humaine
    # --------------------------------------------------------

    validated_report["validation_humaine"] = {

        "validation_id": validation_id,

        "statut": validation_status,

        "operateur": operator_id,

        "decision_finale": final_decision,

        "type_intervention": intervention_type,

        "commentaire": comment,

        "date_validation": validation_date,

        "simulation": simulation
    }

    # --------------------------------------------------------
    # 8. Mise à jour de la traçabilité
    # --------------------------------------------------------

    trace = validated_report["tracabilite"]

    trace["statut_rapport"] = validation_status

    trace["decision_modifiee"] = decision_changed

    trace["version_rapport"] += 1

    trace["date_derniere_modification_utc"] = (
        validation_date
    )

    # --------------------------------------------------------
    # 9. Ajout d'un événement dans l'historique
    # --------------------------------------------------------

    event = {

        "evenement_id": validation_id,

        "date_utc": validation_date,

        "operateur": operator_id,

        "type_intervention": intervention_type,

        "decision_automatique": automatic_decision,

        "decision_finale": final_decision,

        "decision_modifiee": decision_changed,

        "commentaire": comment,

        "simulation": simulation
    }

    trace["historique"].append(event)

    # --------------------------------------------------------
    # 10. Vérification de la conservation des résultats
    # --------------------------------------------------------

    if validated_report["resultats"] != report["resultats"]:

        raise RuntimeError(
            "Les résultats automatiques ont été modifiés."
        )

    return validated_report
