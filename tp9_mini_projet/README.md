# TP 9 : Mini-projet — Boutique avec SQLite et MySQL

Gestion de produits et de clients en programmation orientée objet, avec **deux bases de données interchangeables** :
SQLite (base embarquée, un fichier) et MySQL (base distante, un serveur).

## Structure

```
tp9_mini_projet/
├── main.py                  Étape 4 : menu CLI (CRUD) + démo automatique (--demo)
├── boutique/
│   ├── modeles.py           Étape 1 : classes Produit et Client (validation, __str__)
│   ├── exceptions.py        Exceptions communes aux deux bases
│   ├── dao_base.py          Interface commune BoutiqueDAO (classe abstraite)
│   ├── sqlite_dao.py        Étape 2 : implémentation SQLite  (SQLiteDAO)
│   ├── mysql_dao.py         Étape 3 : implémentation MySQL   (MySQLDAO)
│   └── __init__.py          Fabrique creer_dao("sqlite" | "mysql")
├── sql/
│   ├── schema_sqlite.sql    Tables SQLite
│   └── schema_mysql.sql     Tables MySQL
├── tests/
│   ├── test_modeles.py      Produit / Client
│   ├── test_dao.py          Même suite de tests exécutée sur SQLite ET MySQL
│   └── test_main.py         Menu CLI et démo, avec un utilisateur simulé
└── requirements.txt         mysql-connector-python
```

## Installation et lancement

```bash
# SQLite : rien à installer (module sqlite3 inclus dans Python)
python3 main.py --base sqlite          # menu interactif, base boutique.db
python3 main.py --demo --base sqlite   # test automatique d'insertion et de lecture

# MySQL : installer le pilote, puis indiquer le serveur
pip install -r requirements.txt
export BOUTIQUE_MYSQL_HOTE=localhost BOUTIQUE_MYSQL_PORT=3306
export BOUTIQUE_MYSQL_UTILISATEUR=boutique_app BOUTIQUE_MYSQL_MOT_DE_PASSE='...'
python3 main.py --base mysql
python3 main.py --demo                 # démo sur les DEUX bases
```

Pas de serveur MySQL sous la main ? Un conteneur Docker suffit :
```bash
docker run -d --rm --name boutique-mysql -p 127.0.0.1:3306:3306 \
  -e MYSQL_ROOT_PASSWORD=motdepasse_root -e MYSQL_DATABASE=boutique \
  -e MYSQL_USER=boutique_app -e MYSQL_PASSWORD=motdepasse_app mysql:8.4
```

La base `boutique` et ses tables sont **créées automatiquement** au premier lancement (`CREATE DATABASE IF NOT EXISTS`,
`CREATE TABLE IF NOT EXISTS`). Les fichiers `sql/` permettent aussi de les créer à la main.

## Tests

```bash
python3 -m unittest -v                 # SQLite (les tests MySQL sont ignorés)

# avec un serveur MySQL (utilise une base séparée « boutique_test »)
BOUTIQUE_MYSQL_TEST=1 BOUTIQUE_MYSQL_HOTE=127.0.0.1 BOUTIQUE_MYSQL_UTILISATEUR=root \
BOUTIQUE_MYSQL_MOT_DE_PASSE='...' python3 -m unittest -v
```

**74 tests.** Ils ont été exécutés et réussis sur SQLite **et** sur un vrai serveur MySQL 8.4 :
- la démo `--demo` donne **9/9 vérifications sur chaque base** ;
- `TestSQLiteDAO` et `TestMySQLDAO` exécutent **la même suite** (`ContratDAO`) : produits, clients, doublons, prix au centime,
  Unicode, injection SQL, persistance, fermeture ;
- un test vérifie que les deux classes ont **exactement les mêmes méthodes, avec les mêmes signatures**.

## Conception

### Une interface, deux implémentations
`BoutiqueDAO` (`dao_base.py`) est une classe abstraite qui déclare toutes les opérations. `SQLiteDAO` et `MySQLDAO` en héritent et
implémentent chacune ces méthodes avec leur propre SQL. `main.py` ne manipule qu'un `BoutiqueDAO` obtenu par `creer_dao()` :
le même menu fonctionne sur les deux bases, sans aucun `if sqlite ... else mysql`.

