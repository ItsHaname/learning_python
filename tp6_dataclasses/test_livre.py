"""Tests de l'exercice 1 : python3 -m unittest -v test_livre"""
import json
import unittest
from dataclasses import FrozenInstanceError, asdict

from ex01_livre import Livre, charger_livre


def livre(**modifs):
    valeurs = {"titre": "1984", "auteur": "George Orwell", "annee": 1949, "prix": 9.90}
    valeurs.update(modifs)
    return Livre(**valeurs)


class TestLivre(unittest.TestCase):
    def test_sortie_attendue(self):
        self.assertEqual(livre().to_json(),
                         '{"titre": "1984", "auteur": "George Orwell", "annee": 1949, "prix": 9.9}')

    def test_accents_non_echappes(self):
        self.assertIn("Saint-Exupéry", livre(auteur="Antoine de Saint-Exupéry").to_json())

    def test_immuable(self):
        with self.assertRaises(FrozenInstanceError):
            livre().prix = 1

    def test_slots(self):
        l = livre()
        self.assertFalse(hasattr(l, "__dict__"))
        with self.assertRaises((AttributeError, TypeError)):
            l.editeur = "Gallimard"

    def test_egalite_et_hash(self):
        self.assertEqual(livre(), livre())
        self.assertEqual(len({livre(), livre(), livre(prix=5)}), 2)

    def test_prix_entier_converti(self):
        self.assertIsInstance(livre(prix=10).prix, float)

    def test_validation(self):
        for modifs, erreur in [({"titre": ""}, ValueError), ({"titre": None}, ValueError),
                               ({"auteur": "  "}, ValueError), ({"annee": "1949"}, TypeError),
                               ({"annee": True}, TypeError), ({"annee": 3000}, ValueError),
                               ({"prix": "9.90"}, TypeError), ({"prix": None}, TypeError),
                               ({"prix": -1}, ValueError), ({"prix": float("nan")}, ValueError)]:
            with self.subTest(modifs=modifs), self.assertRaises(erreur):
                livre(**modifs)


class TestPromo(unittest.TestCase):
    def test_nouvel_objet_original_intact(self):
        original = livre()
        promo = original.promo(5)
        self.assertEqual(promo.prix, 5.0)
        self.assertEqual(original.prix, 9.9)
        self.assertIsNot(promo, original)
        self.assertEqual(asdict(promo) | {"prix": 9.9}, asdict(original))

    def test_promo_invalide(self):
        for prix in (9.9, 12, -1):
            with self.subTest(prix=prix), self.assertRaises(ValueError):
                livre().promo(prix)
        with self.assertRaises(TypeError):
            livre().promo("5")

    def test_promo_gratuite(self):
        self.assertEqual(livre().promo(0).prix, 0.0)


class TestChargement(unittest.TestCase):
    def test_aller_retour(self):
        self.assertEqual(charger_livre(livre().to_json()), livre())
        self.assertEqual(Livre.from_json(livre().to_json()), livre())

    def test_json_invalide(self):
        cas = ["pas du json", "[1, 2]", "null",
               json.dumps({"titre": "1984"}),
               json.dumps(asdict(livre()) | {"isbn": "123"}),
               json.dumps(asdict(livre()) | {"prix": "9.9"})]
        for texte in cas:
            with self.subTest(texte=texte), self.assertRaises((ValueError, TypeError)):
                charger_livre(texte)


class TestTriParPrix(unittest.TestCase):
    def test_sorted(self):
        a, b, c = livre(titre="A", prix=15), livre(titre="B", prix=5), livre(titre="C", prix=10)
        self.assertEqual(sorted([a, b, c]), [b, c, a])
        self.assertEqual(min([a, b, c]), b)

    def test_operateurs(self):
        cher, pas_cher = livre(prix=20), livre(prix=5)
        self.assertTrue(pas_cher < cher)
        self.assertTrue(cher > pas_cher)
        self.assertTrue(pas_cher <= cher)
        self.assertTrue(cher >= cher)

    def test_meme_prix_ordre_stable_et_coherent(self):
        a, b = livre(titre="A"), livre(titre="B")
        self.assertTrue(a < b)
        self.assertFalse(a < a)
        self.assertNotEqual(a, b)

    def test_comparaison_type_etranger(self):
        with self.assertRaises(TypeError):
            livre() < 5


if __name__ == "__main__":
    unittest.main()
