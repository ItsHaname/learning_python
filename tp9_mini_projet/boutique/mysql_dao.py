"""Étape 3 : implémentation MySQL (base distante, accès par le réseau).

Mêmes méthodes que sqlite_dao.py ; les différences sont internes :
  - un serveur, joignable ou non, avec identifiants : la connexion peut
    échouer (serveur arrêté, mauvais mot de passe, réseau...) ;
  - paramètres SQL notés « %s » au lieu de « ? » ;
  - AUTO_INCREMENT au lieu d'AUTOINCREMENT, DECIMAL(10,2) pour les prix
    (le pilote renvoie des decimal.Decimal, convertis en float) ;
  - erreurs identifiées par un code numérique (errno) : 1062 = doublon, etc.

Pilote : mysql-connector-python (pip install mysql-connector-python).

Configuration : paramètres du constructeur, sinon variables d'environnement
(le mot de passe n'est JAMAIS écrit dans le code) :
    BOUTIQUE_MYSQL_HOTE          (défaut : localhost)
    BOUTIQUE_MYSQL_PORT          (défaut : 3306)
    BOUTIQUE_MYSQL_UTILISATEUR   (défaut : root)
    BOUTIQUE_MYSQL_MOT_DE_PASSE  (défaut : vide)
    BOUTIQUE_MYSQL_BASE          (défaut : boutique)
"""
import os
import re
from contextlib import contextmanager

from .dao_base import BoutiqueDAO
from .exceptions import (BaseInaccessibleError, BoutiqueError, DonneeInvalideError,
                         DoublonError, IntrouvableError)
from .modeles import Client, Produit, _valider_id, normaliser_email, valider_prix

try:
    import mysql.connector
except ImportError:          # le programme reste utilisable avec SQLite seul
    mysql = None

# Codes d'erreur MySQL utilisés
ER_DUP_ENTRY = 1062
ER_CHECK_CONSTRAINT_VIOLATED = 3819
ER_BAD_DB_ERROR = 1049                       # base inconnue
CODES_INACCESSIBLE = {
    1044,  # accès refusé à la base
    1045,  # mauvais utilisateur / mot de passe
    2002, 2003, 2005,  # serveur injoignable / hôte inconnu
    2006, 2013, 2055,  # connexion perdue
}
_NOM_BASE = re.compile(r"[A-Za-z0-9_]{1,64}")


