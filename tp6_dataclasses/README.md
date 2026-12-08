# TP 6 : Dataclasses

| Fichier | Contenu |
|---|---|
| `ex01_livre.py` | Exercice 1 : `Livre` (`frozen=True, slots=True`), `to_json()`, plus les extensions : `promo()`, `charger_livre()` / `Livre.from_json()`, tri par prix ; comparaison avec `namedtuple` |
| `test_livre.py` | 16 tests de l'exercice 1 |
| `film.py` | Exercice 2 : `Film` (`to_json`, `est_classique`, `from_json`, ordre par note) et `Favoris` (liste de films en JSON) |
| `test_film.py` | 30 tests de l'exercice 2 (cas limites : `None`, types invalides, bornes, JSON mal formé…) |

## Lancer

```bash
python3 ex01_livre.py
python3 film.py
python3 -m unittest -v
```

## Choix de conception

- **Validation dans `__post_init__`** : `@dataclass` génère `__init__` mais ne vérifie rien. `__post_init__` est appelé juste après
  et refuse les valeurs incorrectes : texte vide, `None`, mauvais type, `bool` (qui est un `int` en Python), `nan` / `inf`,
  prix négatif, note hors de [0, 10], année future. Les nombres entiers sont convertis en `float` (`8` → `8.0`) avec
  `object.__setattr__`, seul moyen d'écrire dans un objet gelé, et seulement pendant la construction.
- **Tri par prix / par note** : `order=True` comparerait les champs dans l'ordre de déclaration (donc le **titre** en premier),
  ce qui ne correspond pas à l'énoncé. Je définis `__lt__` avec la clé `(prix, titre, auteur, annee)` (ou `(note, …)` pour `Film`),
  et `@total_ordering` génère `<=`, `>` et `>=`. Les autres champs départagent les égalités, ce qui rend l'ordre **cohérent avec `__eq__`** :
  deux objets différents ne sont jamais « ni plus petits ni plus grands » l'un que l'autre.
- **`promo()`** utilise `dataclasses.replace()` : une copie qui repasse par la validation. Le prix doit vraiment baisser.
- **`from_json()`** refuse les champs manquants **et** les champs en trop, puis le constructeur valide les valeurs. Ainsi un JSON
  `{"note": "8.8"}` ou `{"note": 42}` est refusé.
- **`Favoris`** est une dataclass **non gelée** (on y ajoute et retire des films), mais les `Film` qu'elle contient restent immuables.
  `field(default_factory=list)` donne à chaque objet sa propre liste. La liste interne n'est exposée qu'en `tuple` et les doublons sont refusés.
- **Années** : un film doit dater de 1888 (plus ancien film conservé) à l'année en cours. `est_classique()` : `annee < 2000`,
  donc un film de 2000 n'est pas un classique (testé).

### dataclass ou namedtuple ?
| | `@dataclass(frozen=True, slots=True)` | `namedtuple` |
|---|---|---|
| Immuable | oui | oui |
| Validation des valeurs | oui (`__post_init__`) | non (`prix="gratuit"` est accepté) |
| Égal à un tuple ordinaire | non | **oui**, ce qui peut cacher des bugs |
| Indexable `x[0]`, dépaquetable | non | oui |
| Méthodes, ordre personnalisé | facile | possible, mais en sous-classant |
| Mémoire (Python 3.14) | 64 octets | 80 octets |
