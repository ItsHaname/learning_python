"""Tests du TP3 : python3 -m unittest -v (depuis ce dossier)."""
import contextlib
import io
import os
import tempfile
import unittest

from ex01_employes import Developpeur, Employe, Manager, masse_salariale
from ex02_bibliotheque import Bibliotheque, Document, Livre, Magazine


def sortie(fonction):
    tampon = io.StringIO()
    with contextlib.redirect_stdout(tampon):
        fonction()
    return tampon.getvalue()


class TestEmployes(unittest.TestCase):
    def test_resultat_attendu(self):
        personnes = [Employe("Alice", 2000), Manager("Bob", 2500, 800),
                     Developpeur("Charlie", 2200, "Python")]
        self.assertEqual([str(p) for p in personnes],
                         ["Alice gagne 2000 €", "Bob gagne 3300 €", "Charlie gagne 2700 €"])

    def test_bonus_developpeur(self):
        self.assertEqual(Developpeur("D", 2000, "Java").salaire_total(), 2300)
        self.assertEqual(Developpeur("D", 2000, "python").salaire_total(), 2500)

    def test_heritage(self):
        m = Manager("Bob", 2500, 800)
        self.assertIsInstance(m, Employe)
        self.assertEqual(m.nom, "Bob")             # attribut initialisé par super()
        self.assertEqual(m.salaire_base, 2500)
        self.assertFalse(isinstance(Employe("A", 1), Manager))

    def test_masse_salariale(self):
        self.assertEqual(masse_salariale([Employe("A", 2000), Manager("B", 2500, 800)]), 5300)

    def test_validation(self):
        with self.assertRaises(ValueError):
            Employe("", 2000)
        with self.assertRaises(ValueError):
            Employe("A", -1)
        with self.assertRaises(TypeError):
            Manager("B", 2500, "800")
        with self.assertRaises(ValueError):
            Developpeur("C", 2000, " ")
        with self.assertRaises(AttributeError):
            Employe("A", 1).nom = "Z"              # nom en lecture seule


class TestBibliotheque(unittest.TestCase):
    def setUp(self):
        self.docs = [Livre("1984", 1949, "George Orwell"),
                     Magazine("Science & Vie", 2023, 456),
                     Livre("Le Petit Prince", 1943, "Antoine de Saint-Exupéry")]
        self.biblio = Bibliotheque(self.docs)

    def test_resultat_attendu(self):
        texte = sortie(lambda: [d.afficher() for d in self.docs])
        self.assertEqual(texte, "Livre: 1984 par George Orwell (1949)\n"
                                "Magazine: Science & Vie No. 456 (2023)\n"
                                "Livre: Le Petit Prince par Antoine de Saint-Exupéry (1943)\n")

    def test_document_de_base(self):
        self.assertEqual(sortie(Document("Notes", 2020).afficher), "Notes (2020)\n")

    def test_est_recent(self):
        self.assertTrue(self.docs[1].est_recent(annee_reference=2026))
        self.assertFalse(self.docs[0].est_recent(annee_reference=2026))
        self.assertTrue(self.docs[0].est_recent(nb_annees=100, annee_reference=2026))

    def test_rechercher(self):
        self.assertEqual(self.biblio.rechercher("prince"), [self.docs[2]])
        self.assertEqual(self.biblio.rechercher("1984"), [self.docs[0]])
        self.assertEqual(self.biblio.rechercher("inconnu"), [])
        with self.assertRaises(TypeError):
            self.biblio.ajouter("pas un document")

    def test_json_aller_retour(self):
        copie = Bibliotheque.from_json(self.biblio.to_json())
        self.assertEqual(list(copie), self.docs)
        self.assertEqual([type(d) for d in copie], [Livre, Magazine, Livre])

    def test_json_fichier(self):
        chemin = os.path.join(tempfile.mkdtemp(), "b.json")
        self.biblio.sauvegarder(chemin)
        self.assertEqual(list(Bibliotheque.charger(chemin)), self.docs)

    def test_json_type_inconnu(self):
        with self.assertRaises(ValueError):
            Document.from_dict({"type": "DVD", "titre": "X", "annee": 2000})

    def test_validation(self):
        with self.assertRaises(ValueError):
            Livre("", 2000, "A")
        with self.assertRaises(TypeError):
            Livre("T", "2000", "A")
        with self.assertRaises(ValueError):
            Magazine("M", 2000, 0)
        with self.assertRaises(ValueError):
            Document("Futur", 3000)


if __name__ == "__main__":
    unittest.main()
