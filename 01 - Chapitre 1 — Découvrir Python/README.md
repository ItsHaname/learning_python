# Chapter 1 — Discovering Python

> ⏱️ **Estimated time:** 2 h  ·  🧰 **Prerequisites:** none  ·  📁 **Files:** `exercises/` and `solutions/`

## 🎯 Objectives

By the end of this chapter, you will be able to:

1. explain in one sentence what Python is and what it is used for;
2. check that Python is installed and open the interactive interpreter (REPL);
3. write, save and run a `.py` script;
4. read an error message and fix the most common errors;
5. choose between the REPL and a script depending on the situation.

## 🗺️ Chapter map

```
 Install ───► Check ───► REPL ─────────► .py script ──────► Errors
 (1.2)        (1.2)      explore (1.3)   keep (1.4)          diagnose (1.5)
                              └──────── using both together (1.6) ────────┘
```

Box legend:
**✋ Your turn** = quick exercise · **⚠️ Trap** = classic mistake · **✅ Key point** = the essentials · **🚀 Going further** = optional

---

## 1.1 What is Python?

### In one sentence

**Python is a programming language**: a way of writing instructions that a computer can carry out, such as doing a calculation, displaying a message, reading a file or analysing data.

### Four characteristics to know

| Characteristic | What it means | What it changes for you |
|---|---|---|
| **Interpreted** | A program called the *interpreter* reads your code and runs it directly. There is no step that builds an executable first. | You write a line and see the result right away. |
| **High-level** | You express an *idea* ("add up these numbers") without managing memory or the processor. | Code is short and reads like an explanation. |
| **Dynamically typed** | A variable has no declared type: it can hold a number, then later some text. | It's flexible, but you need to keep track of what each variable holds. |
| **Multi-paradigm** | You can program step by step (imperative), with objects (object-oriented) or with functions (functional). | The style adapts to the job: quick script, prototype, full application. |

> 💡 **Analogy.** A *compiler* is like a translator who translates a whole book before you can read it. An *interpreter* is like an interpreter at a conference: it translates sentence by sentence, as you go.

Here is dynamic typing in action:

```python
x = 10
print(type(x))   # <class 'int'>  → an integer
x = "ten"
print(type(x))   # <class 'str'>  → a string (text)
```

### What is Python used for?

- **Data and AI**: analysing tables of numbers, training models.
- **Web**: building APIs, services and dashboards.
- **Automation**: renaming 500 files, sending a report every morning.
- **Science**: running simulations and numerical computation.
- **System administration**: managing servers with scripts.

Python is not just for beginners. It runs in production in financial data pipelines, recommendation systems, security log analysis and medical research. What separates a beginner's script from an industrial service is **rigour**: organised files, error handling, clear code. Those good habits start in this chapter.

### Readability first

Good Python code reads almost like a sentence:

```python
a = 5
b = 7
total = a + b
print(total)   # prints 12
```

Even with no experience, you can tell what this code does. That clarity helps when you reread your own code six months later, and when you work in a team.

> ✋ **Your turn.** In the REPL (see 1.3), type `import this`. Python displays its "philosophy", the *Zen of Python*. Which lines are about readability?

> ✅ **Key point.** Python is an interpreted, readable, versatile language, used both for learning and in industry.

---

## 1.2 Installing Python and checking the installation

### Install

| System | How | Command to use afterwards |
|---|---|---|
| **Windows** | Download the installer from python.org. **Tick "Add python.exe to PATH"** on the first screen. | `python` or `py` |
| **macOS** | Use the `.pkg` installer from python.org, or Homebrew: `brew install python` | `python3` |
| **Linux** (Ubuntu/Debian) | Python 3 is often already installed. Otherwise: `sudo apt install python3` | `python3` |

> ⚠️ **Trap: `python` or `python3`?** On some systems, `python` doesn't exist or points to an old version. Just remember **the command that prints `Python 3.x.y`** on your machine, and use it everywhere.

### Check

