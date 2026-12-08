"""Exercice 10 : validation avec des décorateurs.

Notion : un décorateur est une fonction qui "emballe" une autre
fonction pour ajouter un comportement (ici : vérifier les arguments).
"""
import functools


def valider_positif(*indices: int):
    """Fabrique de décorateur.

    valider_positif(1) renvoie un décorateur qui vérifie que
    l'argument numéro 1 est un nombre positif.
    """
    def decorator(func):
        @functools.wraps(func)          # garde le nom/doc de func
        def wrapper(*args, **kwargs):
            # args = tuple de TOUS les arguments positionnels reçus,
            # self compris (index 0).
            for idx in indices:
                if idx < len(args):
                    value = args[idx]
                    if (not isinstance(value, (int, float))
                            or value <= 0):
                        raise ValueError(f"L'argument à l'index {idx} "
                                         "doit être un nombre positif.")
            return func(*args, **kwargs)  # appel de la vraie méthode
        return wrapper
    return decorator


class Rectangle:
    def __init__(self, largeur: float, hauteur: float) -> None:
        self.largeur = largeur
        self.hauteur = hauteur

    # Correction du TP : aire(self, facteur) n'a que 2 arguments,
    # self (index 0) et facteur (index 1). L'index 1 vérifie donc
    # "facteur", et non "largeur" comme le dit le commentaire du TP.
    # L'index 2 n'existe pas ici, il est simplement ignoré.
    @valider_positif(1)
    def aire(self, facteur: float = 1.0) -> float:
        return self.largeur * self.hauteur * facteur


if __name__ == "__main__":
    rect = Rectangle(5, 10)
    print(rect.aire())
    print(rect.aire(2))

    try:
        rect.aire(-1)
    except ValueError as e:
        print(e)

    # Ce que fait vraiment @valider_positif(1) au-dessus de aire :
    #     aire = valider_positif(1)(aire)
    print(Rectangle.aire.__name__)   # "aire", grâce à functools.wraps
