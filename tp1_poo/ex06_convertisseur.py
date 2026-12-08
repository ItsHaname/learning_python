"""Exercice 6 : convertisseur de devises.

Notions : @staticmethod (ne reçoit rien) et @classmethod (reçoit cls).
"""


class Convertisseur:
    # Attribut de classe : le même taux pour tout le monde.
    taux_eur_dh = 10.9

    @staticmethod
    def vers_dh(euros: float) -> float:
        """Méthode statique : ni self ni cls, juste un outil."""
        return euros * Convertisseur.taux_eur_dh

    @classmethod
    def changer_taux(cls, nouveau_taux: float) -> None:
        """Méthode de classe : cls = Convertisseur."""
        if nouveau_taux <= 0:
            raise ValueError("Le taux doit être positif.")
        cls.taux_eur_dh = nouveau_taux

    @classmethod
    def depuis_dh(cls, dirhams: float) -> float:
        """Convertit des dirhams en euros, en lisant le taux via cls."""
        return dirhams / cls.taux_eur_dh


if __name__ == "__main__":
    # Pas besoin de créer d'objet : on appelle sur la classe.
    print(Convertisseur.vers_dh(100))

    Convertisseur.changer_taux(11.0)
    print(Convertisseur.depuis_dh(110))

    # Possible aussi depuis un objet (même résultat).
    conv = Convertisseur()
    print(conv.vers_dh(50))
