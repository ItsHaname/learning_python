"""Tests du TP7 : python3 -m unittest -v"""
import contextlib
import io
import json
import re
import unittest
import xml.etree.ElementTree as ET

from ex01_document import Document, Historisable, Serializable, Validable
from ex02_contrat import Client, Commande, Contrat
from ex03_taches import Projet, Tache


def capturer(fonction, *args):
    sortie = io.StringIO()
    with contextlib.redirect_stdout(sortie):
        resultat = fonction(*args)
    return sortie.getvalue(), resultat


def silencieux():
    return contextlib.redirect_stdout(io.StringIO())


DATE = r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{6}"


class TestExercice1(unittest.TestCase):
    def test_sortie_attendue(self):
        sortie, _ = capturer(Document("Rapport", "Contenu important").sauvegarder)
        self.assertRegex(sortie, rf"^\[LOG\] Action à {DATE}\n"
                                 r"Validation OK\n"
                                 r"Document 'Rapport' sauvegardé\.\n$")

    def test_titre_manquant(self):
        for titre in ("", "   ", None):
            with self.subTest(titre=titre), silencieux(), \
                    self.assertRaisesRegex(ValueError, "Titre manquant"):
                Document(titre, "x").sauvegarder()

    def test_composition(self):
        doc = Document("R", "C")
        for mixin in (Validable, Serializable, Historisable):
            self.assertIsInstance(doc, mixin)

    def test_to_json(self):
        self.assertEqual(json.loads(Document("Été", "à faire").to_json()),
                         {"titre": "Été", "contenu": "à faire"})
        self.assertIn("Été", Document("Été", "x").to_json())

    def test_historique(self):
        doc = Document("R", "C")
        with silencieux():
            doc.sauvegarder()
        doc.modifier("C2")
        self.assertEqual([a for _, a in doc.historique],
                         ["création", "sauvegarde", "modification du contenu"])
        doc.historique.clear()                    # copie : l'original est intact
        self.assertEqual(len(doc.historique), 3)

    def test_methode_abstraite(self):
        class SansToDict(Serializable):
            pass
        with self.assertRaises(TypeError):
            SansToDict()


class TestExercice2(unittest.TestCase):
    def test_sortie_attendue(self):
        c = Contrat(1, "Initial")
        sortie, _ = capturer(c.modifier, "Révisé")
        self.assertRegex(sortie, rf"^\[Journal\] {DATE}: Modification du contrat 1\n$")
        self.assertEqual(c.to_json(), '{"id": 1, "description": "Révisé"}')

    def test_historique_non_serialise_et_sans_recursion(self):
        c = Contrat(1, "A")
        with silencieux():
            c.modifier("B")
            c.modifier("C")
        self.assertEqual([etat for _, etat in c.historique],
                         [{"id": 1, "description": "A"}, {"id": 1, "description": "B"}])
        self.assertNotIn("historique", c.to_json())

    def test_from_json(self):
        c = Contrat.from_json('{"id": 7, "description": "Bail"}')
        self.assertEqual((c.id, c.description), (7, "Bail"))
        for texte in ('{"id": 7}', '{"id": 7, "description": "x", "prix": 3}', "[1]"):
            with self.subTest(texte=texte), self.assertRaises(ValueError):
                Contrat.from_json(texte)

    def test_restaurer(self):
        c = Contrat(1, "A")
        with silencieux():
            c.modifier("B")
        c.restaurer()
        self.assertEqual(c.description, "A")

    def test_horodatable(self):
        client = Client(1, "Alice", "a@example.com")
        self.assertEqual(client.cree_le, client.modifie_le)
        with silencieux():
            client.changer_email("b@example.com")
        self.assertGreaterEqual(client.modifie_le, client.cree_le)
        self.assertNotIn("cree_le", client.to_json())

    def test_commande(self):
        commande = Commande(1, 1, 10.0)
        with silencieux():
            for _ in range(3):
                commande.avancer()
        self.assertEqual(commande.statut, "livrée")
        self.assertEqual(len(commande.historique), 3)
        with self.assertRaises(ValueError):
            commande.avancer()

    def test_csv(self):
        csv_texte = Client.to_csv([Client(1, "A", "a@x.fr"), Client(2, "B ; C", "b@x.fr")])
        self.assertEqual(csv_texte, 'id;nom;email\n1;A;a@x.fr\n2;"B ; C";b@x.fr\n')
        self.assertEqual(Client.to_csv([]), "")

    def test_xml_echappe(self):
        xml = Client(1, "<b>Tom & Jerry</b>", "t@x.fr").to_xml()
        racine = ET.fromstring(xml)                     # XML bien formé
        self.assertEqual(racine.tag, "client")
        self.assertEqual(racine.find("nom").text, "<b>Tom & Jerry</b>")


