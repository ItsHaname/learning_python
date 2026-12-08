"""Exercice 2 : la classe Film en dataclass (code ; tests dans test_film.py).

Spécifications :
  - champs titre, realisateur, annee, note (float de 0 à 10) ;
  - immuable (frozen=True) et optimisée (slots=True) ;
  - to_json() : représentation JSON complète ;
  - est_classique() : True si l'année est avant 2000.

Extensions réalisées :
  1. ordre naturel par note croissante (sorted(films)) ;
  2. Film.from_json(texte) ;
  3. liste de favoris (Favoris) sérialisable en JSON, avec fichier.
"""
import json
import math
from dataclasses import asdict, dataclass, field, fields
from datetime import date
from functools import total_ordering

NOTE_MIN, NOTE_MAX = 0.0, 10.0
ANNEE_PREMIER_FILM = 1888       # Roundhay Garden Scene, plus ancien film conservé
ANNEE_CLASSIQUE = 2000


def _verifier_texte(nom, valeur):
    if not isinstance(valeur, str):
        raise TypeError(f"{nom} doit être une chaîne (reçu : {type(valeur).__name__}).")
    if not valeur.strip():
        raise ValueError(f"{nom} ne peut pas être vide.")


@total_ordering
@dataclass(frozen=True, slots=True)
class Film:
    titre: str
    realisateur: str
    annee: int
    note: float

    def __post_init__(self):
        _verifier_texte("titre", self.titre)
        _verifier_texte("realisateur", self.realisateur)

        # bool est une sous-classe de int : True passerait pour l'année 1.
        if isinstance(self.annee, bool) or not isinstance(self.annee, int):
            raise TypeError(f"annee doit être un entier (reçu : {self.annee!r}).")
        if not ANNEE_PREMIER_FILM <= self.annee <= date.today().year:
            raise ValueError(f"annee doit être entre {ANNEE_PREMIER_FILM} et "
                             f"{date.today().year} (reçu : {self.annee}).")

        if isinstance(self.note, bool) or not isinstance(self.note, (int, float)):
            raise TypeError(f"note doit être un nombre (reçu : {self.note!r}).")
        # math.isfinite exclut nan, pour lequel "0 <= nan <= 10" vaut False
        # mais qui produirait des comparaisons incohérentes.
        if not math.isfinite(self.note) or not NOTE_MIN <= self.note <= NOTE_MAX:
            raise ValueError(f"note doit être entre {NOTE_MIN:g} et {NOTE_MAX:g} "
                             f"(reçu : {self.note}).")
        object.__setattr__(self, "note", float(self.note))   # 8 -> 8.0

    def est_classique(self):
        return self.annee < ANNEE_CLASSIQUE

    # --- JSON ------------------------------------------------------------------
    def to_dict(self):
        return asdict(self)

    def to_json(self):
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, donnees):
        if not isinstance(donnees, dict):
            raise TypeError(f"Un film doit être un objet JSON, pas {type(donnees).__name__}.")
        attendus = [f.name for f in fields(cls)]
        manquants = [c for c in attendus if c not in donnees]
        en_trop = sorted(set(donnees) - set(attendus))
        if manquants or en_trop:
            raise ValueError(f"Champs incorrects (manquants : {manquants}, en trop : {en_trop}).")
        return cls(**donnees)

    @classmethod
    def from_json(cls, texte):
        if not isinstance(texte, str):
            raise TypeError("from_json attend une chaîne JSON.")
        return cls.from_dict(json.loads(texte))   # JSON mal formé -> ValueError

    # --- Ordre naturel : note croissante ----------------------------------------
    def _cle_tri(self):
        # Note d'abord, puis les autres champs pour départager : l'ordre reste
        # cohérent avec __eq__ (deux films différents ne sont jamais "égaux"
        # au sens du tri).
        return (self.note, self.titre, self.realisateur, self.annee)

    def __lt__(self, autre):
        if not isinstance(autre, Film):
            return NotImplemented
        return self._cle_tri() < autre._cle_tri()

    def __str__(self):
        etiquette = " (classique)" if self.est_classique() else ""
        return f"{self.titre} — {self.realisateur}, {self.annee} — {self.note:.1f}/10{etiquette}"


