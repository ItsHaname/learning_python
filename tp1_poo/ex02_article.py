"""Exercice 2 : gestion d'inventaire d'articles.

Notions : méthodes de calcul, validation des entrées, __str__.
"""


class Article:
    def __init__(self, reference: str, designation: str,
                 prix_ht: float, stock: int) -> None:
        self.reference = reference
        self.designation = designation
        self.prix_ht = prix_ht
        self.stock = stock

    def valeur_stock(self) -> float:
        """Calcule la valeur totale du stock en HT.

        Méthode "pure" : elle lit l'état sans le modifier.
        """
        return self.prix_ht * self.stock

    def ajouter_stock(self, quantite: int) -> None:
        """Ajoute une quantité au stock actuel."""
        if quantite < 0:
            # raise déclenche une erreur volontairement : on refuse la
            # valeur invalide au lieu de corrompre l'objet.
            raise ValueError("La quantité ajoutée ne peut pas "
                             "être négative.")
        self.stock += quantite

    def __str__(self) -> str:
        # print(a1) appelle a1.__str__().
        # {self.prix_ht:.2f} : affiche le float avec 2 décimales.
        return (f"[{self.reference}] {self.designation} - "
                f"Stock: {self.stock} - Prix HT: {self.prix_ht:.2f}€")


if __name__ == "__main__":
    a1 = Article("REF-001", "Clavier Mécanique", 89.99, 10)
    print(a1.valeur_stock())
    a1.ajouter_stock(5)
    print(a1)
    try:
        a1.ajouter_stock(-3)
    except ValueError as e:
        print("Erreur :", e)
