# TP 3 : Héritage

| Fichier | Contenu |
|---|---|
| `ex01_employes.py` | Exercice 1 : `Employe` → `Manager` (prime), `Developpeur` (technologie et bonus), avec `super()` et la redéfinition de `salaire_total()` |
| `ex02_bibliotheque.py` | Exercice 2 : `Document` → `Livre`, `Magazine`, plus les extensions : `est_recent()`, `Bibliotheque.rechercher(titre)`, sérialisation JSON |
| `test_tp3.py` | 13 tests unitaires des deux exercices |

## Lancer

```bash
python3 ex01_employes.py
python3 ex02_bibliotheque.py
python3 -m unittest -v
```

## Choix de conception

- **Un seul `__str__` dans `Employe`** : il appelle `self.salaire_total()`, et Python choisit à l'exécution
  la version de la sous-classe. C'est ce qui donne `Bob gagne 3300 €` sans réécrire `__str__`.
  Le diagramme UML montre un `__str__` dans `Manager` et `Developpeur`, mais le résultat attendu utilise le même format
  pour les trois employés. J'ai donc gardé ce format pour `__str__` et ajouté un `__repr__` propre à chaque classe,
  qui affiche les détails (prime, technologie).
- **`super().salaire_total()`** dans les sous-classes plutôt que `self.salaire_base` : si le calcul de base change,
  les sous-classes suivent automatiquement.
- **Bonus développeur** : la règle (500 € pour Python, 300 € sinon) est rangée dans un attribut de classe, et la comparaison
  est insensible à la casse (`"python"` = `"Python"`).
- **Attributs `-` de l'UML** : stockés en protégé (`_nom`, `_titre`…) et exposés par des propriétés. `salaire_base` et `prime`
  ont un setter qui valide la valeur (nombre positif et fini).
- **JSON** : chaque classe ajoute ses champs à `to_dict()` du parent. Le champ `"type"` et un registre rempli par
  `__init_subclass__` permettent de recréer le bon type (`Livre` / `Magazine`) au chargement.
- **`est_recent()`** prend une `annee_reference` facultative (l'année en cours par défaut), ce qui rend les tests
  reproductibles d'une année à l'autre.
