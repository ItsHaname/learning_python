"""Interface commune aux deux DAO (Data Access Object).

SQLiteDAO et MySQLDAO héritent de BoutiqueDAO : ils ont EXACTEMENT les
mêmes méthodes, avec les mêmes paramètres, les mêmes valeurs de retour et
les mêmes exceptions. Le reste du programme (main.py, tests) manipule un
BoutiqueDAO sans savoir quelle base se trouve derrière : on peut changer
de base sans modifier une seule ligne du code appelant.

Les méthodes abstraites obligent chaque implémentation à tout fournir :
une classe qui en oublierait une ne pourrait même pas être instanciée.
"""
from abc import ABC, abstractmethod
from pathlib import Path

DOSSIER_SQL = Path(__file__).resolve().parent.parent / "sql"


class BoutiqueDAO(ABC):
    nom_base = "?"

    # --- Produits ------------------------------------------------------------
    @abstractmethod
    def ajouter_produit(self, produit):
        """Insère le produit, renseigne produit.id et renvoie le produit."""

    @abstractmethod
    def lister_produits(self):
        """Renvoie la liste des Produit, triés par id."""

    @abstractmethod
    def trouver_produit(self, id_produit):
        """Renvoie le Produit, ou lève IntrouvableError."""

    @abstractmethod
    def modifier_prix_produit(self, id_produit, nouveau_prix):
        """Met à jour le prix et renvoie le Produit modifié (IntrouvableError sinon)."""

    @abstractmethod
    def supprimer_produit(self, id_produit):
        """Supprime le produit (IntrouvableError s'il n'existe pas)."""

    # --- Clients -------------------------------------------------------------
    @abstractmethod
    def ajouter_client(self, client):
        """Insère le client, renseigne client.id ; DoublonError si l'e-mail existe."""

    @abstractmethod
    def lister_clients(self):
        """Renvoie la liste des Client, triés par id."""

    @abstractmethod
    def rechercher_client_par_email(self, email):
        """Renvoie le Client (recherche insensible à la casse) ou None."""

    @abstractmethod
    def supprimer_client(self, id_client):
        """Supprime le client (IntrouvableError s'il n'existe pas)."""

    # --- Cycle de vie --------------------------------------------------------
    @abstractmethod
    def fermer(self):
        """Ferme la connexion (sans erreur si elle est déjà fermée)."""

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.fermer()
        return False

    @staticmethod
    def lire_schema(nom_fichier):
        """Les schémas SQL sont dans sql/ : une seule source de vérité,
        utilisable aussi à la main (sqlite3 / mysql en ligne de commande)."""
        return (DOSSIER_SQL / nom_fichier).read_text(encoding="utf-8")
