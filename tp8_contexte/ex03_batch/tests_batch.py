"""Tests de BatchProcessor : python3 -m unittest -v tests_batch"""
import os
import shutil
import tempfile
import unittest

from batch_processor import (BatchError, BatchProcessor, ErreurEcriture, ErreurLecture,
                             OperationInvalide, traitement_simule)


class BaseBatch(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dossier)
        self.journal = os.path.join(self.dossier, "journal.log")

    def csv(self, contenu, nom="ops.csv"):
        chemin = os.path.join(self.dossier, nom)
        with open(chemin, "w", encoding="utf-8", newline="") as f:
            f.write(contenu)
        return chemin

    def lignes_journal(self):
        with open(self.journal, encoding="utf-8") as f:
            return f.read().splitlines()

    def lot(self, contenu, **options):
        return BatchProcessor(self.csv(contenu), self.journal, **options)


class TestTraitement(BaseBatch):
    def test_lot_valide(self):
        with self.lot("addition;1;2\nmajuscules;abc\ninverser;xyz\n") as lot:
            rapport = lot.traiter()
        self.assertEqual([r for _, _, r in rapport.resultats], [3.0, "ABC", "zyx"])
        self.assertEqual(rapport.nb_erreurs, 0)
        self.assertTrue(lot.fichiers_fermes)

    def test_journal_debut_et_fin(self):
        with self.lot("addition;1;2\n") as lot:
            lot.traiter()
        lignes = self.lignes_journal()
        self.assertIn("DÉBUT DU LOT", lignes[0])
        self.assertIn("ligne 1 DÉBUT addition", lignes[1])
        self.assertIn("ligne 1 FIN -> 3.0", lignes[2])
        self.assertIn("FIN DU LOT : succès", lignes[3])
        self.assertTrue(all(l.startswith("[20") for l in lignes))

    def test_journal_en_ajout(self):
        for _ in range(2):
            with self.lot("afficher;x\n") as lot:
                lot.traiter()
        self.assertEqual(sum("DÉBUT DU LOT" in l for l in self.lignes_journal()), 2)

    def test_lignes_vides_et_commentaires(self):
        with self.lot("# commentaire\n\n  \nafficher;a\n;;\n") as lot:
            rapport = lot.traiter()
        self.assertEqual(rapport.nb_succes, 1)
        self.assertEqual(rapport.resultats[0][0], 4)       # vrai numéro de ligne

    def test_erreurs_de_ligne_n_arretent_pas_le_lot(self):
        with self.lot("division;1;0\ninconnue\naddition;a\nafficher;ok\n") as lot:
            rapport = lot.traiter()
        self.assertEqual(rapport.nb_erreurs, 3)
        self.assertEqual(rapport.nb_succes, 1)
        self.assertEqual(sum("ERREUR" in l for l in self.lignes_journal()), 3)

    def test_arreter_sur_erreur(self):
        lot = self.lot("afficher;a\ndivision;1;0\nafficher;b\n", arreter_sur_erreur=True)
        with self.assertRaises(OperationInvalide):
            with lot:
                lot.traiter()
        self.assertTrue(lot.fichiers_fermes)
        self.assertIn("ÉCHEC", self.lignes_journal()[-1])

    def test_guillemets_et_bom(self):
        chemin = os.path.join(self.dossier, "bom.csv")
        with open(chemin, "w", encoding="utf-8-sig") as f:
            f.write('afficher;"a;b"\n')
        with BatchProcessor(chemin, self.journal) as lot:
            self.assertEqual(lot.traiter().resultats[0][2], "a;b")

    def test_traitement_personnalise(self):
        with self.lot("x;1\ny;2\n", traitement=lambda op, args: op * 2) as lot:
            self.assertEqual([r for _, _, r in lot.traiter().resultats], ["xx", "yy"])

    def test_traiter_hors_with(self):
        with self.assertRaises(BatchError):
            self.lot("afficher;a\n").traiter()


class TestRobustesse(BaseBatch):
    def test_exception_pendant_le_traitement(self):
        def plante(op, args):
            raise RuntimeError("panne")
        lot = self.lot("afficher;a\n", traitement=plante)
        with self.assertRaises(RuntimeError):
            with lot:
                lot.traiter()
        self.assertTrue(lot.fichiers_fermes)
        self.assertIn("FIN DU LOT : ÉCHEC (RuntimeError: panne)", self.lignes_journal()[-1])

    def test_exception_dans_le_bloc_with(self):
        lot = self.lot("afficher;a\n")
        with self.assertRaises(KeyError):
            with lot:
                raise KeyError("hors traitement")
        self.assertTrue(lot.fichiers_fermes)

    def test_csv_absent_journal_ferme(self):
        lot = BatchProcessor(os.path.join(self.dossier, "absent.csv"), self.journal)
        with self.assertRaises(ErreurLecture) as ctx:
            with lot:
                self.fail("le bloc ne doit pas s'exécuter")
        self.assertIsInstance(ctx.exception.__cause__, FileNotFoundError)
        self.assertTrue(lot.fichiers_fermes)
        self.assertIn("ERREUR ouverture du CSV", self.lignes_journal()[-1])

    def test_journal_impossible_a_ouvrir(self):
        journal = os.path.join(self.dossier, "inexistant", "journal.log")
        with self.assertRaises(ErreurEcriture):
            with BatchProcessor(self.csv("afficher;a\n"), journal):
                pass

    def test_csv_non_utf8(self):
        chemin = os.path.join(self.dossier, "latin1.csv")
        with open(chemin, "wb") as f:
            f.write(b"afficher;\xe9t\xe9\n")
        lot = BatchProcessor(chemin, self.journal)
        with self.assertRaises(ErreurLecture):
            with lot:
                lot.traiter()
        self.assertTrue(lot.fichiers_fermes)

    def test_journal_ferme_en_cours_de_route(self):
        lot = self.lot("afficher;a\n")
        with self.assertRaises(ErreurEcriture):
            with lot:
                lot._journal.close()                 # simule une panne du disque
                lot.traiter()
        self.assertTrue(lot.fichiers_fermes)


class TestOperations(unittest.TestCase):
    def test_operations(self):
        self.assertEqual(traitement_simule("ADDITION", ["1,5", "2"]), 3.5)
        self.assertEqual(traitement_simule("multiplication", ["2", "3"]), 6.0)
        self.assertEqual(traitement_simule("division", ["9", "3"]), 3.0)
        self.assertEqual(traitement_simule("afficher", ["a", "b"]), "a b")

    def test_operations_invalides(self):
        for op, args in [("racine", ["4"]), ("addition", []), ("division", ["1"]),
                         ("division", ["1", "0"]), ("majuscules", ["a", "b"])]:
            with self.subTest(op=op, args=args), self.assertRaises(OperationInvalide):
                traitement_simule(op, args)


if __name__ == "__main__":
    unittest.main()