class MySQLDAO(BoutiqueDAO):
    nom_base = "MySQL"

    def __init__(self, hote=None, port=None, utilisateur=None, mot_de_passe=None,
                 base=None, delai_connexion=5):
        env = os.environ.get
        self.hote = hote or env("BOUTIQUE_MYSQL_HOTE", "localhost")
        self.port = int(port or env("BOUTIQUE_MYSQL_PORT", "3306"))
        self.utilisateur = utilisateur or env("BOUTIQUE_MYSQL_UTILISATEUR", "root")
        mot_de_passe = mot_de_passe if mot_de_passe is not None \
            else env("BOUTIQUE_MYSQL_MOT_DE_PASSE", "")
        self.base = base or env("BOUTIQUE_MYSQL_BASE", "boutique")
        self._cnx = None

        if mysql is None:
            raise BaseInaccessibleError(
                "Pilote MySQL absent : installez-le avec « pip install mysql-connector-python ».")
        # Un nom de base ne peut pas être passé en paramètre %s : on le
        # valide strictement pour empêcher toute injection SQL.
        if not _NOM_BASE.fullmatch(self.base):
            raise DonneeInvalideError(f"Nom de base invalide : {self.base!r}.")

        parametres = dict(host=self.hote, port=self.port, user=self.utilisateur,
                          password=mot_de_passe, connection_timeout=delai_connexion,
                          charset="utf8mb4", autocommit=False)
        try:
            try:
                self._cnx = mysql.connector.connect(database=self.base, **parametres)
            except mysql.connector.Error as e:
                if e.errno != ER_BAD_DB_ERROR:
                    raise
                # La base n'existe pas encore : on la crée (étape 3 du TP).
                self._cnx = mysql.connector.connect(**parametres)
                with self._cnx.cursor() as cur:
                    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{self.base}` "
                                "CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
                self._cnx.database = self.base
            self._creer_tables()
        except mysql.connector.Error as e:
            self.fermer()
            # Le message ne contient jamais le mot de passe.
            raise BaseInaccessibleError(
                f"Base MySQL « {self.base} » sur {self.hote}:{self.port} inaccessible "
                f"(utilisateur {self.utilisateur}) : {e.msg if hasattr(e, 'msg') else e}") from e

    def _creer_tables(self):
        with self._cnx.cursor() as cur:
            for instruction in self._instructions(self.lire_schema("schema_mysql.sql")):
                cur.execute(instruction)
        self._cnx.commit()

    @staticmethod
    def _instructions(script):
        """Découpe le script en instructions, sans les lignes de commentaire."""
        lignes = [l for l in script.splitlines() if not l.lstrip().startswith("--")]
        return [i.strip() for i in "\n".join(lignes).split(";") if i.strip()]

    # --- outils internes -----------------------------------------------------
    @contextmanager
    def _transaction(self):
        if self._cnx is None:
            raise BaseInaccessibleError("La connexion MySQL est fermée.")
        try:
            # Reconnexion automatique si le serveur a coupé une connexion inactive.
            self._cnx.ping(reconnect=True, attempts=2, delay=1)
            curseur = self._cnx.cursor()
            try:
                yield curseur
                # COMMIT aussi après une lecture : avec InnoDB (REPEATABLE READ),
                # une transaction laissée ouverte continuerait à voir une
                # "photo" ancienne de la base et ignorerait les ajouts des autres.
                self._cnx.commit()
            except BaseException:
                self._annuler()
                raise
            finally:
                curseur.close()
        except mysql.connector.Error as e:
            raise self._traduire(e) from e

    def _annuler(self):
        try:
            self._cnx.rollback()
        except mysql.connector.Error:
            pass                       # connexion déjà perdue : rien à annuler

    @staticmethod
    def _traduire(e):
        if e.errno == ER_DUP_ENTRY:
            return DoublonError("Cette adresse e-mail est déjà utilisée.")
        if e.errno == ER_CHECK_CONSTRAINT_VIOLATED or isinstance(e, mysql.connector.IntegrityError):
            return DonneeInvalideError(f"Donnée refusée par la base : {e.msg}")
        if e.errno in CODES_INACCESSIBLE or isinstance(
                e, (mysql.connector.InterfaceError, mysql.connector.OperationalError)):
            return BaseInaccessibleError(f"Serveur MySQL inaccessible : {e.msg}")
        return BoutiqueError(f"Erreur MySQL {e.errno} : {e.msg}")

    @staticmethod
    def _id_obligatoire(id_):
        if id_ is None:
            raise DonneeInvalideError("Identifiant obligatoire.")
        return _valider_id(id_)

    @staticmethod
    def _produit(ligne):
        id_, nom, prix = ligne
        return Produit(nom, float(prix), id_)       # Decimal -> float

    # --- Produits ------------------------------------------------------------
    def ajouter_produit(self, produit):
        if not isinstance(produit, Produit):
            raise TypeError("ajouter_produit attend un Produit.")
        if produit.id is not None:
            raise DonneeInvalideError(f"Le produit #{produit.id} est déjà enregistré.")
        with self._transaction() as cur:
            cur.execute("INSERT INTO produits (nom, prix) VALUES (%s, %s)",
                        (produit.nom, produit.prix))
            produit.id = cur.lastrowid
        return produit

    def lister_produits(self):
        with self._transaction() as cur:
            cur.execute("SELECT id, nom, prix FROM produits ORDER BY id")
            return [self._produit(l) for l in cur.fetchall()]

    def trouver_produit(self, id_produit):
        id_produit = self._id_obligatoire(id_produit)
        with self._transaction() as cur:
            cur.execute("SELECT id, nom, prix FROM produits WHERE id = %s", (id_produit,))
            ligne = cur.fetchone()
        if ligne is None:
            raise IntrouvableError(f"Aucun produit avec l'id {id_produit}.")
        return self._produit(ligne)

    def modifier_prix_produit(self, id_produit, nouveau_prix):
        id_produit = self._id_obligatoire(id_produit)
        nouveau_prix = valider_prix(nouveau_prix)
        # Avec MySQL, rowcount d'un UPDATE compte les lignes MODIFIÉES : 0 si
        # le prix est identique. On vérifie donc l'existence explicitement.
        self.trouver_produit(id_produit)
        with self._transaction() as cur:
            cur.execute("UPDATE produits SET prix = %s WHERE id = %s", (nouveau_prix, id_produit))
        return self.trouver_produit(id_produit)

    def supprimer_produit(self, id_produit):
        id_produit = self._id_obligatoire(id_produit)
        with self._transaction() as cur:
            cur.execute("DELETE FROM produits WHERE id = %s", (id_produit,))
            if cur.rowcount == 0:
                raise IntrouvableError(f"Aucun produit avec l'id {id_produit}.")

    # --- Clients -------------------------------------------------------------
    def ajouter_client(self, client):
        if not isinstance(client, Client):
            raise TypeError("ajouter_client attend un Client.")
        if client.id is not None:
            raise DonneeInvalideError(f"Le client #{client.id} est déjà enregistré.")
        with self._transaction() as cur:
            cur.execute("INSERT INTO clients (nom, email) VALUES (%s, %s)",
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
            # Collation *_ci : comparaison insensible à la casse.
            cur.execute("SELECT id, nom, email FROM clients WHERE email = %s", (email,))
            ligne = cur.fetchone()
        if ligne is None:
            return None
        id_, nom, email = ligne
        return Client(nom, email, id_)

    def supprimer_client(self, id_client):
        id_client = self._id_obligatoire(id_client)
        with self._transaction() as cur:
            cur.execute("DELETE FROM clients WHERE id = %s", (id_client,))
            if cur.rowcount == 0:
                raise IntrouvableError(f"Aucun client avec l'id {id_client}.")

    # --- Cycle de vie --------------------------------------------------------
    def fermer(self):
        if self._cnx is not None:
            try:
                self._cnx.close()
            except mysql.connector.Error:
                pass
            self._cnx = None

    def __repr__(self):
        return f"MySQLDAO({self.utilisateur}@{self.hote}:{self.port}/{self.base})"
