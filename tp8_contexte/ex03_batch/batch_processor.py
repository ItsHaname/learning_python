"""Exercice 3 : BatchProcessor, traitement par lots d'un fichier CSV.

    with BatchProcessor("operations.csv", "journal.log") as lot:
        rapport = lot.traiter()

- __enter__ ouvre le journal PUIS le CSV, et écrit « DÉBUT DU LOT ».
- traiter() exécute chaque ligne et journalise son début et sa fin.
- __exit__ écrit « FIN DU LOT » (succès ou échec) et ferme LES DEUX
  fichiers, même si une exception a eu lieu pendant le traitement.

Format du CSV : une opération par ligne, séparateur « ; »

    operation;argument1;argument2...
    addition;3;4.5
    majuscules;bonjour

Les lignes vides et celles qui commencent par « # » sont ignorées.

Contrainte respectée : seuls contextlib, datetime et csv sont importés.
"""
import csv
from contextlib import ExitStack
from datetime import datetime


# =============================================================================
# Exceptions
# =============================================================================
class BatchError(Exception):
    """Base des erreurs du BatchProcessor."""


class ErreurLecture(BatchError):
    """Le CSV est introuvable, illisible ou mal formé."""


class ErreurEcriture(BatchError):
    """Le journal ne peut pas être ouvert ou écrit."""


class OperationInvalide(BatchError):
    """Une ligne du CSV décrit une opération incorrecte."""


# =============================================================================
# Traitement simulé
# =============================================================================
def _nombres(arguments):
    if not arguments:
        raise OperationInvalide("au moins un nombre est attendu")
    try:
        return [float(a.replace(",", ".")) for a in arguments]
    except ValueError:
        raise OperationInvalide(f"arguments non numériques : {arguments}") from None


def _un_texte(arguments):
    if len(arguments) != 1:
        raise OperationInvalide(f"un seul texte attendu, {len(arguments)} reçu(s)")
    return arguments[0]


def _diviser(arguments):
    if len(arguments) != 2:
        raise OperationInvalide("division : exactement 2 nombres attendus")
    a, b = _nombres(arguments)
    if b == 0:
        raise OperationInvalide("division par zéro")
    return a / b


def _produit(nombres):
    resultat = 1.0
    for n in nombres:
        resultat *= n
    return resultat


OPERATIONS = {
    "afficher":       lambda args: " ".join(args),
    "majuscules":     lambda args: _un_texte(args).upper(),
    "inverser":       lambda args: _un_texte(args)[::-1],
    "addition":       lambda args: sum(_nombres(args)),
    "multiplication": lambda args: _produit(_nombres(args)),
    "division":       _diviser,
}



def traitement_simule(operation, arguments):
    try:
        fonction = OPERATIONS[operation.lower()]
    except KeyError:
        raise OperationInvalide(f"opération inconnue « {operation} » "
                                f"(connues : {', '.join(OPERATIONS)})") from None
    return fonction(arguments)


# =============================================================================
# Rapport
# =============================================================================
class Rapport:
    def __init__(self):
        self.resultats = []         # (numéro de ligne, opération, résultat)
        self.erreurs = []           # (numéro de ligne, opération, message)

    @property
    def nb_succes(self):
        return len(self.resultats)

    @property
    def nb_erreurs(self):
        return len(self.erreurs)

    def __str__(self):
        return f"{self.nb_succes} opération(s) réussie(s), {self.nb_erreurs} en erreur"


