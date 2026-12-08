"""Exercice 1 : exceptions personnalisées pour un compte bancaire.

Notions : créer ses propres exceptions (héritage d'Exception), les
lever avec raise, les intercepter avec try / except, et organiser une
hiérarchie pour pouvoir attraper "toutes les erreurs de transaction"
d'un coup ou seulement une erreur précise.

Extensions réalisées :
  1. exception personnalisée pour les dépôts négatifs (MontantNegatifException) ;
  2. journalisation automatique des erreurs dans un fichier ;
  3. hiérarchie d'exceptions financières :

        Exception
          └── TransactionException
                ├── SoldeInsuffisantException
                └── MontantInvalideException      (pas un nombre, nan, inf)
                      └── MontantNegatifException (<= 0)
"""
import logging
import math

# Logger du module. Le NullHandler évite tout affichage tant que le
# programme principal n'a pas choisi où écrire (voir configurer_journal).
journal = logging.getLogger("banque")
journal.addHandler(logging.NullHandler())


# =============================================================================
# Hiérarchie d'exceptions
# =============================================================================
class TransactionException(Exception):
    """Base de toutes les erreurs financières : un seul except suffit
    pour les attraper toutes."""

    def __init__(self, message, montant=None):
        super().__init__(message)
        self.montant = montant


class SoldeInsuffisantException(TransactionException):
    def __init__(self, message, solde=None, montant=None):
        super().__init__(message, montant)
        self.solde = solde              # le code appelant peut consulter les chiffres

    @property
    def manque(self):
        if self.solde is None or self.montant is None:
            return None
        return self.montant - self.solde


class MontantInvalideException(TransactionException):
    """Le montant n'est pas un nombre utilisable."""


class MontantNegatifException(MontantInvalideException):
    """Le montant est nul ou négatif."""


# =============================================================================
class CompteBancaire:
    def __init__(self, nom, solde=0):
        if not isinstance(nom, str) or not nom.strip():
            raise ValueError("Le nom du titulaire est obligatoire.")
        if solde != 0:
            self._verifier_montant(solde, "solde initial")
        self._nom = nom
        self._solde = solde

    # "- nom", "- solde" dans l'UML : lecture seule depuis l'extérieur.
    @property
    def nom(self):
        return self._nom

    @property
    def solde(self):
        return self._solde

    def _verifier_montant(self, montant, operation):
        """Lève l'exception adaptée ; l'erreur est journalisée AVANT d'être levée."""
        if isinstance(montant, bool) or not isinstance(montant, (int, float)) \
                or not math.isfinite(montant):
            erreur = MontantInvalideException(
                f"Montant invalide pour {operation} : {montant!r}.", montant)
        elif montant <= 0:
            erreur = MontantNegatifException(
                f"Le montant d'un {operation} doit être positif (reçu : {montant}).", montant)
        else:
            return
        journal.error("[%s] %s: %s", self._nom if hasattr(self, "_nom") else "?",
                      type(erreur).__name__, erreur)
        raise erreur

    def deposer(self, montant):
        self._verifier_montant(montant, "dépôt")
        self._solde += montant
        journal.info("[%s] dépôt de %s, nouveau solde %s", self._nom, montant, self._solde)

    def retirer(self, montant):
        self._verifier_montant(montant, "retrait")
        if montant > self._solde:
            journal.error("[%s] SoldeInsuffisantException: retrait de %s refusé (solde %s)",
                          self._nom, montant, self._solde)
            raise SoldeInsuffisantException("Solde insuffisant pour ce retrait.",
                                            solde=self._solde, montant=montant)
        self._solde -= montant
        journal.info("[%s] retrait de %s, nouveau solde %s", self._nom, montant, self._solde)

    def virer(self, destinataire, montant):
        """Exemple d'exception "enveloppée" : si le dépôt échoue, on annule
        le retrait (rollback) et on relance avec raise ... from ..."""
        self.retirer(montant)
        try:
            destinataire.deposer(montant)
        except Exception as e:
            self._solde += montant                     # on rend l'argent
            journal.error("[%s] virement de %s annulé et remboursé : %s",
                          self._nom, montant, e)
            raise TransactionException(f"Virement vers {destinataire!r} annulé.",
                                       montant) from e

    def afficher(self):
        print(f"Compte: {self._nom}, Solde: {self._solde}€")


def configurer_journal(chemin="erreurs_banque.log"):
    """Extension 2 : écrit les erreurs (et les opérations) dans un fichier."""
    gestionnaire = logging.FileHandler(chemin, encoding="utf-8")
    gestionnaire.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(message)s"))
    journal.addHandler(gestionnaire)
    journal.setLevel(logging.INFO)
    return gestionnaire


if __name__ == "__main__":
    configurer_journal()

    # --- Exemple du TP ---------------------------------------------------------
    try:
        compte = CompteBancaire("Alice", 100)
        compte.afficher()
        compte.retirer(150)
    except SoldeInsuffisantException as e:
        print("Erreur:", e)

    # --- Extensions --------------------------------------------------------------
    print("\n--- Hiérarchie d'exceptions ---")
    compte = CompteBancaire("Bob", 200)
    for operation, montant in [(compte.deposer, -50), (compte.retirer, "abc"),
                               (compte.retirer, 500), (compte.deposer, 30)]:
        try:
            operation(montant)
        except MontantNegatifException as e:          # la plus précise d'abord
            print(f"Montant négatif  -> {e}")
        except TransactionException as e:             # puis toutes les autres
            print(f"{type(e).__name__:<25} -> {e}")
        else:
            print(f"Opération réussie -> solde {compte.solde}€")

    print("\n--- Informations portées par l'exception ---")
    try:
        compte.retirer(1000)
    except SoldeInsuffisantException as e:
        print(f"{e} Solde : {e.solde}€, demandé : {e.montant}€, il manque {e.manque}€.")

    print("\n--- Virement annulé (raise ... from ...) ---")
    try:
        compte.virer("pas un compte", 50)
    except TransactionException as e:
        print(f"{e} Cause : {type(e.__cause__).__name__}")
    finally:
        print(f"Solde de Bob intact : {compte.solde}€")

    print("\nLes erreurs ont été écrites dans erreurs_banque.log")
