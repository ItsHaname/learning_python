"""Exercice 7 : gestion de la mémoire et du cycle de vie.

Notion : __del__, appelée juste avant la destruction de l'objet
(quand son compteur de références tombe à 0).
"""
import gc


class Ressource:
    def __init__(self, nom: str) -> None:
        self.nom = nom
        print(f"[INIT] Création de la ressource '{nom}'")

    def __del__(self) -> None:
        """Appelée quand l'objet est détruit."""
        print(f"[DEL] Destruction de la ressource '{self.nom}'")

    def utiliser(self) -> None:
        print(f"[USE] Utilisation de '{self.nom}'")


if __name__ == "__main__":
    r = Ressource("Fichier de données")
    r.utiliser()

    # del supprime l'ÉTIQUETTE r. Plus aucune flèche ne pointe vers
    # l'objet : compteur = 0, donc Python le détruit tout de suite et
    # appelle __del__ (avant même gc.collect()).
    del r
    print("après del")

    # gc.collect() sert surtout pour les objets pris dans des cycles.
    gc.collect()

    # Deux étiquettes sur le même objet : il survit au premier del.
    a = Ressource("Partagée")
    b = a
    del a
    print("a supprimé, mais b pointe encore dessus")
    del b
