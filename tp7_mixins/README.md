# TP 7 : Mixins

| Fichier | Contenu |
|---|---|
| `ex01_document.py` | Exercice 1 : `Horodatable`, `Validable` et `Document`, plus les extensions : `Serializable` (avec `abc.ABC` et la méthode abstraite `to_dict`), `Historisable` |
| `ex02_contrat.py` | Exercice 2 : `Serializable`, `Historisable`, `Journalisable` et `Contrat`, plus les extensions : `Horodatable`, export CSV / XML, classes `Client` et `Commande` |
| `ex03_taches.py` | Exercice 3 : `Tache` composée de `ValidationMixin`, `HistoriqueMixin` et `JournalisationMixin` |
| `test_mixins.py` | 26 tests unitaires des 3 exercices |

## Lancer

```bash
python3 ex01_document.py
python3 ex02_contrat.py
python3 ex03_taches.py
python3 -m unittest -v
```

## Choix de conception

### `__init__` coopératifs
Les mixins qui ont un état (`Historisable`, `Horodatable`, `HistoriqueMixin`) l'initialisent puis appellent `super().__init__()`.
La classe métier fait un seul `super().__init__()`, et chaque mixin du MRO s'initialise, quel que soit l'ordre ou le nombre de mixins.
C'est plus sûr que d'appeler `Historisable.__init__(self)` par son nom, comme dans l'énoncé : cette façon oublie les autres mixins dès qu'on en ajoute un.

### Exercice 2 : corrections du code de l'énoncé
1. **Bug** : `to_json()` sérialisait tout `__dict__`, y compris `historique`, qui contient des `datetime`. Après un premier `modifier()`,
   `json.dumps` lève `TypeError: Object of type datetime is not JSON serializable`. J'ai vérifié ce comportement en exécutant le code de l'énoncé.
2. `"Révisé"` serait sorti sous la forme `"Révisé"`. Il faut `ensure_ascii=False` pour obtenir la sortie attendue.
3. `enregistrer_etat()` copiait `__dict__` **avec l'historique lui-même** : chaque état archivé contenait tous les précédents.

**Règle adoptée** : les données métier sont les attributs **publics**, et l'état interne des mixins commence par `_`.
`to_json`, `enregistrer_etat`, `to_csv` et `to_xml` n'exportent que les données métier. `copy.deepcopy` protège les états archivés.

Autres choix pour l'exercice 2 :
- `from_json` transforme un champ manquant ou inconnu en `ValueError` claire.
- `restaurer()` revient à un état archivé.
- L'export CSV passe par le module `csv`, qui gère les guillemets si une valeur contient `;`.
- L'export XML passe par `ElementTree`, qui échappe `<`, `>` et `&`.

### Exercice 3 : mixins chaînés par `__setattr__`
Les trois mixins redéfinissent `__setattr__` et appellent `super().__setattr__()`. Une affectation traverse donc la chaîne du MRO :

```
Tache -> JournalisationMixin -> HistoriqueMixin -> ValidationMixin -> object
          (trace si succès)      (archive si succès)  (refuse si invalide)
```

- **« Le titre est toujours renseigné »** : la règle s'applique à la création, dans `mettre_a_jour()`, **et** en cas d'affectation directe
  (`tache.titre = ""` est refusé).
- **Une modification refusée ne laisse aucune trace** : la validation a lieu avant l'écriture, donc rien n'est archivé ni journalisé (c'est testé).
- Une mise à jour avec la même description ne crée pas de version (journal : « description inchangée »).
- `datetime.datetime.now()` sert au journal et à l'historique, et `copy.deepcopy` clone les anciennes versions, comme le demandent les contraintes.
- **Pas d'héritage hiérarchique** : `Tache` n'a que des mixins comme bases (un test le vérifie). La classe `Projet` réutilise deux des
  mêmes mixins, sans l'historique, pour montrer la modularité.
- Chaque classe configure les mixins par de simples attributs de classe (`champs_obligatoires`, `champs_historises`, `champs_journalises`).