# =============================================================================
# Le gestionnaire de contexte
# =============================================================================
class BatchProcessor:
    def __init__(self, chemin_csv, chemin_journal="journal.log", traitement=None,
                 separateur=";", arreter_sur_erreur=False):
        self.chemin_csv = chemin_csv
        self.chemin_journal = chemin_journal
        self.traitement = traitement or traitement_simule
        self.separateur = separateur
        self.arreter_sur_erreur = arreter_sur_erreur
        self._csv = None
        self._journal = None
        self._pile = None
        self.rapport = None

    # --- ouverture ---------------------------------------------------------
    def __enter__(self):
        # ExitStack sert ici de "filet" : si le CSV ne s'ouvre pas, le
        # journal déjà ouvert est refermé automatiquement (car __exit__ ne
        # sera pas appelé si __enter__ échoue).
        with ExitStack() as pile:
            try:
                self._journal = pile.enter_context(
                    open(self.chemin_journal, "a", encoding="utf-8"))
            except OSError as e:
                raise ErreurEcriture(
                    f"Impossible d'ouvrir le journal « {self.chemin_journal} » : {e}") from e

            try:
                self._csv = pile.enter_context(
                    open(self.chemin_csv, encoding="utf-8-sig", newline=""))
            except OSError as e:
                self._ecrire_journal(f"ERREUR ouverture du CSV « {self.chemin_csv} » : {e}")
                raise ErreurLecture(
                    f"Impossible d'ouvrir le CSV « {self.chemin_csv} » : {e}") from e

            self._ecrire_journal(f"DÉBUT DU LOT {self.chemin_csv}")
            # Tout s'est bien passé : on garde les fichiers ouverts, et
            # la responsabilité de les fermer passe à __exit__.
            self._pile = pile.pop_all()
        return self

    # --- fermeture -----------------------------------------------------------
    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if exc_type is None:
                bilan = f" ({self.rapport})" if self.rapport else ""
                self._ecrire_journal(f"FIN DU LOT : succès{bilan}")
            else:
                self._ecrire_journal(f"FIN DU LOT : ÉCHEC ({exc_type.__name__}: {exc_val})")
        except ErreurEcriture:
            # Le journal n'est plus écrivable : on ferme quand même, et l'on
            # ne masque pas l'exception d'origine du bloc s'il y en a une.
            if exc_type is None:
                raise
        finally:
            self._pile.close()                  # ferme le CSV puis le journal
        return False                            # on ne cache jamais l'erreur

    @property
    def fichiers_fermes(self):
        return all(f is None or f.closed for f in (self._csv, self._journal))

    # --- traitement --------------------------------------------------------
    def traiter(self):
        if self._csv is None or self._csv.closed:
            raise BatchError("traiter() doit être appelé dans un bloc with.")
        self.rapport = Rapport()
        lecteur = csv.reader(self._csv, delimiter=self.separateur)
        try:
            for champs in lecteur:
                numero = lecteur.line_num
                champs = [c.strip() for c in champs]
                if not any(champs) or champs[0].startswith("#"):
                    continue
                self._traiter_ligne(numero, champs[0], [c for c in champs[1:] if c])
        except (csv.Error, UnicodeDecodeError) as e:
            self._ecrire_journal(f"ERREUR lecture du CSV : {e}")
            raise ErreurLecture(f"CSV illisible (ligne {lecteur.line_num}) : {e}") from e
        return self.rapport

    def _traiter_ligne(self, numero, operation, arguments):
        self._ecrire_journal(f"  ligne {numero} DÉBUT {operation} {arguments}")
        try:
            resultat = self.traitement(operation, arguments)
        except OperationInvalide as e:
            self._ecrire_journal(f"  ligne {numero} ERREUR {e}")
            self.rapport.erreurs.append((numero, operation, str(e)))
            if self.arreter_sur_erreur:
                raise
            return
        # Toute AUTRE exception (bug du traitement...) remonte telle quelle :
        # __exit__ la journalisera et fermera les fichiers.
        self._ecrire_journal(f"  ligne {numero} FIN -> {resultat!r}")
        self.rapport.resultats.append((numero, operation, resultat))

    def _ecrire_journal(self, message):
        try:
            self._journal.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S.%f}] {message}\n")
            self._journal.flush()
        except (OSError, ValueError) as e:      # ValueError : fichier déjà fermé
            raise ErreurEcriture(f"Écriture impossible dans le journal : {e}") from e


if __name__ == "__main__":
    # À lancer depuis le dossier ex03_batch (operations.csv y est fourni).
    print("=== Lot normal ===")
    with BatchProcessor("operations.csv", "journal.log") as lot:
        rapport = lot.traiter()
    for numero, operation, resultat in rapport.resultats:
        print(f"  ligne {numero:>2} {operation:<15} -> {resultat}")
    for numero, operation, message in rapport.erreurs:
        print(f"  ligne {numero:>2} {operation:<15} ✗ {message}")
    print(rapport, "| fichiers fermés :", lot.fichiers_fermes)

    print("\n=== Exception pendant le traitement ===")

    def traitement_qui_plante(operation, arguments):
        if operation == "division":
            raise RuntimeError("panne du service de calcul")
        return traitement_simule(operation, arguments)

    lot = BatchProcessor("operations.csv", "journal.log", traitement=traitement_qui_plante)
    try:
        with lot:
            lot.traiter()
    except RuntimeError as e:
        print(f"RuntimeError: {e}")
    print("Fichiers fermés malgré l'exception :", lot.fichiers_fermes)

    print("\n=== Fichier absent ===")
    try:
        with BatchProcessor("absent.csv", "journal.log") as lot:
            lot.traiter()
    except ErreurLecture as e:
        print(f"ErreurLecture: {e}")

    print("\nDétail de chaque étape dans journal.log")
