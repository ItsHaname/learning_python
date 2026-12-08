"""Exercice 9 : classes de données avec dataclasses.

Notion : @dataclass génère __init__, __repr__ et __eq__.
"""
from dataclasses import dataclass, field


@dataclass
class Produit:
    nom: str
    prix: float
    quantite: int = 0
    # Une liste est MODIFIABLE : si on écrivait tags: list[str] = [],
    # tous les produits partageraient la MÊME liste. default_factory
    # crée une nouvelle liste vide pour chaque produit.
    tags: list[str] = field(default_factory=list)

    def valeur_totale(self) -> float:
        return self.prix * self.quantite


if __name__ == "__main__":
    p1 = Produit("Café", 5.5, 10, ["boisson", "chaud"])
    p2 = Produit("Café", 5.5, 10, ["boisson", "chaud"])

    print(p1)
    print(p1 == p2)            # compare les valeurs grâce à __eq__
    print(p1 is p2)            # mais ce sont deux objets différents
    print(p1.valeur_totale())

    p3 = Produit("Thé", 3.0)
    p4 = Produit("Lait", 1.0)
    p3.tags.append("chaud")
    print(p3.tags, p4.tags)    # p4 n'est pas touché : listes séparées
