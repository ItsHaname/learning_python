"""Exercice 3 : gestion de tâches composée à partir de mixins.

Tache n'hérite d'AUCUNE classe métier : elle est uniquement composée de
trois mixins indépendants, chacun avec une seule responsabilité.

    ValidationMixin      le titre est TOUJOURS renseigné et non vide
    HistoriqueMixin      chaque ancienne version de la description est archivée
    JournalisationMixin  chaque action (création, modification) est tracée

Mécanisme : les trois mixins redéfinissent __setattr__, et chacun appelle
super().__setattr__(). Une affectation `tache.titre = ...` traverse
donc toute la chaîne du MRO :

    Tache -> JournalisationMixin -> HistoriqueMixin -> ValidationMixin -> object
              (trace si succès)      (archive si succès)  (refuse si invalide)

La validation, tout au bout, s'exécute AVANT l'écriture réelle. Si elle
échoue, l'exception remonte : rien n'est écrit, rien n'est archivé, rien
n'est journalisé. Les règles s'appliquent même en cas d'affectation directe
(tache.titre = ""), pas seulement via mettre_a_jour().
"""
import copy
import datetime

_ABSENT = object()      # marqueur : "l'attribut n'existait pas encore"


class ValidationMixin:
    """Champs obligatoires : chaînes non vides. Champs texte : chaînes."""
    champs_obligatoires = ()
    champs_texte = ()

    def __setattr__(self, nom, valeur):
        if nom in self.champs_obligatoires:
            if not isinstance(valeur, str) or not valeur.strip():
                raise ValueError(f"Le champ « {nom} » est obligatoire et ne peut pas être vide.")
        elif nom in self.champs_texte and not isinstance(valeur, str):
            raise TypeError(f"Le champ « {nom} » doit être une chaîne "
                            f"(reçu : {type(valeur).__name__}).")
        super().__setattr__(nom, valeur)


class HistoriqueMixin:
    """Archive l'ancienne valeur des champs listés dans champs_historises."""
    champs_historises = ()

    def __init__(self, *args, **kwargs):
        object.__setattr__(self, "_versions", {})
        super().__init__(*args, **kwargs)

    def __setattr__(self, nom, valeur):
        ancienne = getattr(self, nom, _ABSENT)
        super().__setattr__(nom, valeur)            # validation + écriture
        if nom in self.champs_historises and ancienne is not _ABSENT and ancienne != valeur:
            # deepcopy : si le champ était une liste ou un dict, une
            # modification ultérieure de l'objet ne doit pas altérer l'archive.
            self._versions.setdefault(nom, []).append(
                (datetime.datetime.now(), copy.deepcopy(ancienne)))

    def historique(self, champ=None):
        """Liste de (date, ancienne valeur), de la plus ancienne à la plus récente."""
        champ = champ or self.champs_historises[0]
        return list(self._versions.get(champ, []))

    def afficher_historique(self, champ=None):
        champ = champ or self.champs_historises[0]
        versions = self.historique(champ)
        print(f"Historique de « {champ} » ({len(versions)} version(s) antérieure(s)) :")
        if not versions:
            print("  (aucune modification)")
        for numero, (date, valeur) in enumerate(versions, start=1):
            print(f"  v{numero}  {date:%Y-%m-%d %H:%M:%S}  {valeur!r}")
        print(f"  actuelle  {getattr(self, champ)!r}")


class JournalisationMixin:
    """Affiche une trace console de chaque action réussie."""
    champs_journalises = ()

    def journaliser(self, action):
        print(f"[{datetime.datetime.now():%Y-%m-%d %H:%M:%S.%f}] "
              f"{type(self).__name__} « {self._libelle()} » : {action}")

    def _libelle(self):
        return getattr(self, "titre", None) or getattr(self, "nom", "?")

    def __setattr__(self, nom, valeur):
        ancienne = getattr(self, nom, _ABSENT)
        super().__setattr__(nom, valeur)
        if nom in self.champs_journalises and ancienne is not _ABSENT and ancienne != valeur:
            self.journaliser(f"modification de « {nom} » ({ancienne!r} -> {valeur!r})")


# =============================================================================
class Tache(JournalisationMixin, HistoriqueMixin, ValidationMixin):
    champs_obligatoires = ("titre",)
    champs_texte = ("description",)
    champs_historises = ("description",)
    champs_journalises = ("titre", "description")

    def __init__(self, titre, description=""):
        super().__init__()                     # prépare l'état des mixins
        self.titre = titre                     # validé par ValidationMixin
        self.description = description
        object.__setattr__(self, "_date_creation", datetime.datetime.now())
        self.journaliser("création")

    @property
    def date_creation(self):
        return self._date_creation             # lecture seule

    def mettre_a_jour(self, description):
        """Met à jour la description : validation, archivage de l'ancienne
        version et journalisation se font via les mixins."""
        if description == self.description:
            self.journaliser("mise à jour demandée, description inchangée")
            return False
        self.description = description
        return True

    def __repr__(self):
        return (f"Tache(titre={self.titre!r}, description={self.description!r}, "
                f"creee={self.date_creation:%Y-%m-%d %H:%M})")


# --- Réutilisation : les MÊMES mixins sur une autre classe ------------------
class Projet(JournalisationMixin, ValidationMixin):
    """Pas d'historique ici : on ne prend que les mixins utiles."""
    champs_obligatoires = ("nom",)
    champs_journalises = ("nom",)

    def __init__(self, nom):
        super().__init__()
        self.nom = nom
        self.journaliser("création")


if __name__ == "__main__":
    print("=== Création ===")
    tache = Tache("Rédiger le rapport", "Plan à définir")
    print(repr(tache))

    print("\n=== Mises à jour ===")
    tache.mettre_a_jour("Plan validé, introduction écrite")
    tache.mettre_a_jour("Rapport terminé, à relire")
    tache.mettre_a_jour("Rapport terminé, à relire")       # inchangée

    print("\n=== Historique ===")
    tache.afficher_historique()

    print("\n=== Validation (refusée, rien n'est archivé ni journalisé) ===")
    for action in (lambda: Tache(""), lambda: Tache("   "),
                   lambda: setattr(tache, "titre", ""),
                   lambda: tache.mettre_a_jour(None)):
        try:
            action()
        except (ValueError, TypeError) as e:
            print(f"{type(e).__name__}: {e}")
    print("Titre intact :", tache.titre, "| versions archivées :", len(tache.historique()))

    print("\n=== Renommage direct : validé ET journalisé ===")
    tache.titre = "Rédiger le rapport annuel"

    print("\n=== Les mêmes mixins réutilisés ===")
    projet = Projet("Refonte du site")
    try:
        projet.nom = ""
    except ValueError as e:
        print(f"ValueError: {e}")

    print("\nMRO de Tache :", " -> ".join(c.__name__ for c in Tache.__mro__))
