"""Tests du TP2 : python3 -m unittest -v (depuis ce dossier)."""
import unittest

from ex01_compte_bancaire import CompteBancaire, CompteEpargne
from ex02_client_compte import Client, CompteBancaire as Compte2


class TestExercice1(unittest.TestCase):
    def setUp(self):
        self.compte = CompteBancaire("Ali", 1000)

    def test_scenario_du_tp(self):
        self.compte.deposer(200)
        self.compte.retirer(150)
        self.assertEqual(self.compte.solde, 1050)
        self.assertEqual(str(self.compte), "Titulaire : Ali, Solde : 1050 €")

    def test_solde_lecture_seule(self):
        with self.assertRaises(AttributeError):
            self.compte.solde = 500
        self.assertEqual(self.compte.solde, 1000)

    def test_solde_prive(self):
        self.assertFalse(hasattr(self.compte, "__solde"))

    def test_montants_invalides(self):
        for montant in (0, -10, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                self.compte.deposer(montant)
        for montant in ("100", None, True):
            with self.assertRaises(TypeError):
                self.compte.deposer(montant)
        with self.assertRaises(ValueError):
            self.compte.retirer(1001)
        with self.assertRaises(ValueError):
            CompteBancaire("Ali", -5)
        with self.assertRaises(ValueError):
            CompteBancaire("  ")
        self.assertEqual(self.compte.solde, 1000)

    def test_historique(self):
        self.compte.deposer(50)
        self.compte.retirer(20)
        types = [op["type"] for op in self.compte.operations]
        self.assertEqual(types, ["ouverture", "dépôt", "retrait"])
        self.assertEqual(self.compte.operations[-1]["solde_apres"], 1030)
        with self.assertRaises(AttributeError):
            self.compte.operations.append({})   # tuple : non modifiable

    def test_setattr_refuse_attribut_inconnu(self):
        with self.assertRaises(AttributeError):
            self.compte.sold = 0

    def test_compte_epargne(self):
        ep = CompteEpargne("Sara", 1000, taux_annuel=0.05)
        self.assertIsInstance(ep, CompteBancaire)
        self.assertAlmostEqual(ep.calculer_interet(), 50)
        self.assertAlmostEqual(ep.calculer_interet(2), 102.5)
        self.assertEqual(ep.solde, 1000)          # calcul seul, pas de versement
        self.assertEqual(ep.appliquer_interet(), 50)
        self.assertEqual(ep.solde, 1050)
        self.assertEqual(ep.operations[-1]["type"], "intérêts")
        with self.assertRaises(ValueError):
            ep.taux_annuel = 2
        with self.assertRaises(AttributeError):
            ep.solde = 0


class TestExercice2(unittest.TestCase):
    def test_scenario_du_tp(self):
        cli = Client("Yassir")
        cli.compte.deposer(300)
        cli.compte.retirer(50)
        self.assertEqual(cli.compte.get_solde(), 250.0)

    def test_composition(self):
        cli = Client("Yassir")
        self.assertIsInstance(cli.compte, Compte2)
        self.assertNotIsInstance(cli, Compte2)     # pas d'héritage
        with self.assertRaises(AttributeError):
            cli.compte = Compte2(1_000_000)

    def test_identifiants_uniques(self):
        ids = {Compte2().identifiant for _ in range(50)}
        self.assertEqual(len(ids), 50)

    def test_plusieurs_comptes(self):
        cli = Client("Yassir")
        livret = cli.ouvrir_compte(1000)
        cli.compte.deposer(100)
        self.assertEqual(len(cli.comptes), 2)
        self.assertEqual(cli.solde_total(), 1100)
        self.assertIs(cli.trouver_compte(livret.identifiant), livret)
        with self.assertRaises(KeyError):
            cli.trouver_compte("CB-9999")

    def test_releve(self):
        compte = Compte2()
        compte.deposer(300)
        compte.retirer(50)
        releve = compte.releve()
        self.assertIn(compte.identifiant, releve)
        self.assertEqual(len(releve.splitlines()), 2 + 3)
        self.assertIn("retrait", releve)


if __name__ == "__main__":
    unittest.main()
