"""Exercice 1 : gestion des employés.

Notions : classe de base / classes dérivées, super() pour réutiliser le
constructeur parent, redéfinition (override) de salaire_total(),
polymorphisme : __str__ est écrit UNE fois dans Employe, mais appelle
self.salaire_total(), donc la version de la bonne sous-classe.
"""


class Employe:
    def __init__(self, nom: str, salaire_base: float) -> None:
        if not isinstance(nom, str) or not nom.strip():
            raise ValueError("Le nom doit être une chaîne non vide.")
        self._nom = nom
        self.salaire_base = salaire_base     # passe par le setter validé

    # "- nom" dans l'UML : attribut interne, exposé en lecture seule.
    @property
    def nom(self) -> str:
        return self._nom

    @property
    def salaire_base(self) -> float:
        return self._salaire_base

    @salaire_base.setter
    def salaire_base(self, valeur: float) -> None:
        self._salaire_base = _verifier_montant(valeur, "Le salaire de base")

    def salaire_total(self) -> float:
        return self.salaire_base

    def __str__(self) -> str:
        # self.salaire_total() est résolu à l'EXÉCUTION selon le type réel
        # de l'objet : Manager.salaire_total pour un Manager, etc.
        return f"{self.nom} gagne {self.salaire_total()} €"

    def __repr__(self) -> str:
        return f"{type(self).__name__}(nom={self.nom!r}, salaire_base={self.salaire_base!r})"


class Manager(Employe):
    def __init__(self, nom: str, salaire_base: float, prime: float) -> None:
        super().__init__(nom, salaire_base)  # le parent gère nom + salaire
        self.prime = prime                   # le fils ajoute SA donnée

    @property
    def prime(self) -> float:
        return self._prime

    @prime.setter
    def prime(self, valeur: float) -> None:
        self._prime = _verifier_montant(valeur, "La prime")

    def salaire_total(self) -> float:
        # On réutilise le calcul du parent au lieu de le recopier.
        return super().salaire_total() + self.prime

    def __repr__(self) -> str:
        return (f"Manager(nom={self.nom!r}, salaire_base={self.salaire_base!r}, "
                f"prime={self.prime!r})")


class Developpeur(Employe):
    # Règle du TP : 500 € pour Python, 300 € pour les autres technologies.
    # Rangée dans un attribut de classe pour être modifiable en un seul endroit.
    BONUS_PAR_TECHNOLOGIE = {"python": 500}
    BONUS_PAR_DEFAUT = 300

    def __init__(self, nom: str, salaire_base: float, technologie: str) -> None:
        super().__init__(nom, salaire_base)
        if not isinstance(technologie, str) or not technologie.strip():
            raise ValueError("La technologie doit être une chaîne non vide.")
        self._technologie = technologie.strip()

    @property
    def technologie(self) -> str:
        return self._technologie

    def bonus(self) -> float:
        # casefold() : "Python", "python" et "PYTHON" donnent le même bonus.
        cle = self.technologie.casefold()
        return self.BONUS_PAR_TECHNOLOGIE.get(cle, self.BONUS_PAR_DEFAUT)

    def salaire_total(self) -> float:
        return super().salaire_total() + self.bonus()

    def __repr__(self) -> str:
        return (f"Developpeur(nom={self.nom!r}, salaire_base={self.salaire_base!r}, "
                f"technologie={self.technologie!r})")


def _verifier_montant(valeur, libelle: str) -> float:
    # bool hérite de int : True serait accepté comme 1 €, on l'exclut.
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
        raise TypeError(f"{libelle} doit être un nombre.")
    if valeur != valeur or valeur < 0 or valeur == float("inf"):
        raise ValueError(f"{libelle} doit être un nombre positif et fini.")
    return valeur


def masse_salariale(employes) -> float:
    """Polymorphisme : on n'a pas besoin de savoir de quel type est chacun."""
    return sum(e.salaire_total() for e in employes)


if __name__ == '__main__':
    e = Employe("Alice", 2000)
    m = Manager("Bob", 2500, 800)
    d = Developpeur("Charlie", 2200, "Python")

    for personne in [e, m, d]:
        print(personne)

    # --- Au-delà du résultat attendu ----------------------------------
    print("\n--- Détail (repr) ---")
    for personne in [e, m, d]:
        print(repr(personne))

    print("\n--- Héritage ---")
    print("Manager est un Employe :", issubclass(Manager, Employe))
    print("Bob est un Employe :", isinstance(m, Employe))
    print("Alice est un Manager :", isinstance(e, Manager))
    print("Ordre de recherche (MRO) de Developpeur :",
          [c.__name__ for c in Developpeur.__mro__])

    print("\n--- Polymorphisme ---")
    dev_java = Developpeur("Dina", 2200, "Java")
    print(dev_java)                      # bonus 300 au lieu de 500
    print("Masse salariale :", masse_salariale([e, m, d, dev_java]), "€")

    print("\n--- Validation ---")
    for creer in (lambda: Employe("", 2000),
                  lambda: Employe("Eve", -100),
                  lambda: Manager("Bob", 2500, "800")):
        try:
            creer()
        except (ValueError, TypeError) as err:
            print(f"{type(err).__name__}: {err}")
