"""Exercice 1 : compte bancaire encapsulé.

Notions : attribut protégé (_titulaire), attribut privé (__solde),
propriété en lecture seule (@property sans setter), validation des
données, séparation interface publique / fonctionnement interne.

Extensions réalisées :
  1. historique des opérations dans la liste _operations ;
  2. classe dérivée CompteEpargne avec taux annuel et calculer_interet() ;
  3. protection des attributs via __setattr__.
"""
import math
from datetime import datetime


class CompteBancaire:
    # Seuls attributs d'instance que la classe a le droit de stocker.
    # __solde est écrit _CompteBancaire__solde à cause du "name mangling" :
    # Python renomme automatiquement tout attribut qui commence par __.
    _ATTRIBUTS_AUTORISES = frozenset(
        {"_titulaire", "_CompteBancaire__solde", "_operations"}
    )

    def __init__(self, titulaire: str, solde_initial: float = 0) -> None:
        if not isinstance(titulaire, str) or not titulaire.strip():
            raise ValueError("Le titulaire doit être un nom non vide.")
        self._verifier_montant(solde_initial, autoriser_zero=True)

        self._titulaire = titulaire          # protégé : convention "interne"
        self.__solde = solde_initial         # privé : name mangling
        self._operations = []                # extension 1 : historique
        self._enregistrer("ouverture", solde_initial)

    # ------------------------------------------------------------------
    # Fonctionnement interne (non destiné à l'utilisateur de la classe)
    # ------------------------------------------------------------------
    def __setattr__(self, nom: str, valeur) -> None:
        """Extension 3 : on refuse tout attribut non prévu.

        - compte.sold = 5 (faute de frappe) ne crée plus un attribut
          fantôme en silence : on lève une AttributeError ;
        - compte.solde = 500 est laissé à object.__setattr__ : comme
          "solde" est une property SANS setter, Python lève lui-même
          l'AttributeError attendue par le TP.
        """
        if nom not in self._ATTRIBUTS_AUTORISES and not hasattr(type(self), nom):
            raise AttributeError(
                f"Impossible de créer l'attribut '{nom}' sur "
                f"{type(self).__name__} : passez par les méthodes publiques."
            )
        super().__setattr__(nom, valeur)

    @staticmethod
    def _verifier_montant(montant, autoriser_zero: bool = False) -> None:
        """Un montant doit être un nombre réel fini, positif."""
        # bool est une sous-classe de int : True vaudrait 1 €, on l'exclut.
        if isinstance(montant, bool) or not isinstance(montant, (int, float)):
            raise TypeError("Le montant doit être un nombre.")
        if not math.isfinite(montant):
            raise ValueError("Le montant doit être un nombre fini.")
        if montant < 0 or (montant == 0 and not autoriser_zero):
            raise ValueError("Montant invalide : il doit être strictement positif.")

    def _enregistrer(self, type_operation: str, montant: float) -> None:
        self._operations.append(
            {
                "date": datetime.now(),
                "type": type_operation,
                "montant": montant,
                "solde_apres": self.__solde,
            }
        )

    def _crediter(self, montant: float, libelle: str) -> None:
        """Point d'entrée PROTÉGÉ pour augmenter le solde.

        Les classes filles ne peuvent pas écrire self.__solde (il
        deviendrait self._CompteEpargne__solde, un AUTRE attribut).
        Elles passent donc par cette méthode, définie ici, dans la
        classe qui possède le solde.
        """
        self._verifier_montant(montant)
        self.__solde += montant
        self._enregistrer(libelle, montant)

    # ------------------------------------------------------------------
    # Interface publique
    # ------------------------------------------------------------------
    def deposer(self, montant: float) -> None:
        self._crediter(montant, "dépôt")

    def retirer(self, montant: float) -> None:
        self._verifier_montant(montant)
        if montant > self.__solde:
            raise ValueError("Fonds insuffisants.")
        self.__solde -= montant
        self._enregistrer("retrait", montant)

    @property
    def solde(self) -> float:
        """Lecture seule : pas de @solde.setter, donc pas d'écriture."""
        return self.__solde

    @property
    def titulaire(self) -> str:
        return self._titulaire

    @property
    def operations(self) -> tuple:
        """Copie de l'historique : l'appelant ne peut pas modifier la
        vraie liste (compte.operations.append(...) est impossible)."""
        return tuple(dict(op) for op in self._operations)

    def afficher_historique(self) -> None:
        print(f"Historique de {self._titulaire} :")
        for op in self._operations:
            print(
                f"  {op['date']:%Y-%m-%d %H:%M:%S}  {op['type']:<10}"
                f"{op['montant']:>10}  -> solde {op['solde_apres']}"
            )

    def __str__(self) -> str:
        return f"Titulaire : {self._titulaire}, Solde : {self.solde} €"


