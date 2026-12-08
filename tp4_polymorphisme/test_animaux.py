"""Tests de l'exercice 1 : python3 -m unittest -v"""
import contextlib
import io
import unittest

from ex01_animaux import Animal, Chat, Chien, Robot, Vache, faire_parler


class TestAnimaux(unittest.TestCase):
    def test_resultat_attendu(self):
        tampon = io.StringIO()
        with contextlib.redirect_stdout(tampon):
            for a in [Chien(), Chat(), Chien()]:
                faire_parler(a)
        self.assertEqual(tampon.getvalue(), "Ouaf !\nMiaou !\nOuaf !\n")

    def test_vache(self):
        self.assertEqual(Vache().parler(), "Meuh !")
        self.assertIsInstance(Vache(), Animal)

    def test_animal_abstrait(self):
        with self.assertRaises(NotImplementedError):
            Animal().parler()

    def test_duck_typing(self):
        robot = Robot("R2-D2")
        self.assertNotIsInstance(robot, Animal)
        self.assertEqual(robot.parler(), "Bip bip, je suis R2-D2 !")


if __name__ == "__main__":
    unittest.main()
