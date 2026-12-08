"""Tests de l'exercice 2 (extension 3) : python3 -m unittest -v"""
import math
import unittest

from ex02_formes import (Carre, CarreColore, Cercle, CercleColore, Forme,
                         Rectangle, Triangle, aire_totale)


class TestAires(unittest.TestCase):
    def test_cercle(self):
        self.assertAlmostEqual(Cercle(3).aire(), 9 * math.pi)
        self.assertAlmostEqual(Cercle(0.5).aire(), math.pi / 4)

    def test_rectangle(self):
        self.assertEqual(Rectangle(4, 5).aire(), 20)

    def test_triangle(self):
        self.assertEqual(Triangle(6, 2).aire(), 6)

    def test_carre(self):
        self.assertEqual(Carre(4).aire(), 16)
        self.assertEqual(Carre(4).cote, 4)

    def test_aire_totale(self):
        self.assertAlmostEqual(aire_totale([Rectangle(4, 5), Triangle(6, 2), Carre(1)]), 27)


class TestAffichage(unittest.TestCase):
    def test_resultat_attendu(self):
        self.assertEqual([str(f) for f in (Cercle(3), Rectangle(4, 5), Triangle(6, 2))],
                         ["Cercle – aire : 28.27", "Rectangle – aire : 20.00",
                          "Triangle – aire : 6.00"])

    def test_couleur(self):
        f = CercleColore(1, couleur="rouge")
        self.assertIsInstance(f, Cercle)
        self.assertEqual(f.couleur, "rouge")
        self.assertIn("\033[31m", str(f))
        self.assertIn("aire : 3.14", str(f))
        self.assertEqual(CarreColore(2, couleur="vert").aire(), 4)
        with self.assertRaises(ValueError):
            CercleColore(1, couleur="violet")


class TestContraintes(unittest.TestCase):
    def test_forme_abstraite(self):
        with self.assertRaises(TypeError):
            Forme()

    def test_carre_cotes_egaux(self):
        self.assertIsInstance(Carre(3), Rectangle)
        self.assertEqual(Carre(3, 3).aire(), 9)
        with self.assertRaises(ValueError):
            Carre(3, 4)
        with self.assertRaises(AttributeError):
            Carre(3).largeur = 10        # le carré ne peut pas être déformé

    def test_dimensions_invalides(self):
        for essai in (lambda: Cercle(0), lambda: Rectangle(-1, 2),
                      lambda: Triangle(2, float("nan"))):
            with self.assertRaises(ValueError):
                essai()
        with self.assertRaises(TypeError):
            Rectangle("4", 5)


if __name__ == "__main__":
    unittest.main()
