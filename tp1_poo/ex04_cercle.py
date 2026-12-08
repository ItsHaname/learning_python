"""Exercice 4 : calculatrice géométrique pour cercles.

Notion : encapsulation avec @property (getter + setter avec validation).
"""
import math


class Cercle:
    def __init__(self, rayon: float) -> None:
        # Ce n'est PAS un attribut normal : comme "rayon" est une
        # property, cette ligne appelle le SETTER, donc la validation
        # s'applique dès la création.
        self.rayon = rayon

    @property
    def rayon(self) -> float:
        """Getter : appelé quand on LIT c.rayon."""
        return self._rayon

    @rayon.setter
    def rayon(self, valeur: float) -> None:
        """Setter : appelé quand on ÉCRIT c.rayon = valeur."""
        if valeur <= 0:
            raise ValueError("Le rayon doit être strictement positif.")
        # La vraie donnée s'appelle _rayon (avec _). Si on écrivait
        # self.rayon = valeur ici, le setter s'appellerait lui-même à
        # l'infini (RecursionError).
        self._rayon = valeur

    def aire(self) -> float:
        return math.pi * self.rayon ** 2

    def perimetre(self) -> float:
        return 2 * math.pi * self.rayon

    def __str__(self) -> str:
        return f"Cercle(rayon={self.rayon})"


if __name__ == "__main__":
    c = Cercle(5.0)
    print(c)
    print(c.aire())
    print(c.perimetre())

    try:
        c.rayon = -10
    except ValueError as e:
        print(f"Erreur interceptée : {e}")

    try:
        Cercle(0)
    except ValueError as e:
        print(f"Erreur à la création : {e}")
