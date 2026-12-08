"""Tests des exercices 1 et 2 : python3 -m unittest -v test_ex01_ex02"""
import contextlib
import io
import logging
import unittest

from ex01_compte_bancaire import (CompteBancaire, MontantInvalideException,
                                  MontantNegatifException, SoldeInsuffisantException,
                                  TransactionException)
from ex02_reservation import (CapaciteDepasseeException, Evenement,
                              NombreInvalideException, NomClientInvalideException,
                              ReservationException, ReservationIntrouvableException)


def silencieux():
    return contextlib.redirect_stdout(io.StringIO())


class TestCompte(unittest.TestCase):
    def test_resultat_attendu(self):
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            try:
                compte = CompteBancaire("Alice", 100)
                compte.afficher()
                compte.retirer(150)
            except SoldeInsuffisantException as e:
                print("Erreur:", e)
        self.assertEqual(sortie.getvalue(),
                         "Compte: Alice, Solde: 100€\nErreur: Solde insuffisant pour ce retrait.\n")

    def test_solde_intact_apres_erreur(self):
        compte = CompteBancaire("A", 100)
        with self.assertRaises(SoldeInsuffisantException) as ctx:
            compte.retirer(150)
        self.assertEqual(compte.solde, 100)
        self.assertEqual(ctx.exception.manque, 50)

    def test_depot_negatif(self):
        compte = CompteBancaire("A", 100)
        for montant in (-5, 0):
            with self.assertRaises(MontantNegatifException):
                compte.deposer(montant)
        with self.assertRaises(MontantInvalideException):
            compte.deposer("10")
        self.assertEqual(compte.solde, 100)

    def test_hierarchie(self):
        self.assertTrue(issubclass(MontantNegatifException, MontantInvalideException))
        for classe in (SoldeInsuffisantException, MontantInvalideException):
            self.assertTrue(issubclass(classe, TransactionException))

    def test_virement_annule(self):
        compte = CompteBancaire("A", 100)
        with self.assertRaises(TransactionException) as ctx:
            compte.virer(object(), 40)
        self.assertEqual(compte.solde, 100)
        self.assertIsInstance(ctx.exception.__cause__, AttributeError)

    def test_erreur_journalisee(self):
        with self.assertLogs("banque", level=logging.ERROR) as journal:
            with self.assertRaises(SoldeInsuffisantException):
                CompteBancaire("A", 10).retirer(20)
        self.assertIn("SoldeInsuffisantException", journal.output[0])


class TestReservation(unittest.TestCase):
    def test_resultat_attendu(self):
        with self.assertRaisesRegex(NomClientInvalideException, "^Nom du client requis.$"):
            Evenement("Concert", 5).reserver("", 2)

    def test_validation(self):
        ev = Evenement("Concert", 5)
        with self.assertRaises(NomClientInvalideException):
            ev.reserver("   ", 1)
        for nb in (0, -1, "2", True):
            with self.assertRaises(NombreInvalideException):
                ev.reserver("A", nb)
        with self.assertRaises(CapaciteDepasseeException):
            ev.reserver("A", 6)
        self.assertEqual(ev.places_reservees, 0)

    def test_capacite(self):
        ev = Evenement("Concert", 5)
        with silencieux():
            ev.reserver("A", 3)
        with self.assertRaises(CapaciteDepasseeException) as ctx:
            ev.reserver("B", 3)
        self.assertEqual(ctx.exception.places_restantes, 2)
        self.assertIsInstance(ctx.exception, ReservationException)

    def test_identifiants_uniques(self):
        ev = Evenement("Concert", 100)
        with silencieux():
            ids = [ev.reserver(f"C{i}", 1).identifiant for i in range(20)]
        self.assertEqual(len(set(ids)), 20)

    def test_file_attente(self):
        ev = Evenement("Concert", 5)
        with silencieux():
            r = ev.reserver_ou_attendre("A", 4)
            self.assertIsNone(ev.reserver_ou_attendre("B", 3))
            self.assertIsNone(ev.reserver_ou_attendre("C", 1))   # attend derrière B
            self.assertEqual(len(ev.file_attente), 2)
            servies = ev.annuler(r.identifiant)
        self.assertEqual([s.client for s in servies], ["B", "C"])
        self.assertEqual(ev.places_reservees, 4)
        self.assertEqual(ev.file_attente, ())

    def test_file_attente_refuse_demande_impossible(self):
        with self.assertRaises(CapaciteDepasseeException):
            Evenement("Concert", 5).reserver_ou_attendre("A", 6)

    def test_annuler_inconnue(self):
        with self.assertRaises(ReservationIntrouvableException):
            Evenement("Concert", 5).annuler("R-0000")

    def test_toutes_les_tentatives_journalisees(self):
        ev = Evenement("Concert", 5)
        with self.assertLogs("reservation", level=logging.INFO) as journal, silencieux():
            ev.reserver("A", 1)
            with self.assertRaises(ReservationException):
                ev.reserver("", 1)
        self.assertIn("OK", journal.output[0])
        self.assertIn("ÉCHEC", journal.output[1])


if __name__ == "__main__":
    unittest.main()
