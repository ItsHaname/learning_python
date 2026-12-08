"""Exercice 1 : découverte des mixins.

Un mixin est une petite classe qui apporte UN comportement réutilisable
(horodater, valider...). Il n'est pas fait pour être instancié seul : on
le "mélange" à une classe métier par héritage multiple.

Extensions réalisées :
  1. mixin Serializable avec to_json() ;
  2. mixin Historisable qui conserve l'historique des actions ;
  3. abc.ABC : Serializable déclare une méthode abstraite to_dict(), que
     chaque classe qui l'utilise DOIT fournir.
"""
import json
from abc import ABC, abstractmethod
from datetime import datetime


class Horodatable:
    def horodatage(self):
        print(f"[LOG] Action à {datetime.now()}")


class Validable:
    # Chaque classe peut redéfinir la liste de ses champs obligatoires :
    # le mixin reste réutilisable au-delà du seul "titre".
    champs_obligatoires = ("titre",)

    def valider(self):
        for champ in self.champs_obligatoires:
            valeur = getattr(self, champ, None)
            if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
                raise ValueError(f"{champ.capitalize()} manquant")
        print("Validation OK")


# --- Extension 1 + 3 ---------------------------------------------------------
class Serializable(ABC):
    """to_json() est écrit une fois ici ; la classe qui utilise le mixin
    dit seulement QUELLES données exporter, via to_dict()."""

    @abstractmethod
    def to_dict(self):
        """Renvoie les données de l'objet sous forme de dict sérialisable."""

    def to_json(self):
        return json.dumps(self.to_dict(), ensure_ascii=False)


# --- Extension 2 -------------------------------------------------------------
class Historisable:
    """Garde la trace des actions effectuées sur l'objet."""

    def __init__(self, *args, **kwargs):
        # __init__ COOPÉRATIF : on prépare l'état du mixin puis on passe la
        # main au suivant dans le MRO via super(), sans le nommer.
        self._historique = []
        super().__init__(*args, **kwargs)

    def historiser(self, action):
        self._historique.append((datetime.now(), action))

    @property
    def historique(self):
        return list(self._historique)          # copie : lecture seule

    def afficher_historique(self):
        for date, action in self._historique:
            print(f"  {date:%Y-%m-%d %H:%M:%S}  {action}")


class Document(Horodatable, Validable, Serializable, Historisable):
    def __init__(self, titre, contenu):
        super().__init__()                     # initialise Historisable
        self.titre = titre
        self.contenu = contenu
        self.historiser("création")

    def sauvegarder(self):
        self.horodatage()
        try:
            self.valider()
        except ValueError:
            self.historiser("sauvegarde refusée")
            raise
        print(f"Document '{self.titre}' sauvegardé.")
        self.historiser("sauvegarde")

    def modifier(self, contenu):
        self.contenu = contenu
        self.historiser("modification du contenu")

    def to_dict(self):
        return {"titre": self.titre, "contenu": self.contenu}


if __name__ == "__main__":
    doc = Document("Rapport", "Contenu important")
    doc.sauvegarder()

    # --- Validation qui échoue ---------------------------------------------
    print("\n--- Document sans titre ---")
    vide = Document("", "Brouillon")
    try:
        vide.sauvegarder()
    except ValueError as e:
        print(f"ValueError: {e}")

    # --- Extension 1 : Serializable ------------------------------------------
    print("\n--- Serializable ---")
    print(doc.to_json())

    # --- Extension 2 : Historisable ------------------------------------------
    print("\n--- Historique ---")
    doc.modifier("Contenu révisé")
    doc.sauvegarder()
    doc.afficher_historique()

    # --- Extension 3 : méthode abstraite -------------------------------------
    print("\n--- Méthode abstraite ---")

    class Note(Serializable):        # oublie de définir to_dict()
        pass

    try:
        Note()
    except TypeError as e:
        print(f"TypeError: {e}")

    print("\nMRO de Document :", " -> ".join(c.__name__ for c in Document.__mro__))
