"""Tests des DAO.

ContratDAO contient les tests de l'INTERFACE commune : ils sont exécutés
tels quels sur SQLite et sur MySQL. Si les deux implémentations passent
les mêmes tests, elles sont bien interchangeables.

Les tests MySQL demandent un serveur. Ils sont ignorés (skip) si le pilote
manque ou si BOUTIQUE_MYSQL_TEST n'est pas défini. Exemple :
    BOUTIQUE_MYSQL_TEST=1 BOUTIQUE_MYSQL_HOTE=127.0.0.1 BOUTIQUE_MYSQL_UTILISATEUR=root \\
    BOUTIQUE_MYSQL_MOT_DE_PASSE=... python3 -m unittest -v
Ils utilisent une base séparée, « boutique_test » : la vraie base n'est jamais touchée.
"""
import inspect
import os
import shutil
import sqlite3
import tempfile
import unittest

from boutique import (BaseInaccessibleError, BoutiqueDAO, Client, DonneeInvalideError,
                      DoublonError, IntrouvableError, Produit, creer_dao)
from boutique import mysql_dao
from boutique.mysql_dao import MySQLDAO
from boutique.sqlite_dao import SQLiteDAO

METHODES_INTERFACE = [nom for nom, membre in vars(BoutiqueDAO).items()
                      if getattr(membre, "__isabstractmethod__", False)]


