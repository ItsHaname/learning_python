# TP 5 : Exceptions

| Fichier | Contenu |
|---|---|
| `ex01_compte_bancaire.py` | Exercice 1 : `SoldeInsuffisantException` et `CompteBancaire`, plus les extensions : exception pour les montants négatifs, journal des erreurs dans `erreurs_banque.log`, hiérarchie `TransactionException` |
| `ex02_reservation.py` | Exercice 2 : hiérarchie `ReservationException` et `Evenement`, plus les extensions : journal de toutes les tentatives, file d'attente, identifiant unique par réservation |
| `test_ex01_ex02.py` | 14 tests des exercices 1 et 2 |
| `ex03_import_csv/csv_reader.py` | Exercice 3 : exceptions et `charger_csv(chemin)` |
| `ex03_import_csv/main.py` | Point d'entrée : messages pour l'utilisateur, journal `erreurs.log` |
| `ex03_import_csv/tests_csv.py` | 28 tests unitaires de l'import CSV |
| `ex03_import_csv/donnees/` | Fichiers CSV d'exemple (valide, prix texte, prix négatif, colonne manquante) |

## Lancer

```bash
python3 ex01_compte_bancaire.py
python3 ex02_reservation.py
python3 -m unittest -v test_ex01_ex02

cd ex03_import_csv
python3 main.py                            # démo sur les 5 cas (dont un fichier absent)
python3 main.py donnees/articles_valides.csv
python3 -m unittest -v tests_csv
```

Les fichiers `.log` sont créés à l'exécution et ignorés par git.

## Choix de conception

### Hiérarchies d'exceptions
```
Exception                        Exception                         Exception
 └ TransactionException           └ ReservationException            └ CsvException
    ├ SoldeInsuffisantException      ├ CapaciteDepasseeException        ├ FichierIntrouvableException
    └ MontantInvalideException       ├ NombreInvalideException          ├ LigneInvalideException
       └ MontantNegatifException     ├ NomClientInvalideException       └ PrixNegatifException
                                     └ ReservationIntrouvableException
```
- Grâce à une classe de base par domaine, un seul `except` attrape toutes les erreurs d'un domaine, ou bien on attrape
  une erreur précise. Les `except` vont **du plus précis au plus général**.
- Les exceptions **portent des données** en plus du message : `solde`, `montant`, `manque`, `places_restantes`, `numero_ligne`, `chemin`.
  L'appelant peut ainsi construire son propre message.
- **`raise ... from cause`** : l'erreur technique d'origine (`ValueError`, `AttributeError`, `PermissionError`…) est conservée
  dans `__cause__`, mais l'appelant ne manipule que des exceptions métier.

### Journalisation
- Chaque module a son logger (`banque`, `reservation`, `csv_reader`) avec un `NullHandler` : importer un module n'affiche rien
  et ne crée aucun fichier. C'est le programme principal qui choisit le fichier de log.
- L'erreur est journalisée **avant** d'être levée, donc même si l'appelant l'attrape et l'ignore, elle reste tracée.

### Exercice 1
- Un retrait refusé ne modifie pas le solde. `virer()` montre un **rollback** : si le dépôt chez le destinataire échoue,
  le retrait est annulé.

### Exercice 2
- `places_reservees` est **calculé** à partir des réservations, donc ce compteur ne peut jamais être faux.
- File d'attente **FIFO équitable** : tant que des clients attendent, une nouvelle demande ne peut pas passer devant, même si
  elle est petite. Quand une réservation est annulée, la file est servie dans l'ordre d'arrivée.
- Une demande plus grande que la salle entière est refusée tout de suite au lieu d'être mise en attente.

### Exercice 3
- `csv_reader.py` ne contient **aucun `print`** (un test le vérifie) : il renvoie des données ou lève une exception.
  Seul `main.py` affiche quelque chose.
- Prix « abc » → `LigneInvalideException` ; prix `<= 0` → `PrixNegatifException`. L'énoncé demande un prix `> 0`, donc 0 est refusé
  avec la même exception. `nan` et `inf`, que `float()` accepte, sont refusés.
- Le module `csv` gère les guillemets (`"Lot ; 3 stylos"`). La lecture se fait en `utf-8-sig`, ce qui supprime le BOM ajouté par Excel.
- Acceptés en plus : une ligne d'en-tête `id;nom;prix` en premier, et la virgule décimale (`12,50`).
- Refusés en plus : id non entier ou en double, nom vide.
- Les numéros de ligne correspondent au fichier réel (les lignes vides sont comptées). L'import s'arrête à la
  première erreur et ne renvoie jamais une liste partielle.
- `main.py` renvoie le code de sortie 1 si un import a échoué, pour pouvoir l'utiliser dans un script.