| Opération demandée | Méthode |
|---|---|
| Ajouter un produit / un client | `ajouter_produit(produit)`, `ajouter_client(client)` |
| Lister les produits / les clients | `lister_produits()`, `lister_clients()` |
| Rechercher un client par e-mail | `rechercher_client_par_email(email)` (renvoie `None` si absent) |
| Modifier le prix d'un produit | `modifier_prix_produit(id, prix)` |
| En plus, pour le CRUD complet | `trouver_produit(id)`, `supprimer_produit(id)`, `supprimer_client(id)` |

Chaque DAO est aussi un **gestionnaire de contexte** : `with creer_dao("sqlite") as dao:` ferme la connexion à la fin.

### Ce qui change d'une base à l'autre

| | SQLite (`sqlite_dao.py`) | MySQL (`mysql_dao.py`) |
|---|---|---|
| Type | embarquée : un fichier `boutique.db` | serveur distant, réseau, identifiants |
| Pilote | `sqlite3` (inclus dans Python) | `mysql-connector-python` |
| Paramètres SQL | `?` | `%s` |
| Clé auto | `INTEGER PRIMARY KEY AUTOINCREMENT` | `INT UNSIGNED AUTO_INCREMENT` |
| Prix | `REAL` + `CHECK (prix > 0)` | `DECIMAL(10,2)` (exact ; renvoyé en `Decimal`, converti en `float`) |
| E-mail insensible à la casse | `UNIQUE COLLATE NOCASE` | `UNIQUE` + collation `utf8mb4_0900_ai_ci` |
| Doublon | `sqlite3.IntegrityError` (« UNIQUE ») | erreur n° 1062 |
| Base inaccessible | `OperationalError` / `DatabaseError` | erreurs 1045, 2003, 2005, 2013… |
| Transactions | `with connexion:` (commit / rollback) | `commit()` / `rollback()` explicites |
| `rowcount` d'un `UPDATE` | lignes trouvées | lignes **modifiées** (0 si le prix est identique) : on vérifie l'existence à part |

### Gestion des erreurs
Chaque DAO traduit les erreurs de son pilote en exceptions communes (`exceptions.py`) : `BaseInaccessibleError`,
`DoublonError`, `IntrouvableError`, `DonneeInvalideError`. Le menu affiche un message clair et **revient au menu** au lieu de planter.
Cas vérifiés :
- **SQLite** : dossier inexistant, fichier qui n'est pas une base, connexion fermée.
- **MySQL** : serveur arrêté, mauvais mot de passe, hôte inconnu, pilote non installé, connexion fermée.
- Le **mot de passe n'apparaît jamais** dans un message d'erreur (c'est testé).
- `main.py` renvoie le code de sortie 2 si la base est inaccessible au démarrage.

### Qualité des données et sécurité
- **Validation à deux niveaux** :
  - les classes `Produit` / `Client` refusent un prix ≤ 0, `nan`, un texte au lieu d'un nombre, un nom vide ou un e-mail mal formé ;
  - les **contraintes `CHECK` / `UNIQUE` des tables** protègent aussi contre une requête SQL écrite à la main (c'est testé sur les deux bases).
- **Requêtes paramétrées** partout : un nom comme `x'); DROP TABLE produits; --` est enregistré tel quel, sans danger (c'est testé).
  Le nom de la base MySQL, qui ne peut pas être passé en paramètre, est validé par une expression régulière.
- Les identifiants MySQL viennent de **variables d'environnement** : aucun mot de passe n'est écrit dans le code.
- **MySQL** : `COMMIT` aussi après les lectures, sinon une transaction InnoDB ouverte continue à voir une ancienne « photo » de la base.
  La connexion est rétablie automatiquement (`ping(reconnect=True)`) si le serveur l'a coupée.
- **Prix au centime** : les prix sont arrondis à 2 décimales, et MySQL utilise `DECIMAL` plutôt que `FLOAT`.
- La démo **supprime ce qu'elle insère**, même en cas d'échec : elle peut être relancée sans polluer la base.