class ContratDAO:
    """Tests communs. Les sous-classes fournissent self.dao (base vide)."""

    # --- produits ------------------------------------------------------------
    def test_ajouter_et_lister_produits(self):
        p1 = self.dao.ajouter_produit(Produit("Clavier", 49.9))
        p2 = self.dao.ajouter_produit(Produit("Écran 27\"", 229))
        self.assertIsNotNone(p1.id)
        self.assertGreater(p2.id, p1.id)
        self.assertEqual(self.dao.lister_produits(), [p1, p2])

    def test_lister_vide(self):
        self.assertEqual(self.dao.lister_produits(), [])
        self.assertEqual(self.dao.lister_clients(), [])

    def test_prix_exact_au_centime(self):
        p = self.dao.ajouter_produit(Produit("X", 0.1))
        self.assertEqual(self.dao.trouver_produit(p.id).prix, 0.1)
        p = self.dao.ajouter_produit(Produit("Y", 99_999_999.99))
        self.assertEqual(self.dao.trouver_produit(p.id).prix, 99_999_999.99)

    def test_unicode_et_apostrophes(self):
        p = self.dao.ajouter_produit(Produit("L'Été — café ☕", 3.5))
        self.assertEqual(self.dao.trouver_produit(p.id).nom, "L'Été — café ☕")

    def test_injection_sql_neutralisee(self):
        nom = "x'); DROP TABLE produits; --"
        p = self.dao.ajouter_produit(Produit(nom, 1))
        self.assertEqual(self.dao.trouver_produit(p.id).nom, nom)
        self.assertEqual(len(self.dao.lister_produits()), 1)

    def test_modifier_prix(self):
        p = self.dao.ajouter_produit(Produit("Souris", 25))
        modifie = self.dao.modifier_prix_produit(p.id, 19.99)
        self.assertEqual(modifie.prix, 19.99)
        self.assertEqual(self.dao.trouver_produit(p.id).prix, 19.99)

    def test_modifier_prix_identique(self):
        p = self.dao.ajouter_produit(Produit("Souris", 25))
        self.assertEqual(self.dao.modifier_prix_produit(p.id, 25).prix, 25)

    def test_modifier_prix_invalide_ne_change_rien(self):
        p = self.dao.ajouter_produit(Produit("Souris", 25))
        for prix in (-1, 0, "abc", None):
            with self.subTest(prix=prix), self.assertRaises(DonneeInvalideError):
                self.dao.modifier_prix_produit(p.id, prix)
        self.assertEqual(self.dao.trouver_produit(p.id).prix, 25)

    def test_produit_introuvable(self):
        with self.assertRaises(IntrouvableError):
            self.dao.trouver_produit(424242)
        with self.assertRaises(IntrouvableError):
            self.dao.modifier_prix_produit(424242, 10)
        with self.assertRaises(IntrouvableError):
            self.dao.supprimer_produit(424242)

    def test_supprimer_produit(self):
        p = self.dao.ajouter_produit(Produit("X", 1))
        self.dao.supprimer_produit(p.id)
        self.assertEqual(self.dao.lister_produits(), [])

    def test_ajout_refuse(self):
        with self.assertRaises(TypeError):
            self.dao.ajouter_produit("pas un produit")
        p = self.dao.ajouter_produit(Produit("X", 1))
        with self.assertRaises(DonneeInvalideError):
            self.dao.ajouter_produit(p)                 # déjà enregistré
        with self.assertRaises(DonneeInvalideError):
            self.dao.trouver_produit(None)

    # --- clients -------------------------------------------------------------
    def test_ajouter_et_lister_clients(self):
        a = self.dao.ajouter_client(Client("Alice", "alice@example.com"))
        b = self.dao.ajouter_client(Client("Bob", "bob@example.com"))
        self.assertEqual(self.dao.lister_clients(), [a, b])

    def test_rechercher_par_email(self):
        a = self.dao.ajouter_client(Client("Alice", "alice@example.com"))
        self.assertEqual(self.dao.rechercher_client_par_email("alice@example.com"), a)
        self.assertEqual(self.dao.rechercher_client_par_email("  ALICE@Example.com "), a)
        self.assertIsNone(self.dao.rechercher_client_par_email("inconnu@example.com"))
        with self.assertRaises(DonneeInvalideError):
            self.dao.rechercher_client_par_email("pas-un-email")

    def test_email_unique(self):
        self.dao.ajouter_client(Client("Alice", "alice@example.com"))
        with self.assertRaises(DoublonError):
            self.dao.ajouter_client(Client("Autre Alice", "Alice@Example.com"))
        self.assertEqual(len(self.dao.lister_clients()), 1)

    def test_transaction_annulee_apres_doublon(self):
        self.dao.ajouter_client(Client("Alice", "alice@example.com"))
        with self.assertRaises(DoublonError):
            self.dao.ajouter_client(Client("Alice", "alice@example.com"))
        b = self.dao.ajouter_client(Client("Bob", "bob@example.com"))   # la base reste utilisable
        self.assertEqual(self.dao.lister_clients()[-1], b)

    def test_supprimer_client(self):
        a = self.dao.ajouter_client(Client("Alice", "alice@example.com"))
        self.dao.supprimer_client(a.id)
        self.assertIsNone(self.dao.rechercher_client_par_email("alice@example.com"))
        with self.assertRaises(IntrouvableError):
            self.dao.supprimer_client(a.id)

    # --- cycle de vie --------------------------------------------------------
    def test_donnees_persistantes(self):
        p = self.dao.ajouter_produit(Produit("Persistant", 5))
        self.dao.fermer()
        with self.reouvrir() as dao:
            self.assertEqual(dao.trouver_produit(p.id), p)

    def test_utilisation_apres_fermeture(self):
        self.dao.fermer()
        self.dao.fermer()                               # double fermeture : sans erreur
        with self.assertRaises(BaseInaccessibleError):
            self.dao.lister_produits()

    def test_gestionnaire_de_contexte(self):
        self.dao.fermer()
        with self.reouvrir() as dao:
            dao.lister_produits()
        with self.assertRaises(BaseInaccessibleError):
            dao.lister_produits()


