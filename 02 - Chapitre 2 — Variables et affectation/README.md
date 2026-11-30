# Chapter 2 — Variables and assignment

> ⏱️ **Estimated time:** 2 h 30  ·  🧰 **Prerequisites:** chapter 1 (REPL, scripts)  ·  📁 **Files:** `exercises/` and `solutions/`

## 🎯 Objectives

By the end of this chapter, you will be able to:

1. explain why a variable is a **label** stuck on an object, not a box;
2. choose variable names that are valid, clear and PEP 8 compliant;
3. tell the difference between **reassigning** a name and **modifying** an object;
4. predict the effect of *aliasing* (two names for the same object);
5. use `==` and `is` correctly;
6. assign several variables in one line (unpacking, swapping).

## 🗺️ Chapter map

```
 Label, not box ──► Naming well ──► Reassign ≠ modify ──► == vs is ──► Multiple assignment
     (2.1)             (2.2)             (2.3)              (2.4)            (2.5)
                               └──────── Mini-lab (2.6) · Traps (2.7) ────────┘
```

Legend: **✋ Your turn** = quick exercise · **⚠️ Trap** · **✅ Key point** · **🚀 Going further**

> 💡 **Recommended tool for this chapter:** the *Python Tutor* website (pythontutor.com) draws names and objects with arrows as your code runs. Paste this chapter's examples into it to **see** what happens in memory.

---

## 2.1 A variable is a label, not a box

### The mental model that changes everything

People often picture a variable as a **box** holding a value. In Python, that model leads to mistakes. The right model is a **label**:

- **objects** (the number `3`, the text `"Ali"`, a list…) live in memory;
- a **variable** is a **name** stuck on an object;
- **assignment** `=` sticks the label on the object.

```
x = 3

   x ──────►  ┌─────┐
              │  3  │   int object
              └─────┘
```

> ⚠️ **Reading trap.** Don't read `x = 3` as "x equals 3". Read it as "**the name x refers to the object 3**". `=` is not mathematical equality: `x = x + 1` is perfectly valid.

### Inspecting an object: `type()` and `id()`

```python
>>> x = 3
>>> type(x)       # what kind of object?
<class 'int'>
>>> id(x)         # which exact object? (a unique number while the object exists)
4382101552        # this number differs from machine to machine
```

Here `id()` is an observation tool: two identical `id`s mean **the same object**.

### Two labels, one object: *aliasing*

```python
a = [1, 2]
b = a          # b is stuck on THE SAME object as a
```

```
   a ──┐
       ├──►  [1, 2]
   b ──┘
```

This is not a copy. If the object changes, both names "see" the change. The rest of the chapter builds on this picture.

> ✅ **Key point.** A variable is a name that refers to an object. `=` sticks a name on an object; it doesn't copy anything.

---

## 2.2 Creating and naming a variable well

### The rules (mandatory)

| Rule | ✅ Valid | ❌ Invalid | Error you get |
|---|---|---|---|
| Letters, digits and `_` only | `total_2024` | `price-net`, `my price` | `SyntaxError` |
| Must not start with a digit | `step2` | `2step` | `SyntaxError` |
| No language keywords | `klass` | `class`, `for`, `if` | `SyntaxError` |
| Case matters | `total` ≠ `Total` | — | (no error, but two different variables!) |

> ✋ **Your turn.** In the REPL, type `import keyword` then `keyword.kwlist` to see every reserved word.

### The conventions (strongly recommended)

**PEP 8**, Python's official style guide, recommends:

| Kind of name | Style | Example |
|---|---|---|
| Variable, function | `snake_case` | `customer_count`, `annual_rate` |
| Constant | `UPPERCASE` | `VAT_RATE = 0.2` |
| Value deliberately ignored | `_` | `for _ in range(3):` |

Plus a few common-sense principles:

