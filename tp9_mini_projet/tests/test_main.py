"""Tests du menu CLI et de la démo (sur SQLite, avec un utilisateur simulé)."""
import contextlib
import io
import os
import shutil
import tempfile
import unittest

import main
from boutique import Client, Produit
from boutique.sqlite_dao import SQLiteDAO


class TestApplication(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dossier)
        self.chemin = os.path.join(self.dossier, "boutique.db")
        self.dao = SQLiteDAO(self.chemin)
        self.addCleanup(self.dao.fermer)

    def jouer(self, *saisies):
        """Lance le menu avec ces saisies et renvoie tout l'affichage."""
        reponses = iter(saisies)
        lignes = []

        def entree(_question):
            try:
                return next(reponses)
            except StopIteration:
                raise EOFError from None      # comme un Ctrl+D au clavier

        main.Application(self.dao, entree=entree,
                         sortie=lambda *a: lignes.append(" ".join(map(str, a)))).executer()
        return "\n".join(lignes)

    def test_ajouter_et_lister_produit(self):
        sortie = self.jouer("1", "Clavier", "49,90", "2", "0")
        self.assertIn("✓ Ajouté : Produit #1 : Clavier — 49.90 €", sortie)
        self.assertEqual(self.dao.lister_produits(), [Produit("Clavier", 49.9, 1)])

    def test_saisies_invalides_redemandees(self):
        sortie = self.jouer("1", "", "Clavier", "abc", "49.90", "0")
        self.assertIn("Ce champ est obligatoire", sortie)
        self.assertIn("« abc » n'est pas un prix valide", sortie)
        self.assertEqual(len(self.dao.lister_produits()), 1)

    def test_prix_negatif_refuse(self):
        sortie = self.jouer("1", "Clavier", "-5", "0")
        self.assertIn("✗ Le prix doit être strictement positif", sortie)
        self.assertEqual(self.dao.lister_produits(), [])

    def test_modifier_prix(self):
        self.dao.ajouter_produit(Produit("Souris", 25))
        sortie = self.jouer("3", "1", "19.99", "0")
        self.assertIn("✓ Modifié : Produit #1 : Souris — 19.99 €", sortie)

    def test_produit_introuvable(self):
        sortie = self.jouer("3", "99", "0")
        self.assertIn("✗ Aucun produit avec l'id 99", sortie)

    def test_supprimer_avec_confirmation(self):
        self.dao.ajouter_produit(Produit("A", 1))
        self.jouer("4", "1", "n", "0")
        self.assertEqual(len(self.dao.lister_produits()), 1)
        self.jouer("4", "1", "o", "0")
        self.assertEqual(self.dao.lister_produits(), [])

    def test_clients(self):
        sortie = self.jouer("5", "Alice", "Alice@Example.com",
                            "5", "Alice 2", "alice@example.com",
                            "7", "ALICE@example.com",
                            "7", "x@example.com",
                            "6", "0")
        self.assertIn("✓ Ajouté : Client #1 : Alice <alice@example.com>", sortie)
        self.assertIn("✗ Cette adresse e-mail est déjà utilisée", sortie)
        self.assertIn("✓ Trouvé : Client #1", sortie)
        self.assertIn("Aucun client avec cet e-mail", sortie)

    def test_email_invalide(self):
        sortie = self.jouer("5", "Alice", "pas-un-email", "0")
        self.assertIn("✗ Adresse e-mail invalide", sortie)

    def test_choix_invalide_et_fin_de_saisie(self):
        sortie = self.jouer("42")                  # puis plus de saisie (EOF)
        self.assertIn("✗ Choix invalide", sortie)
        self.assertIn("Au revoir", sortie)

    def test_base_coupee_pendant_l_utilisation(self):
        self.dao.fermer()
        sortie = self.jouer("2", "0")
        self.assertIn("✗ Base inaccessible", sortie)


class TestMain(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dossier)

    def test_demo_sqlite(self):
        chemin = os.path.join(self.dossier, "b.db")
        with contextlib.redirect_stdout(io.StringIO()) as sortie:
            code = main.main(["--demo", "--base", "sqlite", "--fichier", chemin])
        self.assertEqual(code, 0, sortie.getvalue())
        self.assertIn("9/9 vérifications réussies", sortie.getvalue())

    def test_demo_laisse_la_base_intacte(self):
        chemin = os.path.join(self.dossier, "b.db")
        with SQLiteDAO(chemin) as dao:
            dao.ajouter_client(Client("Existant", "existant@example.com"))
        with contextlib.redirect_stdout(io.StringIO()):
            main.main(["--demo", "--base", "sqlite", "--fichier", chemin])
            main.main(["--demo", "--base", "sqlite", "--fichier", chemin])   # relançable
        with SQLiteDAO(chemin) as dao:
            self.assertEqual([c.nom for c in dao.lister_clients()], ["Existant"])
            self.assertEqual(dao.lister_produits(), [])

    def test_base_inaccessible(self):
        chemin = os.path.join(self.dossier, "absent", "b.db")
        with contextlib.redirect_stdout(io.StringIO()) as sortie:
            code = main.main(["--base", "sqlite", "--fichier", chemin])
        self.assertEqual(code, 2)
        self.assertIn("Impossible d'ouvrir la base", sortie.getvalue())


if __name__ == "__main__":
    unittest.main()