# =============================================================================
class TestSQLiteDAO(ContratDAO, unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dossier)
        self.chemin = os.path.join(self.dossier, "boutique.db")
        self.dao = SQLiteDAO(self.chemin)
        self.addCleanup(self.dao.fermer)

    def reouvrir(self):
        return SQLiteDAO(self.chemin)

    def test_fichier_cree(self):
        self.assertTrue(os.path.exists(self.chemin))

    def test_dossier_inexistant(self):
        with self.assertRaises(BaseInaccessibleError):
            SQLiteDAO(os.path.join(self.dossier, "absent", "b.db"))

    def test_fichier_qui_n_est_pas_une_base(self):
        chemin = os.path.join(self.dossier, "texte.db")
        with open(chemin, "w") as f:
            f.write("ceci n'est pas une base SQLite " * 10)
        with self.assertRaises(BaseInaccessibleError):
            SQLiteDAO(chemin)

    def test_contrainte_check_dans_la_base(self):
        """Même une requête SQL écrite à la main ne peut pas insérer un prix négatif."""
        with sqlite3.connect(self.chemin) as brut, self.assertRaises(sqlite3.IntegrityError):
            brut.execute("INSERT INTO produits (nom, prix) VALUES ('X', -5)")


@unittest.skipIf(mysql_dao.mysql is None, "pilote mysql-connector-python non installé")
@unittest.skipUnless(os.environ.get("BOUTIQUE_MYSQL_TEST"),
                     "définir BOUTIQUE_MYSQL_TEST=1 et BOUTIQUE_MYSQL_* pour tester MySQL")
class TestMySQLDAO(ContratDAO, unittest.TestCase):
    BASE = "boutique_test"

    def setUp(self):
        self.dao = MySQLDAO(base=self.BASE)
        self.addCleanup(self.dao.fermer)
        for p in self.dao.lister_produits():
            self.dao.supprimer_produit(p.id)
        for c in self.dao.lister_clients():
            self.dao.supprimer_client(c.id)

    def reouvrir(self):
        return MySQLDAO(base=self.BASE)

    def test_serveur_injoignable(self):
        with self.assertRaises(BaseInaccessibleError):
            MySQLDAO(hote="127.0.0.1", port=1, delai_connexion=2)

    def test_mauvais_mot_de_passe_jamais_affiche(self):
        with self.assertRaises(BaseInaccessibleError) as ctx:
            MySQLDAO(base=self.BASE, mot_de_passe="Mauvais-Mot-De-Passe-42")
        self.assertNotIn("Mauvais-Mot-De-Passe-42", str(ctx.exception))

    def test_nom_de_base_malveillant(self):
        with self.assertRaises(DonneeInvalideError):
            MySQLDAO(base="x`; DROP DATABASE mysql; --")

    def test_contrainte_check_dans_la_base(self):
        with self.assertRaises(DonneeInvalideError):
            with self.dao._transaction() as cur:
                cur.execute("INSERT INTO produits (nom, prix) VALUES ('X', -5)")


# =============================================================================
class TestInterfaceIdentique(unittest.TestCase):
    def test_memes_methodes_memes_signatures(self):
        self.assertGreaterEqual(len(METHODES_INTERFACE), 10)
        for nom in METHODES_INTERFACE:
            with self.subTest(methode=nom):
                self.assertEqual(inspect.signature(getattr(SQLiteDAO, nom)),
                                 inspect.signature(getattr(MySQLDAO, nom)))

    def test_classes_concretes(self):
        for classe in (SQLiteDAO, MySQLDAO):
            self.assertTrue(issubclass(classe, BoutiqueDAO))
            self.assertEqual(classe.__abstractmethods__, frozenset())

    def test_interface_obligatoire(self):
        class Incomplet(BoutiqueDAO):
            def ajouter_produit(self, produit):
                pass
        with self.assertRaises(TypeError):
            Incomplet()

    def test_fabrique(self):
        dossier = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, dossier)
        with creer_dao("SQLite", chemin=os.path.join(dossier, "b.db")) as dao:
            self.assertIsInstance(dao, SQLiteDAO)
        with self.assertRaises(ValueError):
            creer_dao("oracle")

    @unittest.skipUnless(mysql_dao.mysql is None, "seulement sans pilote MySQL")
    def test_pilote_absent_message_clair(self):
        with self.assertRaisesRegex(BaseInaccessibleError, "pip install"):
            MySQLDAO()


if __name__ == "__main__":
    unittest.main()
