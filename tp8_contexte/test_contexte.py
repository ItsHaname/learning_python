"""Tests des exercices 1 et 2 : python3 -m unittest -v test_contexte"""
import contextlib
import io
import shutil
import tempfile
import time
import unittest
from contextlib import ExitStack
from pathlib import Path

from ex01_fichiers_temporaires import (Reprise, TempFileWriter, executer_avec_reprises,
                                       journalise, ouvrir_plusieurs, temp_file,
                                       transaction_sqlite)
from ex02_connexions import (ConnectionManager, ConnexionFermeeError, Logger,
                             traiter_en_parallele)


def silencieux():
    return contextlib.redirect_stdout(io.StringIO())


class AvecDossier(unittest.TestCase):
    def setUp(self):
        self.dossier = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dossier)


class TestPartie1et2(AvecDossier):
    def verifier_cycle(self, fabrique):
        with fabrique() as f:
            f.write("ligne\n")
            chemin = Path(f.name)
            self.assertTrue(chemin.exists())
        self.assertTrue(f.closed)
        self.assertFalse(chemin.exists())

    def test_temp_file_writer(self):
        self.verifier_cycle(lambda: TempFileWriter(dossier=self.dossier))

    def test_temp_file(self):
        self.verifier_cycle(lambda: temp_file(dossier=self.dossier))

    def test_nettoyage_meme_en_cas_d_erreur(self):
        for fabrique in (lambda: TempFileWriter(dossier=self.dossier),
                         lambda: temp_file(dossier=self.dossier)):
            with self.subTest(fabrique=fabrique):
                with self.assertRaises(ValueError):
                    with fabrique() as f:
                        raise ValueError("boum")
                self.assertTrue(f.closed)
                self.assertEqual(list(self.dossier.iterdir()), [])

    def test_ne_touche_pas_au_dossier_courant(self):
        existant = self.dossier / "temp.txt"
        existant.write_text("précieux")
        with TempFileWriter(dossier=self.dossier) as f:
            f.write("x")
        self.assertEqual(existant.read_text(), "précieux")

    def test_suppression_par_le_bloc_toleree(self):
        with temp_file(dossier=self.dossier) as f:
            Path(f.name).unlink()


class TestPartie3(AvecDossier):
    def test_tous_ecrits_et_fermes(self):
        chemins = [self.dossier / n for n in "abc"]
        with ouvrir_plusieurs(chemins) as fichiers:
            for f in fichiers:
                f.write("test\n")
        self.assertTrue(all(f.closed for f in fichiers))
        self.assertEqual([p.read_text() for p in chemins], ["test\n"] * 3)

    def test_echec_d_ouverture_referme_les_precedents(self):
        ouverts = []
        original = open

        def espion(*args, **kwargs):
            f = original(*args, **kwargs)
            ouverts.append(f)
            return f

        import builtins
        builtins.open = espion
        try:
            with self.assertRaises(FileNotFoundError):
                with ouvrir_plusieurs([self.dossier / "a", self.dossier / "x" / "b"]):
                    pass
        finally:
            builtins.open = original
        self.assertEqual(len(ouverts), 1)
        self.assertTrue(ouverts[0].closed)


class TestExtensionsEx1(AvecDossier):
    def test_journalise(self):
        lignes = []
        with self.assertRaises(KeyError):
            with journalise("res", temp_file(dossier=self.dossier), lignes.append):
                raise KeyError("k")
        self.assertIn("ouverture", lignes[0])
        self.assertIn("erreur", lignes[1])
        self.assertIn("fermeture", lignes[2])

    def test_transaction_commit_et_rollback(self):
        base = self.dossier / "t.db"
        with transaction_sqlite(base) as db:
            db.execute("CREATE TABLE t (x)")
            db.execute("INSERT INTO t VALUES (1)")
        with self.assertRaises(RuntimeError):
            with transaction_sqlite(base) as db:
                db.execute("INSERT INTO t VALUES (2)")
                raise RuntimeError
        with transaction_sqlite(base) as db:
            self.assertEqual(db.execute("SELECT x FROM t").fetchall(), [(1,)])
        import sqlite3
        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")                       # connexion fermée

    def test_reprise(self):
        with Reprise(ZeroDivisionError) as r:
            1 / 0
        self.assertIsInstance(r.erreur, ZeroDivisionError)
        with self.assertRaises(KeyError):                # autre type : remonte
            with Reprise(ZeroDivisionError):
                raise KeyError

    def test_executer_avec_reprises(self):
        compteur = {"n": 0}

        def deux_echecs():
            compteur["n"] += 1
            if compteur["n"] < 3:
                raise ConnectionError
            return "ok"

        self.assertEqual(executer_avec_reprises(deux_echecs, 3, journal=lambda m: None), "ok")
        with self.assertRaises(RuntimeError):
            executer_avec_reprises(lambda: 1 / 0, 2, journal=lambda m: None)


class TestConnexions(AvecDossier):
    def test_cycle(self):
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            with ConnectionManager("S") as c:
                self.assertTrue(c.connecte)
        self.assertFalse(c.connecte)
        self.assertRegex(sortie.getvalue(), r"\[.+\] Connexion à S établie\.\n\[.+\] Déconnexion de S\.\n")

    def test_erreur_signalee_et_propagee(self):
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie), self.assertRaises(RuntimeError):
            with ConnectionManager("Base Y") as c:
                raise RuntimeError("Erreur de traitement")
        self.assertFalse(c.connecte)
        self.assertIn("Erreur détectée : RuntimeError — Erreur de traitement", sortie.getvalue())

    def test_exitstack_ferme_tout_en_ordre_inverse(self):
        ordre = []
        with silencieux(), self.assertRaises(RuntimeError):
            with ExitStack() as stack:
                log = stack.enter_context(open(self.dossier / "log.txt", "a"))
                stack.callback(ordre.append, "log fermé")
                conn = stack.enter_context(ConnectionManager("B"))
                stack.callback(ordre.append, "connexion fermée")
                raise RuntimeError
        self.assertTrue(log.closed)
        self.assertFalse(conn.connecte)
        self.assertEqual(ordre, ["connexion fermée", "log fermé"])

    def test_envoyer_hors_connexion(self):
        with silencieux():
            with ConnectionManager("S") as c:
                self.assertIn("ping", c.envoyer("ping"))
            with self.assertRaises(ConnexionFermeeError):
                c.envoyer("ping")

    def test_echec_connexion(self):
        with silencieux(), self.assertRaises(ConnectionError):
            with ConnectionManager("S", echec_connexion=True):
                self.fail("le bloc ne doit pas s'exécuter")

    def test_logger_fichier_horodate(self):
        chemin = self.dossier / "log.txt"
        with Logger(chemin, echo=False) as logger:
            with ConnectionManager("CRM", logger) as crm:
                crm.envoyer("clients")
        lignes = chemin.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lignes), 3)
        self.assertTrue(all(l.startswith("[20") for l in lignes))
        self.assertIn("envoyer('clients')", lignes[1])

    def test_parallele(self):
        with Logger(None, echo=False) as logger:
            debut = time.perf_counter()
            resultats = traiter_en_parallele(["A", "B", "C", "D"], "x", logger, latence=0.2)
            duree = time.perf_counter() - debut
        self.assertEqual([r.split()[0] for r in resultats], ["A", "B", "C", "D"])
        self.assertLess(duree, 0.6)          # séquentiel : 0.8 s


if __name__ == "__main__":
    unittest.main()
