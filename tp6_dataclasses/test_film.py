"""Tests de l'exercice 2 : python3 -m unittest -v test_film"""
import json
import os
import shutil
import tempfile
import unittest
from dataclasses import FrozenInstanceError, asdict
from datetime import date

from film import Favoris, Film


def film(**modifs):
    valeurs = {"titre": "Inception", "realisateur": "Christopher Nolan",
               "annee": 2010, "note": 8.8}
    valeurs.update(modifs)
    return Film(**valeurs)


class TestCreation(unittest.TestCase):
    def test_champs(self):
        f = film()
        self.assertEqual((f.titre, f.realisateur, f.annee, f.note),
                         ("Inception", "Christopher Nolan", 2010, 8.8))

    def test_immuable(self):
        f = film()
        for champ in ("titre", "realisateur", "annee", "note"):
            with self.subTest(champ=champ), self.assertRaises(FrozenInstanceError):
                setattr(f, champ, None)

    def test_slots(self):
        self.assertFalse(hasattr(film(), "__dict__"))
        self.assertTrue(hasattr(Film, "__slots__"))

    def test_note_entiere_convertie(self):
        self.assertIsInstance(film(note=8).note, float)


class TestCasLimites(unittest.TestCase):
    def test_bornes_note_incluses(self):
        self.assertEqual(film(note=0).note, 0.0)
        self.assertEqual(film(note=10).note, 10.0)

    def test_note_hors_bornes(self):
        for note in (-0.1, 10.01, 100, float("nan"), float("inf"), float("-inf")):
            with self.subTest(note=note), self.assertRaises(ValueError):
                film(note=note)

    def test_valeurs_nulles(self):
        for champ in ("titre", "realisateur", "annee", "note"):
            with self.subTest(champ=champ), self.assertRaises(TypeError):
                film(**{champ: None})

    def test_types_invalides(self):
        for modifs in ({"titre": 42}, {"realisateur": ["Nolan"]}, {"annee": "2010"},
                       {"annee": 2010.0}, {"annee": True}, {"note": "8.8"}, {"note": True}):
            with self.subTest(modifs=modifs), self.assertRaises(TypeError):
                film(**modifs)

    def test_textes_vides(self):
        for modifs in ({"titre": ""}, {"titre": "   "}, {"realisateur": ""}):
            with self.subTest(modifs=modifs), self.assertRaises(ValueError):
                film(**modifs)

    def test_annees(self):
        self.assertEqual(film(annee=1888).annee, 1888)
        self.assertEqual(film(annee=date.today().year).annee, date.today().year)
        for annee in (1887, date.today().year + 1, -5):
            with self.subTest(annee=annee), self.assertRaises(ValueError):
                film(annee=annee)

    def test_champ_manquant(self):
        with self.assertRaises(TypeError):
            Film("Inception", "Christopher Nolan", 2010)


class TestEstClassique(unittest.TestCase):
    def test_frontiere_2000(self):
        self.assertTrue(film(annee=1999).est_classique())
        self.assertFalse(film(annee=2000).est_classique())
        self.assertFalse(film(annee=2010).est_classique())
        self.assertTrue(film(annee=1936).est_classique())


class TestJson(unittest.TestCase):
    def test_to_json_complet(self):
        self.assertEqual(json.loads(film().to_json()),
                         {"titre": "Inception", "realisateur": "Christopher Nolan",
                          "annee": 2010, "note": 8.8})

    def test_unicode(self):
        self.assertIn("Amélie", film(titre="Amélie").to_json())

    def test_aller_retour(self):
        f = film(titre="Le Voyage de Chihiro", annee=2001, note=8.6)
        self.assertEqual(Film.from_json(f.to_json()), f)

    def test_from_json_invalide(self):
        valide = asdict(film())
        cas_value = ["", "{", "pas du json",
                     json.dumps({"titre": "X"}),
                     json.dumps(valide | {"duree": 148}),
                     json.dumps(valide | {"note": 42})]
        for texte in cas_value:
            with self.subTest(texte=texte), self.assertRaises(ValueError):
                Film.from_json(texte)
        for texte in ["null", "[]", "8.8", json.dumps(valide | {"note": "8.8"})]:
            with self.subTest(texte=texte), self.assertRaises(TypeError):
                Film.from_json(texte)
        with self.assertRaises(TypeError):
            Film.from_json(None)


