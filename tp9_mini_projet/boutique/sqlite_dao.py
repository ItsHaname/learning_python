"""Étape 2 : implémentation SQLite (base embarquée : un fichier boutique.db).

Particularités de SQLite gérées ici :
  - pas de serveur : sqlite3.connect() crée le fichier s'il n'existe pas ;
  - paramètres SQL notés « ? » ;
  - types souples : on s'appuie sur des contraintes CHECK pour refuser un
    prix négatif même en cas d'insertion manuelle ;
  - `with connexion:` valide (COMMIT) ou annule (ROLLBACK) la transaction.
"""
import sqlite3
from contextlib import contextmanager

from .dao_base import BoutiqueDAO
from .exceptions import (BaseInaccessibleError, BoutiqueError, DonneeInvalideError,
                         DoublonError, IntrouvableError)
from .modeles import Client, Produit, _valider_id, normaliser_email, valider_prix


class SQLiteDAO(BoutiqueDAO):
    nom_base = "SQLite"

    def __init__(self, chemin="boutique.db"):
        self.chemin = str(chemin)
        self._cnx = None
        try:
            self._cnx = sqlite3.connect(self.chemin, timeout=5)
            self._cnx.execute("PRAGMA foreign_keys = ON")
            # IF NOT EXISTS : sans effet si les tables existent déjà.
            self._cnx.executescript(self.lire_schema("schema_sqlite.sql"))
        except sqlite3.Error as e:
            # Exemples : dossier inexistant, droits insuffisants, fichier qui
            # n'est pas une base SQLite, base verrouillée.
            self.fermer()
            raise BaseInaccessibleError(
                f"Base SQLite « {self.chemin} » inaccessible : {e}") from e

    # --- outils internes -----------------------------------------------------
    @contextmanager
    def _transaction(self):
        """Ouvre un curseur dans une transaction et traduit les erreurs
        sqlite3 en exceptions de l'application."""
        if self._cnx is None:
            raise BaseInaccessibleError("La connexion SQLite est fermée.")
        try:
            with self._cnx:                       # COMMIT si succès, ROLLBACK sinon
                curseur = self._cnx.cursor()
                try:
                    yield curseur
                finally:
                    curseur.close()
        except sqlite3.IntegrityError as e:
            if "UNIQUE" in str(e):
                raise DoublonError("Cette adresse e-mail est déjà utilisée.") from e
            raise DonneeInvalideError(f"Donnée refusée par la base : {e}") from e
        except (sqlite3.OperationalError, sqlite3.DatabaseError) as e:
            raise BaseInaccessibleError(f"Erreur d'accès à la base SQLite : {e}") from e
        except sqlite3.Error as e:
            raise BoutiqueError(f"Erreur SQLite : {e}") from e

    @staticmethod
    def _id_obligatoire(id_):
        if id_ is None:
            raise DonneeInvalideError("Identifiant obligatoire.")
        return _valider_id(id_)

    # --- Produits ------------------------------------------------------------
    def ajouter_produit(self, produit):
        if not isinstance(produit, Produit):
            raise TypeError("ajouter_produit attend un Produit.")
        if produit.id is not None:
            raise DonneeInvalideError(f"Le produit #{produit.id} est déjà enregistré.")
        with self._transaction() as cur:
            cur.execute("INSERT INTO produits (nom, prix) VALUES (?, ?)",
                        (produit.nom, produit.prix))
            produit.id = cur.lastrowid
        return produit

    def lister_produits(self):
        with self._transaction() as cur:
            cur.execute("SELECT id, nom, prix FROM produits ORDER BY id")
            return [Produit(nom, prix, id_) for id_, nom, prix in cur.fetchall()]

    def trouver_produit(self, id_produit):
        id_produit = self._id_obligatoire(id_produit)
        with self._transaction() as cur:
            cur.execute("SELECT id, nom, prix FROM produits WHERE id = ?", (id_produit,))
            ligne = cur.fetchone()
        if ligne is None:
            raise IntrouvableError(f"Aucun produit avec l'id {id_produit}.")
        id_, nom, prix = ligne
        return Produit(nom, prix, id_)

    def modifier_prix_produit(self, id_produit, nouveau_prix):
        id_produit = self._id_obligatoire(id_produit)
        nouveau_prix = valider_prix(nouveau_prix)
        with self._transaction() as cur:
            cur.execute("UPDATE produits SET prix = ? WHERE id = ?", (nouveau_prix, id_produit))
            if cur.rowcount == 0:
                raise IntrouvableError(f"Aucun produit avec l'id {id_produit}.")
        return self.trouver_produit(id_produit)

    def supprimer_produit(self, id_produit):
        id_produit = self._id_obligatoire(id_produit)
        with self._transaction() as cur:
            cur.execute("DELETE FROM produits WHERE id = ?", (id_produit,))
            if cur.rowcount == 0:
                raise IntrouvableError(f"Aucun produit avec l'id {id_produit}.")

    # --- Clients -------------------------------------------------------------
    def ajouter_client(self, client):
        if not isinstance(client, Client):
            raise TypeError("ajouter_client attend un Client.")
        if client.id is not None:
            raise DonneeInvalideError(f"Le client #{client.id} est déjà enregistré.")
        with self._transaction() as cur:
            cur.execute("INSERT INTO clients (nom, email) VALUES (?, ?)",
                        (client.nom, client.email))
            client.id = cur.lastrowid
        return client

    def lister_clients(self):
        with self._transaction() as cur:
            cur.execute("SELECT id, nom, email FROM clients ORDER BY id")
            return [Client(nom, email, id_) for id_, nom, email in cur.fetchall()]

    def rechercher_client_par_email(self, email):
        email = normaliser_email(email)
        with self._transaction() as cur:
            # La colonne est en COLLATE NOCASE : comparaison insensible à la casse.
            cur.execute("SELECT id, nom, email FROM clients WHERE email = ?", (email,))
            ligne = cur.fetchone()
        if ligne is None:
            return None
        id_, nom, email = ligne
        return Client(nom, email, id_)

    def supprimer_client(self, id_client):
        id_client = self._id_obligatoire(id_client)
        with self._transaction() as cur:
            cur.execute("DELETE FROM clients WHERE id = ?", (id_client,))
            if cur.rowcount == 0:
                raise IntrouvableError(f"Aucun client avec l'id {id_client}.")

    # --- Cycle de vie --------------------------------------------------------
    def fermer(self):
        if self._cnx is not None:
            self._cnx.close()
            self._cnx = None

    def __repr__(self):
        return f"SQLiteDAO({self.chemin!r})"