class CompteEpargne(CompteBancaire):
    """Extension 2 : compte d'épargne avec taux d'intérêt annuel."""

    _ATTRIBUTS_AUTORISES = CompteBancaire._ATTRIBUTS_AUTORISES | {"_taux"}

    def __init__(self, titulaire: str, solde_initial: float = 0,
                 taux_annuel: float = 0.03) -> None:
        super().__init__(titulaire, solde_initial)
        self.taux_annuel = taux_annuel       # passe par le setter validé

    @property
    def taux_annuel(self) -> float:
        return self._taux

    @taux_annuel.setter
    def taux_annuel(self, taux: float) -> None:
        if isinstance(taux, bool) or not isinstance(taux, (int, float)):
            raise TypeError("Le taux doit être un nombre.")
        if not 0 <= taux <= 1:
            raise ValueError("Le taux doit être compris entre 0 et 1 (ex. 0.03).")
        self._taux = taux

    def calculer_interet(self, annees: int = 1) -> float:
        """Intérêts composés sur `annees` ans, SANS modifier le solde."""
        if isinstance(annees, bool) or not isinstance(annees, int) or annees < 0:
            raise ValueError("Le nombre d'années doit être un entier positif.")
        return self.solde * ((1 + self._taux) ** annees - 1)

    def appliquer_interet(self) -> float:
        """Verse les intérêts d'une année sur le compte."""
        interet = round(self.calculer_interet(), 2)
        if interet > 0:
            self._crediter(interet, "intérêts")
        return interet

    def __str__(self) -> str:
        return f"{super().__str__()} (épargne, taux {self._taux:.2%})"


if __name__ == "__main__":
    # --- Utilisation demandée par le TP --------------------------------
    compte = CompteBancaire("Ali", 1000)
    compte.deposer(200)
    compte.retirer(150)
    print(compte)
    print("Solde accessible (lecture) :", compte.solde)

    # Tentative de modification directe : AttributeError.
    # (Le message exact dépend de la version de Python :
    #  "can't set attribute 'solde'" jusqu'à 3.10,
    #  "property 'solde' of 'CompteBancaire' object has no setter" ensuite.)
    try:
        compte.solde = 500  # Ne fonctionnera pas
    except AttributeError as e:
        print(f"AttributeError: {e}")

    # --- Vérification de validité -----------------------------------
    print("\n--- Montants invalides ---")
    for action, montant in [(compte.deposer, -50), (compte.retirer, 10_000),
                            (compte.deposer, "100")]:
        try:
            action(montant)
        except (ValueError, TypeError) as e:
            print(f"{type(e).__name__}: {e}")
    print("Solde inchangé :", compte.solde)

    # --- Encapsulation : ce que voit l'extérieur ----------------------
    print("\n--- Encapsulation ---")
    try:
        print(compte.__solde)
    except AttributeError:
        print("compte.__solde n'existe pas depuis l'extérieur (name mangling)")
    try:
        compte.sold = 0          # faute de frappe volontaire
    except AttributeError as e:
        print(f"AttributeError: {e}")

    # --- Extension 1 : historique -----------------------------------
    print()
    compte.afficher_historique()

    # --- Extension 2 : compte épargne -------------------------------
    print("\n--- Compte épargne ---")
    epargne = CompteEpargne("Sara", 2000, taux_annuel=0.035)
    print(epargne)
    print(f"Intérêts sur 1 an : {epargne.calculer_interet():.2f} €")
    print(f"Intérêts sur 5 ans : {epargne.calculer_interet(5):.2f} €")
    epargne.appliquer_interet()
    print(epargne)
    epargne.afficher_historique()