class TestExercice3(unittest.TestCase):
    def nouvelle(self, *args):
        with silencieux():
            return Tache(*args)

    def test_creation_journalisee(self):
        sortie, tache = capturer(Tache, "Écrire", "brouillon")
        self.assertIn("création", sortie)
        self.assertIn("Écrire", sortie)
        self.assertRegex(sortie, r"^\[\d{4}-\d{2}-\d{2} ")
        self.assertIsNotNone(tache.date_creation)

    def test_titre_obligatoire(self):
        for titre in ("", "   ", None, 42):
            with self.subTest(titre=titre), silencieux(), self.assertRaises(ValueError):
                Tache(titre)

    def test_titre_toujours_valide(self):
        tache = self.nouvelle("T")
        with self.assertRaises(ValueError):
            tache.titre = ""
        self.assertEqual(tache.titre, "T")

    def test_mettre_a_jour_historise_et_journalise(self):
        tache = self.nouvelle("T", "v1")
        sortie, modifie = capturer(tache.mettre_a_jour, "v2")
        self.assertTrue(modifie)
        self.assertIn("modification", sortie)
        with silencieux():
            tache.mettre_a_jour("v3")
        self.assertEqual([v for _, v in tache.historique()], ["v1", "v2"])
        self.assertEqual(tache.description, "v3")

    def test_mise_a_jour_identique(self):
        tache = self.nouvelle("T", "v1")
        sortie, modifie = capturer(tache.mettre_a_jour, "v1")
        self.assertFalse(modifie)
        self.assertIn("inchangée", sortie)
        self.assertEqual(tache.historique(), [])

    def test_echec_ni_archive_ni_journalise(self):
        tache = self.nouvelle("T", "v1")
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie), self.assertRaises(TypeError):
            tache.mettre_a_jour(None)
        self.assertEqual(sortie.getvalue(), "")
        self.assertEqual(tache.historique(), [])
        self.assertEqual(tache.description, "v1")

    def test_affectation_directe_aussi_historisee(self):
        tache = self.nouvelle("T", "v1")
        with silencieux():
            tache.description = "v2"
        self.assertEqual(len(tache.historique()), 1)

    def test_afficher_historique(self):
        tache = self.nouvelle("T", "v1")
        with silencieux():
            tache.mettre_a_jour("v2")
        sortie, _ = capturer(tache.afficher_historique)
        self.assertIn("'v1'", sortie)
        self.assertIn("actuelle  'v2'", sortie)
        sortie, _ = capturer(self.nouvelle("U").afficher_historique)
        self.assertIn("aucune modification", sortie)

    def test_historique_lecture_seule(self):
        tache = self.nouvelle("T", "v1")
        with silencieux():
            tache.mettre_a_jour("v2")
        tache.historique().clear()
        self.assertEqual(len(tache.historique()), 1)

    def test_date_creation_lecture_seule(self):
        with self.assertRaises(AttributeError):
            self.nouvelle("T").date_creation = None

    def test_pas_d_heritage_metier(self):
        bases = [c.__name__ for c in Tache.__bases__]
        self.assertTrue(all(nom.endswith("Mixin") for nom in bases), bases)

    def test_mixins_reutilises(self):
        with silencieux():
            projet = Projet("P")
        self.assertFalse(hasattr(projet, "historique"))
        with self.assertRaises(ValueError):
            projet.nom = " "


if __name__ == "__main__":
    unittest.main()
