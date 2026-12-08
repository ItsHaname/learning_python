"""Tests de l'exercice 3 : python3 -m unittest -v"""
import contextlib
import io
import unittest

from paiements import (CarteBancaire, Crypto, Paiement, PaiementInvalide,
                       PayPal, luhn_valide, traiter_paiements)

CARTE_TEST = "4111 1111 1111 1111"
WALLET_ETH = "0x52908400098527886E0F7030069857D2E4169EE7"


def exemples():
    return [CarteBancaire(49.99, CARTE_TEST, "123"),
            PayPal(15, "alice@example.com", "tok_12345678"),
            Crypto(250, WALLET_ETH, "ETH")]


class TestPayer(unittest.TestCase):
    def test_message_contient_montant_et_type(self):
        for paiement, montant, type_ in zip(exemples(), ("49.99", "15.00", "250.00"),
                                            ("Carte bancaire", "PayPal", "Crypto ETH")):
            with self.subTest(type_=type_):
                message = paiement.payer()
                self.assertIn(montant, message)
                self.assertIn(type_, message)
                self.assertIn(paiement.reference, message)

    def test_donnees_sensibles_masquees(self):
        carte, paypal, crypto = exemples()
        message = carte.payer() + repr(carte)
        self.assertNotIn("4111111111111111", message)
        self.assertNotIn("123)", message)
        self.assertIn("**** 1111", message)
        self.assertNotIn("tok_12345678", paypal.payer())
        self.assertNotIn(WALLET_ETH, crypto.payer())

    def test_double_paiement_refuse(self):
        carte = exemples()[0]
        carte.payer()
        self.assertTrue(carte.effectue)
        with self.assertRaises(RuntimeError):
            carte.payer()

    def test_references_uniques(self):
        refs = [p.reference for _ in range(10) for p in exemples()]
        self.assertEqual(len(set(refs)), len(refs))

    def test_substitution(self):
        for p in exemples():
            self.assertIsInstance(p, Paiement)


class TestTraiterPaiements(unittest.TestCase):
    def test_collection_heterogene(self):
        tampon = io.StringIO()
        with contextlib.redirect_stdout(tampon):
            confirmations = traiter_paiements(exemples())
        self.assertEqual(len(confirmations), 3)
        self.assertEqual(tampon.getvalue().count("accepté"), 3)

    def test_un_echec_n_arrete_pas_les_autres(self):
        paiements = exemples()
        paiements[0].payer()                     # déjà payé -> échec
        with contextlib.redirect_stdout(io.StringIO()) as sortie:
            confirmations = traiter_paiements(paiements)
        self.assertEqual(len(confirmations), 2)
        self.assertIn("ÉCHEC", sortie.getvalue())

    def test_duck_typing(self):
        class FauxPaiement:                      # n'hérite pas de Paiement
            def payer(self):
                return "faux : accepté"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(traiter_paiements([FauxPaiement()]), ["faux : accepté"])


class TestValidation(unittest.TestCase):
    def test_paiement_abstrait(self):
        with self.assertRaises(TypeError):
            Paiement(10)

    def test_montant(self):
        for montant in (0, -5, float("inf"), float("nan"), 10.001):
            with self.assertRaises(PaiementInvalide):
                PayPal(montant, "a@b.com", "tok_12345678")
        for montant in ("10", True, None):
            with self.assertRaises(PaiementInvalide):
                PayPal(montant, "a@b.com", "tok_12345678")

    def test_luhn(self):
        for numero in ("4111111111111111", "5555555555554444", "378282246310005"):
            self.assertTrue(luhn_valide(numero))
        self.assertFalse(luhn_valide("4111111111111112"))
        with self.assertRaises(PaiementInvalide):
            CarteBancaire(10, "4111 1111 1111 1112", "123")

    def test_carte(self):
        with self.assertRaises(PaiementInvalide):
            CarteBancaire(10, "4111", "123")
        with self.assertRaises(PaiementInvalide):
            CarteBancaire(10, CARTE_TEST, "12")
        with self.assertRaises(PaiementInvalide):
            CarteBancaire(10, CARTE_TEST, "12a")

    def test_paypal(self):
        with self.assertRaises(PaiementInvalide):
            PayPal(10, "pas-un-email", "tok_12345678")
        with self.assertRaises(PaiementInvalide):
            PayPal(10, "a@b.com", "court")

    def test_crypto(self):
        self.assertEqual(Crypto(10, WALLET_ETH, "eth").reseau, "ETH")
        with self.assertRaises(PaiementInvalide):
            Crypto(10, WALLET_ETH, "DOGE")
        with self.assertRaises(PaiementInvalide):
            Crypto(10, "abc", "BTC")


if __name__ == "__main__":
    unittest.main()
