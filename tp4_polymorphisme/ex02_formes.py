"""Exercice 2 : hiérarchie de formes géométriques.

Notions : classe abstraite (ABC + @abstractmethod), polymorphisme pur
(print(f) appelle la bonne aire()), substitution (toutes les formes
sont traitées comme des Forme).

Extensions réalisées :
  1. Carre dérivée de Rectangle, avec côtés égaux garantis ;
  2. mixin ColorMixin (couleur + affichage colorisé dans le terminal) ;
  3. tests unitaires : voir test_formes.py.
"""
import math
from abc import ABC, abstractmethod


def _dimension(valeur, nom):
    """Une dimension doit être un nombre réel, fini et strictement positif."""
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
        raise TypeError(f"{nom} doit être un nombre.")
    if not math.isfinite(valeur) or valeur <= 0:
        raise ValueError(f"{nom} doit être strictement positif (reçu : {valeur}).")
    return valeur


class Forme(ABC):
    @abstractmethod
    def aire(self):
        """Chaque forme concrète DOIT fournir son calcul d'aire."""

    def __str__(self):
        # Écrit une seule fois ; self.aire() est celle de la sous-classe.
        return f"{self.__class__.__name__} – aire : {self.aire():.2f}"


# Les dimensions sont protégées (_rayon...) et exposées en lecture seule :
# une forme ne change pas après sa création, ce qui garantit en particulier
# qu'un Carre reste toujours carré (voir plus bas).

class Cercle(Forme):
    def __init__(self, rayon):
        self._rayon = _dimension(rayon, "Le rayon")

    @property
    def rayon(self):
        return self._rayon

    def aire(self):
        return math.pi * self.rayon ** 2


class Rectangle(Forme):
    def __init__(self, largeur, hauteur):
        self._largeur = _dimension(largeur, "La largeur")
        self._hauteur = _dimension(hauteur, "La hauteur")

    @property
    def largeur(self):
        return self._largeur

    @property
    def hauteur(self):
        return self._hauteur

    def aire(self):
        return self.largeur * self.hauteur


class Triangle(Forme):
    def __init__(self, base, hauteur):
        self._base = _dimension(base, "La base")
        self._hauteur = _dimension(hauteur, "La hauteur")

    @property
    def base(self):
        return self._base

    @property
    def hauteur(self):
        return self._hauteur

    def aire(self):
        return 0.5 * self.base * self.hauteur


# --- Extension 1 -------------------------------------------------------------
class Carre(Rectangle):
    """Un carré EST un rectangle dont les côtés sont égaux.

    - Carre(4) : la forme naturelle, un seul côté ;
    - Carre(4, 4) : accepté, mais Carre(4, 5) lève une ValueError.

    Comme largeur et hauteur sont en lecture seule, on ne peut pas
    "déformer" le carré après coup (c.largeur = 10 est impossible). Sinon
    un Carre utilisé comme Rectangle pourrait devenir non carré, ce qui
    violerait le principe de substitution de Liskov.
    """

    def __init__(self, cote, hauteur=None):
        if hauteur is not None and hauteur != cote:
            raise ValueError(f"Un carré a des côtés égaux (reçu {cote} et {hauteur}).")
        super().__init__(cote, cote)

    @property
    def cote(self):
        return self.largeur


# --- Extension 2 -------------------------------------------------------------
class ColorMixin:
    """Mixin : ajoute une couleur à N'IMPORTE QUELLE forme.

    Il ne sert pas seul : on le place AVANT la forme dans l'héritage,
    class CercleColore(ColorMixin, Cercle). Son super() renvoie alors,
    via le MRO, au constructeur et au __str__ de la forme.
    """

    COULEURS = {"rouge": 31, "vert": 32, "jaune": 33, "bleu": 34,
                "magenta": 35, "cyan": 36}

    def __init__(self, *args, couleur="bleu", **kwargs):
        if couleur not in self.COULEURS:
            raise ValueError(f"Couleur inconnue : {couleur!r} "
                             f"(choix : {', '.join(self.COULEURS)}).")
        self._couleur = couleur
        super().__init__(*args, **kwargs)

    @property
    def couleur(self):
        return self._couleur

    def __str__(self):
        texte = f"{super().__str__()} [{self.couleur}]"
        return f"\033[{self.COULEURS[self.couleur]}m{texte}\033[0m"


class CercleColore(ColorMixin, Cercle):
    pass


class RectangleColore(ColorMixin, Rectangle):
    pass


class CarreColore(ColorMixin, Carre):
    pass


def aire_totale(formes):
    return sum(f.aire() for f in formes)


if __name__ == "__main__":
    formes = [
        Cercle(3),
        Rectangle(4, 5),
        Triangle(6, 2)
    ]

    for f in formes:
        print(f)

    # --- Extension 1 : Carre --------------------------------------------
    print("\n--- Carré ---")
    c = Carre(4)
    print(c)
    print("Un Carre est un Rectangle :", isinstance(c, Rectangle))
    for essai in (lambda: Carre(4, 5), lambda: setattr(c, "largeur", 10)):
        try:
            essai()
        except (ValueError, AttributeError) as e:
            print(f"{type(e).__name__}: {e}")

    # --- Extension 2 : ColorMixin ---------------------------------------
    print("\n--- Formes colorées ---")
    colorees = [CercleColore(1, couleur="rouge"),
                RectangleColore(2, 3, couleur="vert"),
                CarreColore(2, couleur="jaune")]
    for f in colorees:
        print(f)
    print("MRO de CercleColore :", [k.__name__ for k in CercleColore.__mro__])

    # --- Abstraction et validation --------------------------------------
    print("\n--- Abstraction et validation ---")
    for essai in (lambda: Forme(), lambda: Cercle(-1), lambda: Triangle("6", 2)):
        try:
            essai()
        except (TypeError, ValueError) as e:
            print(f"{type(e).__name__}: {e}")

    print(f"\nAire totale de toutes les formes : {aire_totale(formes + [c] + colorees):.2f}")
