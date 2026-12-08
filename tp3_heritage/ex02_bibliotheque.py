"""Exercice 2 : bibliothèque.

Notions : classe générique Document, spécialisations Livre et Magazine,
redéfinition de afficher(), collection mixte parcourue de façon
polymorphe.

Extensions réalisées :
  1. Document.est_recent() ;
  2. classe Bibliotheque avec rechercher(titre) ;
  3. sérialisation JSON (sauvegarde / rechargement).
"""
import json
from datetime import date


class Document:
    # Registre rempli automatiquement par __init_subclass__ :
    # {"Livre": Livre, "Magazine": Magazine, ...}. Il permet de recréer le
    # BON type d'objet en relisant le JSON.
    _types = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        Document._types[cls.__name__] = cls

    def __init__(self, titre: str, annee: int) -> None:
        if not isinstance(titre, str) or not titre.strip():
            raise ValueError("Le titre doit être une chaîne non vide.")
        if isinstance(annee, bool) or not isinstance(annee, int):
            raise TypeError("L'année doit être un entier.")
        if annee > date.today().year:
            raise ValueError(f"L'année {annee} est dans le futur.")
        self._titre = titre
        self._annee = annee

    # "- titre", "- annee" dans l'UML : attributs internes en lecture seule.
    @property
    def titre(self) -> str:
        return self._titre

    @property
    def annee(self) -> int:
        return self._annee

    def afficher(self) -> None:
        print(f"{self.titre} ({self.annee})")

    # --- Extension 1 -------------------------------------------------------
    def est_recent(self, nb_annees: int = 5, annee_reference: int = None) -> bool:
        """Vrai si le document a au plus `nb_annees` ans.

        annee_reference vaut l'année en cours par défaut. On peut la fixer,
        ce qui rend le résultat reproductible (utile pour les tests).
        """
        if annee_reference is None:
            annee_reference = date.today().year
        return annee_reference - self.annee <= nb_annees

    # --- Extension 3 : sérialisation ---------------------------------------
    def to_dict(self) -> dict:
        """Les sous-classes AJOUTENT leurs champs à ceux du parent."""
        return {"type": type(self).__name__, "titre": self.titre, "annee": self.annee}

    @classmethod
    def from_dict(cls, donnees: dict) -> "Document":
        donnees = dict(donnees)               # on ne modifie pas l'original
        nom_type = donnees.pop("type", "Document")
        classe = Document._types.get(nom_type)
        if classe is None:
            raise ValueError(f"Type de document inconnu : {nom_type!r}")
        return classe(**donnees)

    def __eq__(self, autre) -> bool:
        return type(self) is type(autre) and self.to_dict() == autre.to_dict()

    def __repr__(self) -> str:
        champs = ", ".join(f"{k}={v!r}" for k, v in self.to_dict().items() if k != "type")
        return f"{type(self).__name__}({champs})"


Document._types["Document"] = Document   # la classe de base elle-même


class Livre(Document):
    def __init__(self, titre: str, annee: int, auteur: str) -> None:
        super().__init__(titre, annee)
        if not isinstance(auteur, str) or not auteur.strip():
            raise ValueError("L'auteur doit être une chaîne non vide.")
        self._auteur = auteur

    @property
    def auteur(self) -> str:
        return self._auteur

    def afficher(self) -> None:
        print(f"Livre: {self.titre} par {self.auteur} ({self.annee})")

    def to_dict(self) -> dict:
        return {**super().to_dict(), "auteur": self.auteur}


class Magazine(Document):
    def __init__(self, titre: str, annee: int, numero: int) -> None:
        super().__init__(titre, annee)
        if isinstance(numero, bool) or not isinstance(numero, int) or numero <= 0:
            raise ValueError("Le numéro doit être un entier strictement positif.")
        self._numero = numero

    @property
    def numero(self) -> int:
        return self._numero

    def afficher(self) -> None:
        print(f"Magazine: {self.titre} No. {self.numero} ({self.annee})")

    def to_dict(self) -> dict:
        return {**super().to_dict(), "numero": self.numero}


# --- Extension 2 -------------------------------------------------------------
class Bibliotheque:
    """Contient une liste de documents (composition, pas héritage)."""

    def __init__(self, documents=()) -> None:
        self._documents = []
        for doc in documents:
            self.ajouter(doc)

    def ajouter(self, document: Document) -> None:
        if not isinstance(document, Document):
            raise TypeError("On ne peut ajouter que des Document.")
        self._documents.append(document)

    def rechercher(self, titre: str) -> list:
        """Recherche partielle, insensible à la casse :
        rechercher("prince") trouve "Le Petit Prince"."""
        cle = titre.casefold().strip()
        return [d for d in self._documents if cle in d.titre.casefold()]

    def recents(self, nb_annees: int = 5, annee_reference: int = None) -> list:
        return [d for d in self._documents if d.est_recent(nb_annees, annee_reference)]

    def afficher(self) -> None:
        for doc in self._documents:
            doc.afficher()          # polymorphisme : la bonne version est appelée

    def __len__(self) -> int:
        return len(self._documents)

    def __iter__(self):
        return iter(self._documents)

    # --- JSON ----------------------------------------------------------------
    def to_json(self) -> str:
        return json.dumps([d.to_dict() for d in self._documents],
                          ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, texte: str) -> "Bibliotheque":
        return cls(Document.from_dict(d) for d in json.loads(texte))

    def sauvegarder(self, chemin: str) -> None:
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(self.to_json())

    @classmethod
    def charger(cls, chemin: str) -> "Bibliotheque":
        with open(chemin, encoding="utf-8") as f:
            return cls.from_json(f.read())


if __name__ == "__main__":
    import os
    import tempfile

    # Test
    docs = [
        Livre("1984", 1949, "George Orwell"),
        Magazine("Science & Vie", 2023, 456),
        Livre("Le Petit Prince", 1943, "Antoine de Saint-Exupéry")
    ]

    for d in docs:
        d.afficher()

    # --- Extension 1 : est_recent ------------------------------------------
    print("\n--- Documents récents (5 ans, référence 2026) ---")
    for d in docs:
        print(f"{d.titre:<16} récent : {d.est_recent(annee_reference=2026)}")

    # --- Extension 2 : Bibliotheque.rechercher -----------------------------
    biblio = Bibliotheque(docs)
    print(f"\n--- Recherche dans la bibliothèque ({len(biblio)} documents) ---")
    for requete in ("prince", "SCIENCE", "Harry Potter"):
        resultats = biblio.rechercher(requete)
        print(f"rechercher({requete!r}) -> {len(resultats)} résultat(s)")
        for d in resultats:
            print("   ", end="")
            d.afficher()

    # --- Extension 3 : JSON ------------------------------------------------
    print("\n--- JSON ---")
    print(biblio.to_json())
    chemin = os.path.join(tempfile.mkdtemp(), "bibliotheque.json")
    biblio.sauvegarder(chemin)
    copie = Bibliotheque.charger(chemin)
    print("\nRelue depuis le fichier :")
    copie.afficher()
    print("Identique à l'originale :", list(copie) == list(biblio))
    print("Types reconstruits :", [type(d).__name__ for d in copie])
