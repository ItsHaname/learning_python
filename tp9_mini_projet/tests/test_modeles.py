"""Tests des classes Produit et Client."""
import unittest

from boutique import Client, DonneeInvalideError, Produit


class TestProduit(unittest.TestCase):
    def test_creation_et_str(self):
        p = Produit("Clavier", 49.9)
        self.assertIsNone(p.id)
        self.assertEqual(str(p), "Produit (non enregistré) : Clavier — 49.90 €")
        self.assertEqual(str(Produit("Clavier", 49.9, id=3)), "Produit #3 : Clavier — 49.90 €")

    def test_normalisation(self):
        p = Produit("  Clavier   sans  fil ", 10)
        self.assertEqual(p.nom, "Clavier sans fil")
        self.assertIsInstance(p.prix, float)
        self.assertEqual(Produit("X", 19.999).prix, 20.0)        # arrondi au centime

    def test_prix_invalides(self):
        for prix in (0, -1, float("nan"), float("inf"), "10", None, True, 1e12):
            with self.subTest(prix=prix), self.assertRaises(DonneeInvalideError):
                Produit("X", prix)

    def test_noms_invalides(self):
        for nom in ("", "   ", None, 42, "x" * 101):
            with self.subTest(nom=nom), self.assertRaises(DonneeInvalideError):
                Produit(nom, 10)

    def test_ids_invalides(self):
        for id_ in (0, -3, "1", 1.0, True):
            with self.subTest(id_=id_), self.assertRaises(DonneeInvalideError):
                Produit("X", 10, id=id_)

    def test_egalite(self):
        self.assertEqual(Produit("X", 10, 1), Produit("X", 10.0, 1))
        self.assertNotEqual(Produit("X", 10, 1), Produit("X", 11, 1))

    def test_donnee_invalide_est_une_value_error(self):
        with self.assertRaises(ValueError):
            Produit("X", -1)


class TestClient(unittest.TestCase):
    def test_creation_et_str(self):
        c = Client("Alice", "alice@example.com", id=2)
        self.assertEqual(str(c), "Client #2 : Alice <alice@example.com>")

    def test_email_normalise(self):
        self.assertEqual(Client("A", "  Alice@Example.COM ").email, "alice@example.com")

    def test_emails_invalides(self):
        for email in ("", "alice", "alice@", "@example.com", "alice@example",
                      "a b@example.com", None, 42, "a@" + "x" * 250 + ".com"):
            with self.subTest(email=email), self.assertRaises(DonneeInvalideError):
                Client("Alice", email)


if __name__ == "__main__":
    unittest.main()
