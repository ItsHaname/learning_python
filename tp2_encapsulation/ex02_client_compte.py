"""Exercice 2 : association entre classes par COMPOSITION.

Un Client "a un" CompteBancaire : il l'utilise sans en hériter.
C'est le Client qui crée ses comptes (losange plein <>-- en UML) :
ils naissent et vivent avec lui.

Extensions réalisées :
  1. identifiant unique pour chaque compte ;
  2. plusieurs comptes liés à un même client (liste) ;
  3. relevé d'opérations horodaté.
"""
import math
from datetime import datetime
from itertools import count


class CompteBancaire:
    # Attribut de CLASSE : un seul compteur partagé par tous les comptes,
    # qui garantit qu'aucun identifiant n'est donné deux fois.
    _prochain_id = count(1)

    def __init__(self, solde_initial: float = 0.0) -> None:
        self._verifier_montant(solde_initial, autoriser_zero=True)
        self.__id = f"CB-{next(CompteBancaire._prochain_id):04d}"
        self.__solde = float(solde_initial)
        self.__operations = []
        self.__enregistrer("ouverture", self.__solde)

    # --- interne ------------------------------------------------------
    @staticmethod
    def _verifier_montant(montant, autoriser_zero: bool = False) -> None:
        if isinstance(montant, bool) or not isinstance(montant, (int, float)):
            raise TypeError("Le montant doit être un nombre.")
        if not math.isfinite(montant):
            raise ValueError("Le montant doit être un nombre fini.")
        if montant < 0 or (montant == 0 and not autoriser_zero):
            raise ValueError("Le montant doit être strictement positif.")

    def __enregistrer(self, libelle: str, montant: float) -> None:
        self.__operations.append((datetime.now(), libelle, montant, self.__solde))

    # --- interface publique ------------------------------------------
    def deposer(self, montant: float) -> None:
        self._verifier_montant(montant)
        self.__solde += montant
        self.__enregistrer("dépôt", montant)

    def retirer(self, montant: float) -> None:
        self._verifier_montant(montant)
        if montant > self.__solde:
            raise ValueError("Fonds insuffisants.")
        self.__solde -= montant
        self.__enregistrer("retrait", montant)

    def get_solde(self) -> float:
        return self.__solde

    @property
    def identifiant(self) -> str:
        """Lecture seule : un identifiant ne change jamais."""
        return self.__id

    def releve(self) -> str:
        """Extension 3 : relevé texte, une ligne horodatée par opération."""
        lignes = [f"Relevé du compte {self.__id}",
                  f"{'Date':<19}  {'Opération':<10}{'Montant':>10}{'Solde':>10}"]
        for date, libelle, montant, solde in self.__operations:
            lignes.append(f"{date:%Y-%m-%d %H:%M:%S}  {libelle:<10}"
                          f"{montant:>10.2f}{solde:>10.2f}")
        return "\n".join(lignes)

    def __str__(self) -> str:
        return f"{self.__id} : {self.__solde:.2f}€"


class Client:
    def __init__(self, nom: str) -> None:
        if not isinstance(nom, str) or not nom.strip():
            raise ValueError("Le nom du client doit être non vide.")
        self.__nom = nom
        # COMPOSITION : le client fabrique lui-même son compte.
        self.__comptes = [CompteBancaire()]

    @property
    def nom(self) -> str:
        return self.__nom

    @property
    def compte(self) -> CompteBancaire:
        """Compte principal (celui du TP). Lecture seule : on peut
        l'UTILISER (cli.compte.deposer(...)) mais pas le REMPLACER."""
        return self.__comptes[0]

    @property
    def comptes(self) -> tuple:
        """Extension 2 : tous les comptes, en tuple pour que l'extérieur
        ne puisse ni en ajouter ni en retirer directement."""
        return tuple(self.__comptes)

    def ouvrir_compte(self, solde_initial: float = 0.0) -> CompteBancaire:
        compte = CompteBancaire(solde_initial)
        self.__comptes.append(compte)
        return compte

    def trouver_compte(self, identifiant: str) -> CompteBancaire:
        for compte in self.__comptes:
            if compte.identifiant == identifiant:
                return compte
        raise KeyError(f"Aucun compte {identifiant} pour {self.__nom}.")

    def solde_total(self) -> float:
        return sum(c.get_solde() for c in self.__comptes)

    def afficher(self) -> None:
        print(f"Client : {self.__nom}, Solde : {self.compte.get_solde()}€")

    def afficher_comptes(self) -> None:
        print(f"Client : {self.__nom} ({len(self.__comptes)} compte(s))")
        for compte in self.__comptes:
            print(f"  - {compte}")
        print(f"  Total : {self.solde_total():.2f}€")


if __name__ == "__main__":
    # --- Utilisation demandée par le TP --------------------------------
    cli = Client("Yassir")
    cli.compte.deposer(300)
    cli.compte.retirer(50)
    cli.afficher()

    # --- Encapsulation du solde ----------------------------------------
    print("\n--- Encapsulation ---")
    try:
        cli.compte.retirer(1000)
    except ValueError as e:
        print(f"ValueError: {e}")
    try:
        cli.compte = None  # tentative de remplacer le compte
    except AttributeError:
        print("Impossible de remplacer le compte du client.")
    print("Solde toujours :", cli.compte.get_solde())

    # --- Extensions 1 et 2 : identifiants + plusieurs comptes ------------
    print("\n--- Plusieurs comptes ---")
    livret = cli.ouvrir_compte(1000)
    livret.deposer(250)
    cli.afficher_comptes()
    print("Recherche :", cli.trouver_compte(livret.identifiant))

    # --- Extension 3 : relevé horodaté -----------------------------------
    print()
    print(cli.compte.releve())