class TestOrdre(unittest.TestCase):
    def test_tri_par_note_croissante(self):
        a, b, c = film(titre="A", note=9), film(titre="B", note=5.5), film(titre="C", note=7)
        self.assertEqual(sorted([a, b, c]), [b, c, a])
        self.assertEqual(max([a, b, c]), a)

    def test_operateurs(self):
        bas, haut = film(note=2), film(note=9)
        self.assertTrue(bas < haut and haut > bas and bas <= haut and haut >= bas)

    def test_egalite_de_note(self):
        a, b = film(titre="A"), film(titre="B")
        self.assertNotEqual(a, b)
        self.assertTrue(a < b)          # départagés par le titre
        self.assertFalse(a < a)

    def test_hash_coherent_avec_egalite(self):
        self.assertEqual(len({film(), film(), film(note=1)}), 2)

    def test_type_etranger(self):
        with self.assertRaises(TypeError):
            film() < 8.8


class TestFavoris(unittest.TestCase):
    def setUp(self):
        self.favoris = Favoris("Test")
        self.films = [film(titre="A", note=7, annee=1990),
                      film(titre="B", note=9, annee=2005),
                      film(titre="C", note=8, annee=1975)]
        for f in self.films:
            self.favoris.ajouter(f)

    def test_ajout(self):
        self.assertEqual(len(self.favoris), 3)
        with self.assertRaises(ValueError):
            self.favoris.ajouter(film(titre="A", note=7, annee=1990))
        with self.assertRaises(TypeError):
            self.favoris.ajouter({"titre": "pas un film"})

    def test_listes_independantes(self):
        self.assertEqual(len(Favoris()), 0)
        self.assertEqual(len(Favoris()), 0)

    def test_films_lecture_seule(self):
        with self.assertRaises(AttributeError):
            self.favoris.films.append(film())

    def test_retirer(self):
        self.assertEqual(self.favoris.retirer("b").titre, "B")
        self.assertEqual(len(self.favoris), 2)
        with self.assertRaises(KeyError):
            self.favoris.retirer("Z")

    def test_requetes(self):
        self.assertEqual([f.titre for f in self.favoris.meilleurs(2)], ["B", "C"])
        self.assertEqual([f.titre for f in self.favoris.classiques()], ["A", "C"])
        self.assertAlmostEqual(self.favoris.note_moyenne(), 8)
        self.assertIsNone(Favoris().note_moyenne())

    def test_json_plusieurs_films(self):
        donnees = json.loads(self.favoris.to_json())
        self.assertEqual(donnees["nom"], "Test")
        self.assertEqual([d["titre"] for d in donnees["films"]], ["A", "B", "C"])
        self.assertEqual(Favoris.from_json(self.favoris.to_json()), self.favoris)

    def test_json_vide(self):
        self.assertEqual(len(Favoris.from_json(Favoris().to_json())), 0)

    def test_json_favoris_invalide(self):
        for texte in ("[]", '{"nom": "X"}', '{"films": {}}'):
            with self.subTest(texte=texte), self.assertRaises(ValueError):
                Favoris.from_json(texte)
        doublon = json.dumps({"films": [asdict(self.films[0])] * 2})
        with self.assertRaises(ValueError):
            Favoris.from_json(doublon)

    def test_fichier(self):
        dossier = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, dossier)
        chemin = os.path.join(dossier, "favoris.json")
        self.favoris.sauvegarder(chemin)
        self.assertEqual(Favoris.charger(chemin), self.favoris)


if __name__ == "__main__":
    unittest.main()
