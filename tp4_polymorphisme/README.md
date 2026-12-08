# TP 4 : Polymorphisme

| Fichier | Contenu |
|---|---|
| `ex01_animaux.py` | Exercice 1 : `Animal` → `Chien`, `Chat`, plus les extensions : `Vache`, collection hétérogène, duck typing avec `Robot` |
| `ex02_formes.py` | Exercice 2 : `Forme` (ABC) → `Cercle`, `Rectangle`, `Triangle`, plus les extensions : `Carre(Rectangle)`, mixin `ColorMixin` |
| `paiements.py` | Exercice 3 : `Paiement` (ABC) → `CarteBancaire`, `PayPal`, `Crypto`, avec `traiter_paiements()` et la démo |
| `test_animaux.py`, `test_formes.py`, `test_paiements.py` | 28 tests unitaires |

## Lancer

```bash
python3 ex01_animaux.py
python3 ex02_formes.py
python3 paiements.py
python3 -m unittest -v
```

## Choix de conception

### Exercice 1
- `Robot` **n'hérite pas** d'`Animal`, mais `faire_parler()` l'accepte quand même : c'est le duck typing.
  La démo montre aussi la limite : un objet sans `parler()` lève une `AttributeError`.

### Exercice 2
- Les dimensions sont validées (nombre fini, strictement positif) et exposées **en lecture seule**.
- `Carre` accepte `Carre(4)` ou `Carre(4, 4)` et refuse `Carre(4, 5)`. Comme `largeur` et `hauteur` ne sont pas modifiables,
  un carré ne peut pas devenir non carré quand on l'utilise comme un `Rectangle` (principe de substitution de Liskov).
- `ColorMixin` se place **avant** la forme (`class CercleColore(ColorMixin, Cercle)`). Ses `super().__init__` et `super().__str__`
  suivent le MRO jusqu'à la forme, et le même mixin colore donc n'importe quelle forme.

### Exercice 3
- **Pas d'`isinstance` dans `traiter_paiements`** : on appelle seulement `payer()`. Les `isinstance` qui restent dans le fichier
  servent uniquement à valider les données dans les constructeurs.
- **Template Method** : `Paiement.payer()` contient la logique commune (refuser un double paiement, construire le message avec
  référence, montant et type). Chaque sous-classe ne redéfinit que `_executer()` et `type_paiement`, qui sont abstraits.
- **Vérifications** : montant positif, fini et avec au plus 2 décimales ; numéro de carte de 13 à 19 chiffres validé par l'**algorithme
  de Luhn** ; CVV de 3 ou 4 chiffres ; format de l'e-mail ; token d'au moins 8 caractères ; réseau crypto dans une liste (BTC, ETH, SOL, USDT) ;
  identifiant de portefeuille alphanumérique.
- **Sécurité** : numéro, CVV, token et wallet sont protégés (`_`) et ne sont jamais affichés en clair
  (`carte **** 1111`, `a***@example.com`, `bc1qxy…0wlh`). Un test le vérifie.
- Un paiement refusé dans `traiter_paiements` est signalé (`ÉCHEC …`) **sans arrêter** les suivants.
- Les numéros de carte de la démo sont des numéros de test publics (`4111 1111 1111 1111`, `5555 5555 5555 4444`).
