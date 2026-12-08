# TP 2 : Encapsulation

| Fichier | Contenu |
|---|---|
| `ex01_compte_bancaire.py` | Exercice 1 : `CompteBancaire` (`_titulaire` protégé, `__solde` privé, `solde` en lecture seule) + extensions : historique `_operations`, `CompteEpargne` (taux annuel, `calculer_interet()`), protection par `__setattr__` |
| `ex02_client_compte.py` | Exercice 2 : composition `Client` <>-- `CompteBancaire` + extensions : identifiant unique, plusieurs comptes par client, relevé horodaté |
| `test_tp2.py` | 12 tests unitaires des deux exercices |

## Lancer

```bash
python3 ex01_compte_bancaire.py
python3 ex02_client_compte.py
python3 -m unittest -v
```

## Remarques

- `compte.solde = 500` lève bien une `AttributeError`. Le message dépend de la version de Python :
  `can't set attribute 'solde'` jusqu'à 3.10, `property 'solde' of 'CompteBancaire' object has no setter` à partir de 3.11.
- Les montants invalides (négatifs, nuls, `nan`, `inf`, texte, booléens) lèvent `ValueError` / `TypeError`
  au lieu d'un simple `print`. Le solde n'est donc jamais modifié par erreur, et l'appelant sait que l'opération a échoué.
- `CompteEpargne` ne peut pas écrire `self.__solde` : le name mangling le transformerait en `_CompteEpargne__solde`.
  Elle passe donc par la méthode protégée `_crediter()` de la classe mère.
- Dans l'exercice 2, `nom` et `compte` sont des propriétés en lecture seule (le `-` du diagramme UML).
  On peut utiliser le compte (`cli.compte.deposer(300)`) sans pouvoir le remplacer.
