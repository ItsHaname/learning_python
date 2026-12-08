"""Exceptions communes aux deux implémentations.

Chaque DAO traduit les erreurs propres à son pilote (sqlite3.Error,
mysql.connector.Error) en ces exceptions. main.py n'a donc jamais besoin
de savoir quelle base est utilisée pour afficher un message clair.

    Exception
     └── BoutiqueError
          ├── DonneeInvalideError    (aussi ValueError) prix négatif, e-mail mal formé...
          ├── BaseInaccessibleError  fichier impossible à ouvrir, serveur injoignable...
          ├── DoublonError           e-mail déjà utilisé
          └── IntrouvableError       aucun enregistrement avec cet id / cet e-mail
"""


class BoutiqueError(Exception):
    """Base de toutes les erreurs de l'application."""


class DonneeInvalideError(BoutiqueError, ValueError):
    pass


class BaseInaccessibleError(BoutiqueError):
    pass


class DoublonError(BoutiqueError):
    pass


class IntrouvableError(BoutiqueError):
    pass
