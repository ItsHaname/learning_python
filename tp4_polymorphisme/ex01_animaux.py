"""Exercice 1 : polymorphisme avec des animaux.

Notions : interface commune (parler), redéfinition dans chaque
sous-classe, substitution (un Chien ou un Chat peut être utilisé partout
où l'on attend un Animal), et duck typing (Robot).

Extensions réalisées :
  1. classe Vache ("Meuh !") ;
  2. collection d'animaux que l'on fait parler sans connaître leur type ;
  3. duck typing avec une classe Robot qui N'hérite PAS d'Animal.
"""


class Animal:
    def parler(self):
        # Animal définit l'interface, mais pas de comportement par défaut :
        # chaque sous-classe DOIT redéfinir parler().
        raise NotImplementedError("Cette méthode doit être redéfinie")

    def __repr__(self):
        return f"{type(self).__name__}()"


class Chien(Animal):
    def parler(self):
        return "Ouaf !"


class Chat(Animal):
    def parler(self):
        return "Miaou !"


# --- Extension 1 ---------------------------------------------------------
class Vache(Animal):
    def parler(self):
        return "Meuh !"


# --- Extension 3 : duck typing ---------------------------------------------
class Robot:
    """Ce n'est PAS un Animal (pas d'héritage), mais il a une méthode
    parler(). "Si ça marche comme un canard et que ça cancane comme un
    canard, c'est un canard" : faire_parler() l'accepte sans problème."""

    def __init__(self, modele="R2"):
        self.modele = modele

    def parler(self):
        return f"Bip bip, je suis {self.modele} !"

    def __repr__(self):
        return f"Robot({self.modele!r})"


def faire_parler(animal):
    # Aucun test de type ici : on appelle simplement parler(), et Python
    # exécute la version de la classe réelle de l'objet.
    print(animal.parler())


if __name__ == "__main__":
    animaux = [Chien(), Chat(), Chien()]
    for a in animaux:
        faire_parler(a)

    # --- Extensions 1 et 2 : collection hétérogène -------------------------
    print("\n--- Toute la ferme ---")
    ferme = [Vache(), Chat(), Chien(), Vache()]
    for a in ferme:
        print(f"{a!r:<9} -> ", end="")
        faire_parler(a)

    # --- Extension 3 : duck typing ----------------------------------------
    print("\n--- Duck typing ---")
    participants = ferme + [Robot("R2-D2")]
    for p in participants:
        faire_parler(p)
    print("Le robot est-il un Animal ?", isinstance(participants[-1], Animal))

    # --- La classe de base n'a pas de cri --------------------------------
    print("\n--- Animal générique ---")
    try:
        faire_parler(Animal())
    except NotImplementedError as e:
        print(f"NotImplementedError: {e}")

    # Un objet SANS parler() est refusé : c'est la limite du duck typing.
    try:
        faire_parler("une pierre")
    except AttributeError as e:
        print(f"AttributeError: {e}")
