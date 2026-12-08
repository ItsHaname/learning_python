"""Tests unitaires de csv_reader : python3 -m unittest -v tests_csv"""
import logging
import os
import shutil
import tempfile
import unittest

from csv_reader import (CsvException, FichierIntrouvableException,
                        LigneInvalideException, PrixNegatifException,
                        charger_csv)


class BaseCsv(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dossier)

    def ecrire(self, contenu, nom="articles.csv", encodage="utf-8"):
        chemin = os.path.join(self.dossier, nom)
        with open(chemin, "w", encoding=encodage, newline="") as f:
            f.write(contenu)
        return chemin


# --- Les 4 jeux de tests recommandés par l'énoncé ---------------------------
class TestJeuxRecommandes(BaseCsv):
    def test_csv_valide_trois_articles(self):
        chemin = self.ecrire("1;Clavier;49.90\n2;Souris;19.99\n3;Écran;229\n")
        self.assertEqual(charger_csv(chemin), [
            {"id": 1, "nom": "Clavier", "prix": 49.90},
            {"id": 2, "nom": "Souris", "prix": 19.99},
            {"id": 3, "nom": "Écran", "prix": 229.0},
        ])

    def test_fichier_absent(self):
        with self.assertRaises(FichierIntrouvableException) as ctx:
            charger_csv(os.path.join(self.dossier, "absent.csv"))
        self.assertIn("absent.csv", str(ctx.exception))

    def test_prix_texte(self):
        chemin = self.ecrire("1;Clavier;49.90\n2;Souris;abc\n")
        with self.assertRaises(LigneInvalideException) as ctx:
            charger_csv(chemin)
        self.assertEqual(ctx.exception.numero_ligne, 2)
        self.assertIn("abc", str(ctx.exception))
        self.assertIsInstance(ctx.exception.__cause__, ValueError)

    def test_prix_negatif(self):
        chemin = self.ecrire("1;Clavier;-3.5\n")
        with self.assertRaises(PrixNegatifException) as ctx:
            charger_csv(chemin)
        self.assertEqual(ctx.exception.numero_ligne, 1)


# --- Format des lignes ----------------------------------------------------------
class TestFormat(BaseCsv):
    def test_lignes_vides_ignorees(self):
        chemin = self.ecrire("\n1;A;1\n\n   \n2;B;2\n\n")
        self.assertEqual([a["id"] for a in charger_csv(chemin)], [1, 2])

    def test_numero_de_ligne_compte_les_lignes_vides(self):
        chemin = self.ecrire("1;A;1\n\n\n2;B;x\n")
        with self.assertRaises(LigneInvalideException) as ctx:
            charger_csv(chemin)
        self.assertEqual(ctx.exception.numero_ligne, 4)

    def test_fichier_vide(self):
        self.assertEqual(charger_csv(self.ecrire("")), [])

    def test_entete_acceptee(self):
        chemin = self.ecrire("ID ; Nom ; Prix\n1;A;1\n")
        self.assertEqual(len(charger_csv(chemin)), 1)

    def test_entete_ailleurs_qu_en_premiere_ligne(self):
        with self.assertRaises(LigneInvalideException):
            charger_csv(self.ecrire("1;A;1\nid;nom;prix\n"))

    def test_colonne_manquante(self):
        with self.assertRaises(LigneInvalideException):
            charger_csv(self.ecrire("1;Clavier\n"))

    def test_colonne_en_trop(self):
        with self.assertRaises(LigneInvalideException):
            charger_csv(self.ecrire("1;Clavier;10;rouge\n"))

    def test_mauvais_separateur(self):
        with self.assertRaises(LigneInvalideException):
            charger_csv(self.ecrire("1,Clavier,10\n"))

    def test_espaces_supprimes(self):
        article = charger_csv(self.ecrire(" 7 ;  Câble USB ; 4.5 \n"))[0]
        self.assertEqual(article, {"id": 7, "nom": "Câble USB", "prix": 4.5})

    def test_nom_avec_point_virgule_entre_guillemets(self):
        article = charger_csv(self.ecrire('1;"Lot ; 3 stylos";2.5\n'))[0]
        self.assertEqual(article["nom"], "Lot ; 3 stylos")

    def test_bom_excel(self):
        chemin = self.ecrire("id;nom;prix\n1;A;1\n", encodage="utf-8-sig")
        self.assertEqual(charger_csv(chemin)[0]["id"], 1)


# --- Validation des valeurs --------------------------------------------------------
class TestValeurs(BaseCsv):
    def test_virgule_decimale(self):
        self.assertEqual(charger_csv(self.ecrire("1;A;12,50\n"))[0]["prix"], 12.5)

    def test_prix_zero_refuse(self):
        with self.assertRaises(PrixNegatifException):
            charger_csv(self.ecrire("1;A;0\n"))

    def test_prix_non_fini_refuse(self):
        for prix in ("nan", "inf", "-inf"):
            with self.subTest(prix=prix), self.assertRaises(LigneInvalideException):
                charger_csv(self.ecrire(f"1;A;{prix}\n"))

    def test_prix_vide(self):
        with self.assertRaises(LigneInvalideException):
            charger_csv(self.ecrire("1;A;\n"))

    def test_id_invalide(self):
        for ligne in ("x;A;1", "1.5;A;1", "-1;A;1", "0;A;1"):
            with self.subTest(ligne=ligne), self.assertRaises(LigneInvalideException):
                charger_csv(self.ecrire(ligne + "\n"))

    def test_id_en_double(self):
        with self.assertRaises(LigneInvalideException) as ctx:
            charger_csv(self.ecrire("1;A;1\n1;B;2\n"))
        self.assertIn("ligne 1", str(ctx.exception))

    def test_nom_vide(self):
        with self.assertRaises(LigneInvalideException):
            charger_csv(self.ecrire("1;  ;1\n"))


# --- Hiérarchie, erreurs système, journal ------------------------------------------
class TestRobustesse(BaseCsv):
    def test_hierarchie(self):
        for classe in (FichierIntrouvableException, LigneInvalideException,
                       PrixNegatifException):
            self.assertTrue(issubclass(classe, CsvException))
        self.assertTrue(issubclass(CsvException, Exception))

    def test_un_seul_except_suffit(self):
        for contenu in ("1;A;abc\n", "1;A;-1\n"):
            with self.assertRaises(CsvException):
                charger_csv(self.ecrire(contenu))

    def test_dossier_au_lieu_d_un_fichier(self):
        with self.assertRaises(FichierIntrouvableException):
            charger_csv(self.dossier)

    def test_fichier_non_utf8(self):
        chemin = os.path.join(self.dossier, "binaire.csv")
        with open(chemin, "wb") as f:
            f.write(b"1;\xff\xfe;1\n")
        with self.assertRaises(CsvException):
            charger_csv(chemin)

    def test_anomalie_journalisee(self):
        chemin = self.ecrire("1;A;-2\n")
        with self.assertLogs("csv_reader", level=logging.ERROR) as journal:
            with self.assertRaises(PrixNegatifException):
                charger_csv(chemin)
        self.assertIn("PrixNegatifException", journal.output[0])

    def test_aucun_print(self):
        import contextlib
        import io
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            charger_csv(self.ecrire("1;A;1\n"))
            with self.assertRaises(CsvException):
                charger_csv(self.ecrire("1;A;x\n"))
        self.assertEqual(sortie.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
