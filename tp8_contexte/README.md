# TP 8 : Gestion de contexte avancée

| Fichier | Contenu |
|---|---|
| `ex01_fichiers_temporaires.py` | Exercice 1 : `TempFileWriter` (`__enter__`/`__exit__`), `temp_file()` (`@contextmanager`), `ouvrir_plusieurs()` (`ExitStack`), plus les extensions : logs automatiques, transaction SQLite, reprise sur exception |
| `ex02_connexions.py` | Exercice 2 : `ConnectionManager`, composition avec `ExitStack`, erreur simulée, plus les extensions : `Logger` + mixin + décorateur, horodatage, connexions en parallèle |
| `test_contexte.py` | 18 tests des exercices 1 et 2 |
| `ex03_batch/batch_processor.py` | Exercice 3 : `BatchProcessor` |
| `ex03_batch/operations.csv` | Lot d'exemple (opérations valides et invalides) |
| `ex03_batch/tests_batch.py` | 17 tests de l'exercice 3 |

## Lancer

```bash
python3 ex01_fichiers_temporaires.py
python3 ex02_connexions.py               # crée log.txt dans le dossier courant
python3 -m unittest -v test_contexte

cd ex03_batch
python3 batch_processor.py               # crée journal.log
python3 -m unittest -v tests_batch
```

## Choix de conception

### Exercice 1
- **Pas de `temp.txt` dans le dossier courant** : le code de l'énoncé **écraserait puis supprimerait** un fichier `temp.txt` existant.
  `tempfile.mkstemp()` crée un fichier au nom unique dans le dossier temporaire du système. Un test vérifie qu'un `temp.txt`
  existant n'est pas touché.
- `__exit__` renvoie `False` : le fichier est nettoyé, mais l'exception du bloc **remonte** (elle n'est pas cachée).
  Le nettoyage est dans un `finally`, et `unlink(missing_ok=True)` tolère un fichier déjà supprimé par le bloc.
- Si `__enter__` échoue, `__exit__` n'est **pas** appelé : `__enter__` nettoie donc lui-même ce qu'il a déjà créé.
- **ExitStack** : si l'ouverture du 3e fichier échoue, les 2 premiers sont refermés avant que l'erreur remonte (c'est testé).
- Extensions :
  - **`journalise(nom, cm)`** enveloppe n'importe quel gestionnaire de contexte et trace ouverture, erreur et fermeture.
  - **`transaction_sqlite()`** fait un `COMMIT` si le bloc réussit, un `ROLLBACK` s'il échoue, et **ferme** la connexion dans tous les cas.
    Le `with connexion:` natif de sqlite3 ne ferme pas la connexion.
  - **`Reprise`** : un `__exit__` qui renvoie `True` absorbe l'exception, et le programme continue après le `with`.
    Un bloc `with` ne peut pas se ré-exécuter lui-même : `executer_avec_reprises()` boucle donc, avec une `Reprise` neuve à chaque tentative.

### Exercice 2
- **Correction de l'énoncé** : dans la partie 2, le `\n` de `log.write(...)` est écrit comme un vrai retour à la ligne au milieu
  de la f-string, ce qui provoque une `SyntaxError`.
- `__exit__` signale l'erreur (« Erreur détectée : … ») **et** la laisse remonter (`return False`).
- Avec `ExitStack`, les ressources sont fermées **dans l'ordre inverse** de leur ouverture (connexion, puis fichier de log). C'est testé.
- Si une connexion échoue dans `__enter__`, celles déjà ouvertes par l'`ExitStack` sont refermées.
- Extensions :
  - **`Logger`** est lui-même un gestionnaire de contexte qui ouvre et ferme son fichier.
  - **`JournalisableMixin`** ajoute `log()` à toute classe.
  - Le décorateur **`@journaliser`** trace chaque appel, sa durée et ses échecs. Chaque ligne est **horodatée automatiquement**.
  - **Parallèle** : `ExitStack` ouvre N connexions, et `ThreadPoolExecutor` envoie les requêtes en même temps
    (3 × 0,2 s → 0,2 s au total, c'est testé). Un `threading.Lock`, qui est lui aussi un gestionnaire de contexte, empêche deux threads
    de mélanger leurs lignes de log.

### Exercice 3 : BatchProcessor
- **Contrainte** : `batch_processor.py` n'importe que `csv`, `contextlib` et `datetime`.
- **`__enter__`** ouvre le journal puis le CSV avec un `ExitStack` qui sert de filet : si le CSV est introuvable, le journal déjà
  ouvert est refermé, puisque `__exit__` ne sera pas appelé. `pop_all()` confie ensuite les fichiers à `__exit__`.
- **`__exit__`** écrit « FIN DU LOT : succès » ou « ÉCHEC (type : message) », puis ferme les deux fichiers dans un `finally`, même si
  le journal lui-même est devenu inutilisable.
- **Erreurs explicites** : `ErreurLecture` (CSV absent, illisible, pas en UTF-8), `ErreurEcriture` (journal impossible à ouvrir ou à écrire)
  et `OperationInvalide` (ligne incorrecte). Toutes héritent de `BatchError`. L'erreur technique d'origine reste dans `__cause__`.
- **Une ligne invalide n'arrête pas le lot** : elle est journalisée et comptée dans le `Rapport`. On peut changer ce comportement avec
  `arreter_sur_erreur=True`. Une exception **inattendue** (bug du traitement) arrête le lot, mais les fichiers sont quand même fermés.
- Chaque ligne est journalisée deux fois : « DÉBUT » puis « FIN -> résultat » (ou « ERREUR »), avec son vrai numéro de ligne.
  Le journal est ouvert en mode ajout (`"a"`).
- Le traitement est **injectable** (`traitement=...`). Par défaut, il gère 6 opérations : `afficher`, `majuscules`, `inverser`,
  `addition`, `multiplication` et `division`.