# =============================================================================
@dataclass
class Favoris:
    """Extension 3 : liste de favoris.

    Volontairement NON gelée : on y ajoute et retire des films. Les films
    eux-mêmes restent immuables. field(default_factory=list) donne à
    chaque objet SA propre liste (un `= []` serait partagé, et dataclass
    le refuse).
    """
    nom: str = "Mes favoris"
    _films: list = field(default_factory=list, init=False, repr=False)

    def ajouter(self, film):
        if not isinstance(film, Film):
            raise TypeError("Seuls des Film peuvent être ajoutés aux favoris.")
        if film in self._films:       # __eq__ généré par dataclass
            raise ValueError(f"« {film.titre} » est déjà dans les favoris.")
        self._films.append(film)

    def retirer(self, titre):
        for film in self._films:
            if film.titre.casefold() == titre.casefold():
                self._films.remove(film)
                return film
        raise KeyError(f"Aucun favori intitulé « {titre} ».")

    @property
    def films(self):
        return tuple(self._films)

    def meilleurs(self, n=3):
        return sorted(self._films, reverse=True)[:n]

    def classiques(self):
        return [f for f in self._films if f.est_classique()]

    def note_moyenne(self):
        if not self._films:
            return None
        return sum(f.note for f in self._films) / len(self._films)

    def __len__(self):
        return len(self._films)

    def __iter__(self):
        return iter(self._films)

    # --- JSON ------------------------------------------------------------------
    def to_json(self, indent=2):
        return json.dumps({"nom": self.nom, "films": [f.to_dict() for f in self._films]},
                          ensure_ascii=False, indent=indent)

    @classmethod
    def from_json(cls, texte):
        donnees = json.loads(texte)
        if not isinstance(donnees, dict) or not isinstance(donnees.get("films"), list):
            raise ValueError('Format attendu : {"nom": ..., "films": [...]}')
        favoris = cls(donnees.get("nom", "Mes favoris"))
        for d in donnees["films"]:
            favoris.ajouter(Film.from_dict(d))
        return favoris

    def sauvegarder(self, chemin):
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(self.to_json())

    @classmethod
    def charger(cls, chemin):
        with open(chemin, encoding="utf-8") as f:
            return cls.from_json(f.read())


if __name__ == "__main__":
    import os
    import tempfile
    from dataclasses import FrozenInstanceError

    inception = Film("Inception", "Christopher Nolan", 2010, 8.8)
    print(inception.to_json())
    print("Classique ?", inception.est_classique())

    try:
        inception.note = 10
    except FrozenInstanceError as e:
        print(f"FrozenInstanceError: {e}")

    print("\n--- Validation ---")
    for args in [("", "X", 2000, 5), ("T", "X", 2000, 11), ("T", "X", 2000, None),
                 ("T", "X", "2000", 5), ("T", "X", 1850, 5), ("T", "X", 2000, float("nan"))]:
        try:
            Film(*args)
        except (TypeError, ValueError) as e:
            print(f"{type(e).__name__}: {e}")

    print("\n--- Favoris triés par note croissante ---")
    favoris = Favoris("Soirée cinéma")
    for film in [inception,
                 Film("Le Voyage de Chihiro", "Hayao Miyazaki", 2001, 8.6),
                 Film("Les Temps modernes", "Charlie Chaplin", 1936, 8.5),
                 Film("Pulp Fiction", "Quentin Tarantino", 1994, 8.9),
                 Film("Amélie Poulain", "Jean-Pierre Jeunet", 2001, 8.3)]:
        favoris.ajouter(film)
    for film in sorted(favoris):
        print(" ", film)
    print("Top 2 :", [f.titre for f in favoris.meilleurs(2)])
    print("Classiques :", [f.titre for f in favoris.classiques()])
    print(f"Note moyenne : {favoris.note_moyenne():.2f}")

    print("\n--- JSON des favoris ---")
    print(favoris.to_json())
    chemin = os.path.join(tempfile.mkdtemp(), "favoris.json")
    favoris.sauvegarder(chemin)
    relu = Favoris.charger(chemin)
    print("Relu depuis le fichier, identique :", relu == favoris)
    print("from_json d'un film :", Film.from_json(inception.to_json()) == inception)
