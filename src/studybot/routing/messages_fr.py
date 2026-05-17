"""User-facing refusal strings in French."""

LOW_SIMILARITY = (
    "Désolé, je n'ai pas trouvé de passage suffisamment pertinent dans les "
    "manuels pour répondre à votre question. Reformulez-la ou vérifiez le "
    "niveau / la branche sélectionnés."
)

OFF_TOPIC = (
    "Cette question semble sortir du programme indexé. Je réponds uniquement "
    "à partir des manuels téléversés pour le niveau et la branche choisis."
)

LANG_REDIRECT = (
    "Je réponds uniquement en français ou en arabe à partir des manuels "
    "indexés. Veuillez reformuler votre question en français ou en arabe."
)

CLASSIFIER_UNTRAINED = (
    "Le filtre de scope basé sur un classifieur est activé, mais aucun modèle "
    "n'a été entraîné. Exécutez `python scripts/train_scope_classifier.py` "
    "ou basculez `SCOPE_GUARD=similarity`."
)