- **The name states the intent.** `total_with_tax` rather than `m2` or `x`.
- **Use the domain's vocabulary.** `net_amount`, `vat_rate`, and the same words for the same ideas across the whole project.
- **No cryptic abbreviations.** `nb_cst_act` ✗ → `active_customer_count` ✓
- **Plain ASCII.** `cafe_price` rather than `café_price`. Python accepts accents, but some tools don't.

### ⚠️ Never overwrite a built-in name

Python provides built-in names: `list`, `dict`, `str`, `sum`, `type`, `max`, `input`… Nothing stops you from reusing them, and that's exactly the problem:

```python
>>> list = [1, 2, 3]       # the name list no longer refers to the list type…
>>> list("abc")            # …so this fails further down the code
TypeError: 'list' object is not callable
```

The error shows up **far** from the real cause, which makes it hard to find. The fix: a domain name (`customer_list`, `grand_total`). If you've already done it in the REPL, `del list` brings back the original name.

> 💡 In VS Code, built-in names are shown in a particular colour. If your variable takes that colour, rename it.

> ✅ **Key point.** A valid name is not necessarily a good name. A good name is `snake_case`, speaks the domain's language and overwrites no built-in.

---

## 2.3 Reassigning a name ≠ modifying an object

This is **the** central idea of the chapter. There are two very different operations.

### Reassigning: peeling the label off and sticking it elsewhere

```python
x = 3
x = 4
```

```
 before:  x ──► 3              after:  x ──┐   3   (object 3 is unchanged)
                                           └─► 4
```

The object `3` isn't turned into `4`: a new object is used, and the name `x` is stuck onto it. `id(x)` changes.

### Modifying (mutating): changing the object itself

Some objects can be **modified** (*mutable*), others can't (*immutable*):

| Immutable (cannot be modified) | Mutable (can be modified in place) |
|---|---|
| `int`, `float`, `str`, `tuple`, `bool` | `list`, `dict`, `set` |

With a mutable object, some operations change **the object** without touching the labels:

```python
a = [1, 2]
b = a              # alias: a and b refer to the same list
a.append(3)        # MODIFIES the object in place
print(b)           # [1, 2, 3]  ← b sees the change!
```

```
   a ──┐
       ├──►  [1, 2, 3]
   b ──┘
```

Compare with a **reassignment**:

```python
a = a + [4]        # creates a NEW list, then sticks a on it
print(a)           # [1, 2, 3, 4]
print(b)           # [1, 2, 3]  ← b hasn't moved
```

```
   a ──────►  [1, 2, 3, 4]   (new object)
   b ──────►  [1, 2, 3]      (old object)
```

> 🔑 **The foolproof test.** Is there a `name = ...`? Then it's a **reassignment**: only that name changes. Is there a method like `.append()` on a mutable? Then it's a **modification**: every alias sees it.

### The tricky case: `+=`

`+=` behaves differently depending on whether the object is mutable:

```python
# Immutable: += creates a new object
s = "ab"
t = s
s += "c"
print(s, t)        # abc ab   ← t hasn't changed

# Mutable: += modifies the object in place
L1 = [1, 2]
L2 = L1
L1 += [3]
print(L2)          # [1, 2, 3]   ← L2 has changed!
```

| On a list… | Effect | Do aliases see the change? |
|---|---|---|
| `L.append(3)` | in-place modification | ✅ yes |
| `L += [3]` | in-place modification | ✅ yes |
| `L = L + [3]` | new object + reassignment | ❌ no |

### ⚠️ `x = y = []`

```python
x = y = []         # ONE list, TWO labels
x.append(1)
print(y)           # [1]
```

For two independent lists, create them separately: `x = []` then `y = []`.

> ✅ **Key point.** Reassigning (`name = ...`) only affects that name. Modifying a mutable (`.append()`, `+=` on a list) affects the object, and therefore all its aliases.

---

## 2.4 Equality (`==`) and identity (`is`)

