"""Exercice 1 : catalogue de livres avec @dataclass.

Notions : @dataclass génère __init__, __repr__ et __eq__ à partir des
champs annotés ; frozen=True rend l'objet immuable (et hashable) ;
slots=True supprime le __dict__ de chaque objet (moins de mémoire, pas
d'attribut ajouté par erreur) ; asdict() sert à la sérialisation JSON.

Extensions réalisées :
  1. promo(prix_reduit) renvoie un NOUVEAU livre (l'original ne change pas) ;
  2. chargement depuis une chaîne JSON (Livre.from_json / charger_livre) ;
  3. comparaison de deux livres selon leur prix (sorted(livres) trie par prix).
En plus : validation des champs, et comparaison avec namedtuple dans la démo.
"""
import json
import math
from collections import namedtuple
from dataclasses import asdict, dataclass, fields, replace
from datetime import date
from functools import total_ordering


@total_ordering   # à partir de __lt__ et __eq__, génère <=, > et >=
@dataclass(frozen=True, slots=True)
class Livre:
    titre: str
    auteur: str
    annee: int
    prix: float

    def __post_init__(self):
        """Appelée automatiquement après le __init__ généré : on y valide."""
        for nom in ("titre", "auteur"):
            valeur = getattr(self, nom)
            if not isinstance(valeur, str) or not valeur.strip():
                raise ValueError(f"{nom} doit être une chaîne non vide (reçu : {valeur!r}).")
        if isinstance(self.annee, bool) or not isinstance(self.annee, int):
            raise TypeError(f"annee doit être un entier (reçu : {self.annee!r}).")
        if self.annee > date.today().year:
            raise ValueError(f"annee {self.annee} est dans le futur.")
        if isinstance(self.prix, bool) or not isinstance(self.prix, (int, float)):
            raise TypeError(f"prix doit être un nombre (reçu : {self.prix!r}).")
        if not math.isfinite(self.prix) or self.prix < 0:
            raise ValueError(f"prix doit être un nombre positif et fini (reçu : {self.prix}).")
        # L'objet est gelé : self.prix = ... lèverait FrozenInstanceError.
        # object.__setattr__ contourne le gel, et c'est permis UNIQUEMENT ici,
        # pendant la construction, pour normaliser 10 en 10.0.
        object.__setattr__(self, "prix", float(self.prix))

    # --- Sérialisation -------------------------------------------------------
    def to_json(self):
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def from_json(cls, texte):
        """Extension 2 : reconstitue un Livre à partir de to_json()."""
        donnees = json.loads(texte)          # JSON mal formé -> json.JSONDecodeError (ValueError)
        if not isinstance(donnees, dict):
            raise ValueError("Le JSON doit décrire un objet {...}.")
        attendus = {f.name for f in fields(cls)}
        if set(donnees) != attendus:
            manquants = attendus - set(donnees)
            en_trop = set(donnees) - attendus
            raise ValueError(f"Champs JSON incorrects (manquants : {sorted(manquants)}, "
                             f"en trop : {sorted(en_trop)}).")
        return cls(**donnees)                # __post_init__ valide les valeurs

    # --- Extension 1 ---------------------------------------------------------
    def promo(self, prix_reduit):
        """Nouveau livre au prix réduit ; l'original reste intact.

        dataclasses.replace() crée une copie en changeant certains champs.
        La copie repasse par __post_init__, donc un prix invalide est refusé.
        """
        if isinstance(prix_reduit, bool) or not isinstance(prix_reduit, (int, float)):
            raise TypeError("Le prix réduit doit être un nombre.")
        if not 0 <= prix_reduit < self.prix:
            raise ValueError(f"Une promo doit baisser le prix : 0 <= {prix_reduit} < {self.prix}.")
        return replace(self, prix=prix_reduit)

    # --- Extension 3 ---------------------------------------------------------
    def _cle_tri(self):
        # Le prix d'abord ; les autres champs départagent les égalités, pour
        # que l'ordre reste cohérent avec __eq__ (a == b <=> mêmes champs).
        return (self.prix, self.titre, self.auteur, self.annee)

    def __lt__(self, autre):
        if not isinstance(autre, Livre):
            return NotImplemented
        return self._cle_tri() < autre._cle_tri()


def charger_livre(texte):
    """Fonction de chargement demandée par l'énoncé."""
    return Livre.from_json(texte)


# Équivalent avec namedtuple, pour comparer.
LivreNT = namedtuple("LivreNT", ["titre", "auteur", "annee", "prix"])


if __name__ == "__main__":
    import sys
    from dataclasses import FrozenInstanceError

    livre = Livre("1984", "George Orwell", 1949, 9.90)
    print(livre.to_json())

    # --- Immuabilité et slots ------------------------------------------------
    print("\n--- frozen=True / slots=True ---")
    try:
        livre.prix = 0
    except FrozenInstanceError as e:
        print(f"FrozenInstanceError: {e}")
    print("A un __dict__ :", hasattr(livre, "__dict__"))
    print("Hashable (utilisable dans un set) :", len({livre, Livre("1984", "George Orwell", 1949, 9.9)}))

    # --- Extension 1 : promo ---------------------------------------------------
    print("\n--- Promo ---")
    solde = livre.promo(6.50)
    print("Original :", livre)
    print("Promo    :", solde)
    try:
        livre.promo(12)
    except ValueError as e:
        print(f"ValueError: {e}")

    # --- Extension 2 : chargement JSON ---------------------------------------
    print("\n--- Aller-retour JSON ---")
    copie = charger_livre(livre.to_json())
    print(copie, "| identique :", copie == livre)
    for texte in ('{"titre": "X"}', '{"titre": "X", "auteur": "Y", "annee": 2000, "prix": -1}',
                  "pas du json"):
        try:
            charger_livre(texte)
        except (ValueError, TypeError) as e:
            print(f"{type(e).__name__}: {e}")

    # --- Extension 3 : tri par prix --------------------------------------------
    print("\n--- Tri par prix croissant ---")
    catalogue = [
        Livre("Les Misérables", "Victor Hugo", 1862, 14.50),
        livre,
        Livre("Le Petit Prince", "Antoine de Saint-Exupéry", 1943, 7.20),
        Livre("L'Étranger", "Albert Camus", 1942, 9.90),
    ]
    for l in sorted(catalogue):
        print(f"  {l.prix:>6.2f} €  {l.titre}")
    print("Le Petit Prince < 1984 :", catalogue[2] < livre)
    print("Le moins cher :", min(catalogue).titre)

    # --- Comparaison avec namedtuple -----------------------------------------
    print("\n--- dataclass vs namedtuple ---")
    nt = LivreNT("1984", "George Orwell", 1949, 9.90)
    print("namedtuple == tuple ordinaire :", nt == ("1984", "George Orwell", 1949, 9.90))
    print("dataclass  == tuple ordinaire :", livre == ("1984", "George Orwell", 1949, 9.90))
    print("namedtuple indexable : nt[0] =", nt[0], "| la dataclass ne l'est pas")
    print("namedtuple accepte prix='gratuit' :", LivreNT("X", "Y", 2000, "gratuit").prix)
    print(f"Taille en mémoire : dataclass {sys.getsizeof(livre)} o, namedtuple {sys.getsizeof(nt)} o")