Open a terminal (Terminal on macOS/Linux, PowerShell on Windows, or VS Code's built-in terminal with ``Ctrl+` ``), then type:

```bash
python3 --version      # macOS / Linux
python --version       # Windows (or: py --version)
```

Expected result: `Python 3.x.y`. Version 3.12 or newer is recommended.

### Not working?

| Symptom | Likely cause | Fix |
|---|---|---|
| `command not found` or "is not recognized…" | Python is not on the PATH | Rerun the installer, choose *Modify* and tick the PATH option. On Windows, also try `py`. |
| Windows opens the Microsoft Store | A Windows shortcut is intercepting the command | Use `py`, or turn off "App execution aliases" in Settings. |
| The terminal shows `Python 2.7…` | An old version is being called | Use `python3`. |

> 💡 **What is the PATH?** It's the list of folders where the terminal looks for programs. If Python's folder isn't on it, the terminal can't find Python.

> ✋ **Checkpoint.** Write down the command that works for you: `__________`. You'll use it throughout the course.

> 🚀 **Going further.** Virtual environments (`venv`) and installing libraries will come up when we build real projects. You don't need them yet.

---

## 1.3 The REPL: your interactive scratchpad

The **REPL** (*Read–Eval–Print Loop*) is a console where Python runs your instructions one at a time:

```
  ┌──► Read  : reads your instruction
  │      ▼
  │    Eval  : runs it
  │      ▼
  │    Print : shows the result
  └─── Loop  : waits for the next one (>>>)
```

To start it, type `python3` (or `python`/`py`) **without a file name**:

```
$ python3
Python 3.x.y (...)
>>>
```

The `>>>` symbol means: *"Python is listening."*

```python
>>> 2 + 3
5
>>> "Hello" + " " + "Python"
'Hello Python'
>>> x = 10
>>> x * 4
40
```

> 💡 **Analogy.** The REPL is a programmer's calculator or scratch notebook. You can try an idea in seconds, without creating a file.

### ✋ Your turn: predict, then check

Write down your prediction first, **then** type each line into the REPL. The gaps between what you predicted and what happened are where you learn the most.

| Instruction | Your prediction | Actual result |
|---|---|---|
| `7 / 2` | | |
| `7 // 2` | | |
| `"ha" * 3` | | |
| `len("Python")` | | |
| `"5" + 5` | | |

<details>
<summary>Show results</summary>

`3.5` · `3` (integer division) · `'hahaha'` · `6` · a `TypeError` **error** (see below)
</details>

### Reading an error message

```
>>> "5" + 5
Traceback (most recent call last):
  File "<stdin>", line 1, in <module>
TypeError: can only concatenate str (not "int") to str
```

**Read from the bottom up:**

1. **Last line** = the error type (`TypeError`) and the reason: you can't join (*concatenate*) text (`str`) and a number (`int`).
2. **Lines above** = where the error happened (here `line 1`).

An error is not a failure. It's Python telling you what went wrong. The `File "..."` part may look slightly different depending on your version.

### Leaving the REPL

- `exit()` then Enter (since Python 3.13, `exit` without parentheses works too);
- `Ctrl+D` on macOS/Linux;
- `Ctrl+Z` then Enter on Windows.

> ⚠️ **Beginner trap #1.** Typing `python3 hello.py` **inside** the REPL gives a `SyntaxError`. Always look at the prompt:
> - `>>>` → you are **inside Python** and type Python code;
> - `$`, `%` or `PS C:\...>` → you are **in the terminal** and type system commands.

> ✅ **Key point.** The REPL is for exploring: one instruction, an instant result. Nothing is saved.

---

## 1.4 Writing and running a `.py` script

The REPL forgets everything when you close it. To keep your work, you write code in a **`.py` file**, called a *script*.

### Create the script

Create a file called `hello.py` (in VS Code: *File → New File*):

```python
# hello.py — my first script

message = "Hello, Python."
print(message)
```

Line by line:

- `# ...` is a **comment**. Python ignores it. It explains the code's intent to humans.
- `message = "..."` creates a **variable** that holds some text.
- `print(message)` **displays** the variable's content.

### Naming files well

| ✅ Good | ❌ Avoid | Why |
|---|---|---|
| `analysis.py` | `Final analysis (version 3).py` | Spaces and brackets make commands harder to type. |
| `compute_average.py` | `résumé_calc.py` | Accented characters cause problems on some systems. |
| `my_draw.py` | `random.py`, `math.py` | A file named like a Python module **hides** that module. |

### Run the script

In the terminal, first move **into the file's folder**, then run it:

```bash
cd path/to/the/folder
python3 hello.py          # Windows: python hello.py   (or py hello.py)
```

Result:

```
Hello, Python.
```

Python reads the file **from top to bottom** and runs each instruction in order.

> 💡 **In VS Code**, open the course folder (*File → Open Folder*). The built-in terminal then starts in the right place. You can also click ▶ at the top right of a `.py` file.

### ⚠️ The big difference between REPL and script

```python
# test.py
2 + 3
print(2 + 3)
```

Run as a script, this file prints `5` **only once**. In a script, an expression on its own is calculated but **not displayed**: you need `print()`. The REPL, on the other hand, displays the result of every expression automatically.

### Why scripts matter: reproducibility

A script that works today will give the same result tomorrow, on your machine, a classmate's or a server. It lets you:

- keep a record of your reasoning;
- pick up interrupted work;
- share your work with others.

> 🚀 **Going further: the shebang (macOS/Linux).** Add this first line to a script:
> ```python
> #!/usr/bin/env python3
> print("Hello, Python.")
> ```
> Then make it executable with `chmod +x hello.py` and run it with `./hello.py`. This is mostly useful for system administration tools.

> ✅ **Key point.** A `.py` script is run with `python3 name.py` from its folder. It can be replayed and shared. To see a result, you need `print()`.

---

## 1.5 Common errors and how to diagnose them

### The 3-step method

1. **Read the last line**: what type of error, and why?
2. **Find the line number** (`line ...`) and look at that line, or the one just above.
3. **Fix one thing, then run again.**

### Errors you'll meet this week

| Error | Example that causes it | What Python tells you | Fix |
|---|---|---|---|
| `IndentationError` | `if True:`<br>`print("OK")` | *expected an indented block* | Indent `print` by 4 spaces |
| `SyntaxError` | `print("Hello)` | *unterminated string literal* | Close the quote |
| `NameError` | `prnt("Hello")` | *name 'prnt' is not defined. Did you mean: 'print'?* | Fix the typo |
| `TypeError` | `"I am " + 20 + " years old"` | *can only concatenate str (not "int") to str* | `print("I am", 20, "years old")` |
| `ModuleNotFoundError` | `import numpy` | *No module named 'numpy'* | Normal for now: installing libraries comes later |
| *can't open file* | `python3 hello.py` run from the wrong folder | *No such file or directory* | `cd` to the right folder (check with `ls` or `dir`) |

### Focus on indentation

In Python, indentation (the space at the start of a line) **is part of the grammar**. It shows which lines belong to a block:

```python
if True:
    print("OK")      # ← 4 spaces: this line is part of the if block
print("Always")      # ← no spaces: outside the block
```

Always use **4 spaces** and never mix spaces and tabs. VS Code does this automatically for `.py` files.

> ✅ **Key point.** Read the error from the bottom up, go to the line it points to, and fix one thing at a time.

---

## 1.6 REPL and script: using both together

| | REPL | `.py` script |
|---|---|---|
| Role | **Explore** an idea | **Keep** an idea that works |
| Saving | ❌ Everything is lost when you close it | ✅ The file stays |
| Output | Automatic | Only with `print()` |
| Best for | Testing a function or a formula | Work you'll rerun or share |

### The typical workflow

**1. Explore in the REPL:**

```python
>>> sentence = "python is pleasant"
>>> sentence.upper()
'PYTHON IS PLEASANT'
```

**2. Keep it in a script** `cleanup.py`:

```python
# cleanup.py — converts a sentence to uppercase
sentence = "python is pleasant"
clean = sentence.upper()
print(clean)
```

**3. Replay it** with `python3 cleanup.py`, as many times as you need.

> ✅ **Key point.** You discover a concept by playing with it in the REPL, then lock it in with a clean script.

---

## 1.7 Exercises

The files are in `exercises/` and the answers in `solutions/`. **Spend at least 10 minutes on each before opening the solution.**

| # | File | Level | Skill practised |
|---|---|---|---|
| 1 | `ex01_hello.py` | ⭐ | Writing and running a script |
| 2 | `ex02_repl_vs_script.py` | ⭐ | Understanding how output differs |
| 3 | `ex03_bug_hunt.py` | ⭐⭐ | Reading and fixing errors |
| 4 | `ex04_mini_project.py` | ⭐⭐ | Exploring in the REPL, then writing a script |

---

## 1.8 Self-check

Answer without looking at the lesson, then check.

1. What does the `>>>` symbol mean?
2. You type `python3 hello.py` and get a `SyntaxError`. What probably happened?
3. A script contains only the line `10 * 3`. What does it print?
4. What's the difference between a `#` at the start of a line and `print`?
5. Why should you avoid naming your file `random.py`?
6. Which part of an error message should you read first?
7. Name two advantages of a script over the REPL.
8. How many spaces do you use to indent a block?

<details>
<summary>Show answers</summary>

1. Python is waiting for an instruction: you're in the REPL.
2. The command was typed **inside the REPL** instead of the terminal. Leave the REPL with `exit()`.
3. Nothing: in a script you need `print(10 * 3)`.
4. `#` starts a comment, which Python ignores. `print` displays something on screen.
5. The file would hide Python's `random` module.
6. The **last line**: the error type and the reason.
7. Any two of: it's saved, reproducible, shareable, and keeps a record of your reasoning.
8. 4 spaces.
</details>

---

## 1.9 Summary

- **Python** is an interpreted, readable, versatile language, used in teaching and in industry.
- The **REPL** (`>>>`) is for **exploring**: instant results, but nothing is saved.
- A **`.py` script** is for **keeping** an idea: it's reproducible and shareable, and output goes through `print()`.
- **Indentation** is part of the grammar: 4 spaces, never mixed with tabs.
- An **error** is information: read from the bottom up, go to the line shown, fix one thing at a time.

### Glossary

| Term | Definition |
|---|---|
| **Interpreter** | Program that reads and runs Python code. |
| **REPL** | Python's interactive console (*Read–Eval–Print Loop*). |
| **Script** | A `.py` file whose instructions run from top to bottom. |
| **Variable** | A name that refers to a value (`message = "Hello"`). |
| **String (`str`)** | Text between quotes. |
| **Integer (`int`)** | A whole number. |
| **Comment** | Text after `#`, ignored by Python. |
| **PATH** | List of folders where the terminal looks for programs. |
| **Traceback** | Detailed message Python shows when an error occurs. |
| **Indentation** | Space at the start of a line that defines code blocks. |

> 🏁 **What you take into the next chapters:** (1) talk to Python in the REPL to understand a concept; (2) turn it into a clear, well-indented, commented `.py` script. These two habits come back in every chapter.