| Operator | Question it asks | Analogy |
|---|---|---|
| `==` | Do they have the **same content**? | Two copies of the same book |
| `is` | Are they the **same object**? | One copy, referred to by two names |

```python
A = [1, 2]
B = [1, 2]
C = A

A == B    # True   same content
A is B    # False  two distinct objects
A is C    # True   C is an alias of A
```

> ⚠️ **Trap: `is` with numbers or text.**
> ```python
> >>> x = 3
> >>> y = 3
> >>> x is y
> True        # surprised?
> ```
> To save memory, Python sometimes reuses the same object for small numbers or short strings. That's an internal detail and **not guaranteed**. Simple rule: **compare values with `==`**. Keep `is` for `None` (`if result is None:`) and for checking aliases.

> ✅ **Key point.** `==` compares content, `is` compares identity. In practice, use `==`, except with `None`.

---

## 2.5 Assigning several variables in one line

### Multiple assignment

```python
x, y = 10, 20            # x gets 10, y gets 20
```

### Swapping two variables

```python
x, y = y, x              # no temporary variable needed
```

### Unpacking

A sequence can be "unpacked" into several names:

```python
first_name, last_name = "Ada Lovelace".split()   # .split() cuts the text at spaces
print(first_name)    # Ada
print(last_name)     # Lovelace
```

The star `*` collects "everything else" into a list:

```python
first, *others = "Ali Sara Ben".split()
print(first)     # Ali
print(others)    # ['Sara', 'Ben']
```

> ⚠️ The number of names must match the number of values, otherwise:
> `a, b = 1, 2, 3` → `ValueError: too many values to unpack (expected 2)`

### Ignoring a value with `_`

```python
first_name, _ = "Ada Lovelace".split()   # we don't care about the last name
for _ in range(3):                        # repeat 3 times without using the counter
    print("ping")                         # (for loops are covered in the next chapter)
```

> ✅ **Key point.** `a, b = b, a` swaps two values. `first, *rest = ...` unpacks a sequence. `_` marks a value you're ignoring.

---

## 2.6 Guided mini-lab

Do these experiments **in the REPL**, writing your prediction **before** each line marked `→ ?`.

**Experiment 1 — Shared modification**
```python
>>> A = [1, 2]
>>> B = A
>>> A.append(3)
>>> B            # → ?
>>> A is B       # → ?
```

**Experiment 2 — Reassignment**
```python
>>> A = A + [4]
>>> A            # → ?
>>> B            # → ?
>>> A is B       # → ?
```

**Experiment 3 — Equality or identity**
```python
>>> X = [0, 0]
>>> Y = [0, 0]
>>> X == Y       # → ?
>>> X is Y       # → ?
```

**Experiment 4 — `+=` depending on the type**
```python
>>> s = "ab";  t = s;  s += "c";  t      # → ?
>>> L = [1];   M = L;  L += [2];  M      # → ?
```

**Experiment 5 — Unpacking**
```python
>>> first, *names = "Ali Sara Ben".split()
>>> first        # → ?
>>> names        # → ?
```

<details>
<summary>Show results</summary>

1. `[1, 2, 3]` · `True`
2. `[1, 2, 3, 4]` · `[1, 2, 3]` · `False`
3. `True` · `False`
4. `'ab'` (strings are immutable) · `[1, 2]` (the list is modified in place)
5. `'Ali'` · `['Sara', 'Ben']`
</details>

---

## 2.7 Common traps and how to avoid them

| Trap | Symptom | Fix |
|---|---|---|
| Overwriting a built-in (`list = [...]`) | `TypeError: 'list' object is not callable`, often far from the cause | Domain name: `item_list` |
| Accidental aliasing (`x = y = {}`) | Modifying `x` also modifies `y` | Initialise separately |
| Thinking `b = a` makes a copy | The "copy" changes along with the original | Copy explicitly: `b = a.copy()` |
| `+=` on a shared list | Another name changes "by itself" | Remember `+=` modifies in place; use `x = x + [...]` for a new object |
| `is` to compare values | Unpredictable result | `==` for values, `is` for `None` |
| Case typo (`Total` vs `total`) | `NameError` or wrong value | Everything in lowercase `snake_case` |

