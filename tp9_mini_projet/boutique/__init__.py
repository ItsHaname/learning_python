"""Mini-projet boutique : Produit / Client, persistés dans SQLite ou MySQL.

    from boutique import creer_dao, Produit
    with creer_dao("sqlite", chemin="boutique.db") as dao:
        dao.ajouter_produit(Produit("Clavier", 49.90))
"""
from .dao_base import BoutiqueDAO
from .exceptions import (BaseInaccessibleError, BoutiqueError, DonneeInvalideError,
                         DoublonError, IntrouvableError)
from .modeles import Client, Produit

BASES = ("sqlite", "mysql")


def creer_dao(type_base, **options):
    """Fabrique : renvoie le DAO demandé. C'est le SEUL endroit du programme
    qui connaît les deux implémentations ; tout le reste utilise BoutiqueDAO."""
    type_base = type_base.lower()
    if type_base == "sqlite":
        from .sqlite_dao import SQLiteDAO
        return SQLiteDAO(**options)
    if type_base == "mysql":
        from .mysql_dao import MySQLDAO
        return MySQLDAO(**options)
    raise ValueError(f"Base inconnue : {type_base!r} (choix : {', '.join(BASES)}).")


__all__ = ["BASES", "BaseInaccessibleError", "BoutiqueDAO", "BoutiqueError", "Client",
           "DonneeInvalideError", "DoublonError", "IntrouvableError", "Produit", "creer_dao"]
