"""Exercice 8 : opérateurs personnalisés (méthodes spéciales).

Notion : surcharge d'opérateurs (+, -, *, ==), comme en C++.
"""


class Vecteur2D:
    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y

    def __add__(self, autre: "Vecteur2D") -> "Vecteur2D":
        """v1 + v2 devient v1.__add__(v2)."""
        return Vecteur2D(self.x + autre.x, self.y + autre.y)

    def __sub__(self, autre: "Vecteur2D") -> "Vecteur2D":
        """v1 - v2 devient v1.__sub__(v2)."""
        return Vecteur2D(self.x - autre.x, self.y - autre.y)

    def __mul__(self, scalaire: float) -> "Vecteur2D":
        """v * 2 devient v.__mul__(2)."""
        return Vecteur2D(self.x * scalaire, self.y * scalaire)

    def __rmul__(self, scalaire: float) -> "Vecteur2D":
        """2 * v : ajouté en plus du TP, pour que l'ordre n'importe pas."""
        return self * scalaire

    def __eq__(self, autre: object) -> bool:
        """v1 == v2 devient v1.__eq__(v2)."""
        # isinstance vérifie que autre est bien un Vecteur2D.
        if not isinstance(autre, Vecteur2D):
            return False
        return self.x == autre.x and self.y == autre.y

    def __hash__(self) -> int:
        # Conseillé par le TP quand on définit __eq__ : deux vecteurs
        # égaux doivent avoir le même hash.
        return hash((self.x, self.y))

    def __repr__(self) -> str:
        return f"Vecteur2D({self.x}, {self.y})"


if __name__ == "__main__":
    v1 = Vecteur2D(1, 2)
    v2 = Vecteur2D(3, 4)

    print(v1 + v2)
    print(v2 - v1)
    print(v1 * 2)
    print(2 * v1)
    print(v1 == Vecteur2D(1, 2))
    print(v1 == "pas un vecteur")