> 🚀 **Going further.** Mutable default parameters (`def f(x=[])`) are a classic trap, explained in the chapter on functions. The safe pattern uses `None` as the default, then creates the list inside the function.

---

## 2.8 Exercises

The files are in `exercises/`, the solutions in `solutions/`. **Predict before you run**, and spend at least 10 minutes before opening a solution.

| # | File | Level | Skill practised |
|---|---|---|---|
| 1 | `ex01_naming.py` | ⭐ | Renaming variables to follow PEP 8 |
| 2 | `ex02_predict_aliasing.py` | ⭐⭐ | Predicting the effect of aliasing and `+=` |
| 3 | `ex03_bug_hunt.py` | ⭐⭐ | Diagnosing an overwritten built-in and an accidental alias |
| 4 | `ex04_mini_project_invoice.py` | ⭐⭐ | Constants, domain names, unpacking |

---

## 2.9 Self-check

1. After `x = 3` then `x = 4`, has the object `3` been modified?
2. After `a = [1]` and `b = a`, what does `b` contain if you run `a.append(2)`? And if you run `a = a + [2]` instead?
3. Why does `2step = 1` cause an error?
4. Why is writing `sum = 0` dangerous?
5. What's the difference between `==` and `is`?
6. How do you create two **independent** empty lists?
7. What is `rest` after `first, *rest = [1, 2, 3, 4]`?
8. How do you write a constant for a 5.5 % rate, following PEP 8?

<details>
<summary>Show answers</summary>

1. No. The name `x` is stuck onto another object; `3` is untouched.
2. `[1, 2]` with `append` (shared modification); `[1]` with `a = a + [2]` (only `a` is reassigned).
3. A name can't start with a digit.
4. It hides the built-in `sum()` function, which you can no longer use.
5. `==` compares content; `is` checks whether it's the same object.
6. `x = []` then `y = []` (not `x = y = []`).
7. `[2, 3, 4]`
8. `REDUCED_RATE = 0.055`
</details>

---

## 2.10 Summary

- A **variable** is a **name** that refers to an **object**. `=` sticks the name on; it copies nothing.
- **Reassigning** (`name = ...`) only affects that name. **Modifying** a mutable (`.append()`, `+=` on a list) affects the object, and therefore all its **aliases**.
- Immutable: `int`, `float`, `str`, `tuple`, `bool`. Mutable: `list`, `dict`, `set`.
- `==` compares content; `is` compares identity. Use `is` mainly with `None`.
- Good names: `snake_case`, domain vocabulary, constants in `UPPERCASE`, no overwritten built-ins.
- `a, b = b, a` swaps; `first, *rest = ...` unpacks; `_` ignores.

### Glossary

| Term | Definition |
|---|---|
| **Object** | A value stored in memory, with a type and an identity. |
| **Assignment** | The statement `name = value`, which binds a name to an object. |
| **Reassignment** | Binding an existing name to a different object. |
| **Alias** | A second name that refers to the same object. |
| **Mutable / immutable** | An object that can / cannot be changed after it is created. |
| **In-place modification** | Changing the object itself, visible through all its aliases. |
| **Identity** | What distinguishes one object from another; observed with `id()` and tested with `is`. |
| **Built-in** | A name provided by Python (`list`, `sum`, `type`…). |
| **PEP 8** | Python's official style guide. |
| **Unpacking** | Spreading the items of a sequence across several names. |

> 🏁 **What you take with you:** before each line, ask yourself *"am I moving a label, or am I modifying an object?"*. That habit will save you from subtle bugs throughout the course.