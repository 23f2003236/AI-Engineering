---
title: Python Fundamentals
---

# Python Fundamentals — Zero se Solid Base tak

## 1. Introduction

Python padhna easy hai — bas likho aur chal jaata hai. Lekin **production Python** likhne ke
liye fundamentals ko deep level par clear hona chahiye: memory ka model, mutability, scoping,
aur control flow ki exact semantics. Is chapter me fundamentals ko rush nahi karenge — kyunki
yahi base hai jis par OOP, async, aur saare AI frameworks khade hote hain.

## 2. Why does this exist?

Ek real bug dekho jo maine industry me aksar dekha hai:

```python
def add_task(task, tasks=[]):        # 🚨 famous Python gotcha
    tasks.append(task)
    return tasks

print(add_task("a"))   # ['a']
print(add_task("b"))   # ['a', 'b']  ← naya list bana, purana reuse hua!
```

Mutable default argument — ek line, aur bug silently data corruption karta hai. Yehi cheezein
fundamentals me clear hoti hain: **defaults evaluation time par ek baar banti hain, call time
par nahi.**

## 3. Learning objectives

- Variables, dynamic typing, aur mutability ka exact model
- Operators, f-strings, input/output
- Conditionals, loops (`for/while/else`), aur loop idiom patterns
- Functions: parameters (positional/keyword/`*args`/`**kwargs`/defaults), return values
- Scope (LEGB), recursion basics

## 4. Prerequisites

[How to Use This Book](../how-to-use-this-book.md) me environment setup done ho (Python 3.10+).

## 5. Conceptual explanation

### Variables aur dynamic typing

Python me variable ek **label** hai object ke liye, box nahi. `x = 5` me `5` object hai aur
`x` us object ka naam. `x = "hello"` ke baad `x` naye object ko point karta hai — type variable
ki nahi, **object ki** hoti hai. Isliye ise **dynamic typing** kehte hain.

```python
age = 25                # int
price = 19.99           # float
name = "Atlas"          # str
is_ready = True         # bool
items = None            # NoneType — "kuch nahi" ka formal value
```

**Mutability** samajhna critical hai:

- **Immutable:** `int`, `float`, `str`, `tuple`, `bool` — change nahi kar sakte; "change"
  karte hi naya object banta hai.
- **Mutable:** `list`, `dict`, `set` — in-place badal sakte ho.

```python
a = [1, 2, 3]
b = a                  # copy nahi! same object ka dusra label
b.append(4)
print(a)               # [1, 2, 3, 4]  ← surprise!
c = a.copy()           # shallow copy — top-level naya list
```

Assignment sirf reference copy karta hai. **Shallow vs deep copy** ka difference: `copy()`
top level naya banata hai lekin nested lists abhi bhi shared; nested ke liye
`copy.deepcopy(a)`.

### Operators aur f-strings

Arithmetic (`+ - * / // % **`), comparison (`== != < <= > >=`), logical (`and or not`),
identity (`is` — same object?), membership (`in`). Do gotchas:

1. `/` hamesha float deta hai (`5/2 = 2.5`), `//` floor division (`5//2 = 2`).
2. Floats exact nahi hote: `0.1 + 0.2 == 0.30000000000000004`. Money/precision ke liye
   `decimal.Decimal`, ya integers in smallest unit (cents/tokens).

f-strings formatting ka modern standard:

```python
model = "llama-3.1-8b"
tokens = 1520
cost = tokens * 0.000002
print(f"Model: {model}, tokens: {tokens}, cost: ${cost:.4f}")
# Model: llama-3.1-8b, tokens: 1520, cost: $0.0030
```

### Conditionals aur loops

```python
# Ternary + truthiness
status = "ready" if tokens > 0 else "empty"

# Truthiness: '', 0, [], {}, None, False → falsy; baaki sab truthy
messages = []
if not messages:
    print("Conversation empty hai — pehla user message bhejo")
```

`for` loop iterable par chalta hai (C-style index loop nahi). `enumerate` aur `zip` daily
idioms hain:

```python
for i, msg in enumerate(messages, start=1):
    print(i, msg["role"])

for name, desc in zip(model_names, model_descs):
    print(f"{name}: {desc}")

# range: 0,3,6,...,12
for i in range(0, 13, 3): ...
```

**`while/else` aur `for/else`:** `else` tab chalta hai jab loop bina `break` ke complete ho.
Rarely used lekin interview me poocha jaata hai.

### Functions — parameters ki poori picture

```python
def generate(
    prompt,                      # positional
    *,                           # iske baad sab keyword-only
    model="llama-3.1-8b",        # default (immutable type = safe)
    temperature=0.7,
    **options,                   # extra keyword args dict me
):
    """Simple LLM call ka signature pattern."""
    ...

generate("Summarise karo", model="gpt-4o-mini", stream=True)  # options={"stream": True}
```

Rules jo yad rakhne hain:

1. **Mutable default = bug ka ticket.** Use `None` sentinel:

```python
def add_task(task, tasks=None):
    if tasks is None:
        tasks = []
    tasks.append(task)
    return tasks
```

2. `*args` = extra positional tuple me; `**kwargs` = extra keyword dict me.
3. `*` akela = "iske baad keyword-only" — API design me best practice (callers ko clarity).

### Scope — LEGB rule

Name resolution order: **L**ocal → **E**nclosing → **G**lobal → **B**uilt-ins.

```python
total_calls = 0

def call():
    global total_calls       # global ko modify — better pattern neeche
    total_calls += 1
```

Better pattern: state ko object/class me rakho ya return karo — `global` in production code
rare hona chahiye. Closures ka classic example (late binding gotcha):

```python
funcs = [lambda: i for i in range(3)]
print([f() for f in funcs])      # [2, 2, 2]  ← sab ne SAME i dekha (loop ke baad 2)

import functools
funcs = [functools.partial(lambda i: i, i) for i in range(3)]
# ya default-arg trick: lambda i=i: i
```

### Recursion

Function khud ko call kare with base case. Classic: factorial, Fibonacci, tree traversal
(RAG me document trees, agent me task trees — recursion naturally aata hai).

```python
def flatten(nested):
    """Nested lists ko flat list me — recursion ka practical use."""
    out = []
    for item in nested:
        if isinstance(item, list):
            out.extend(flatten(item))
        else:
            out.append(item)
    return out

print(flatten([1, [2, [3, [4]], 5]]))   # [1, 2, 3, 4, 5]
```

Python ka recursion limit ~1000 hai (`sys.getrecursionlimit()`) — deep recursion pe
`RecursionError`; tab iterative version likho.

## 6. Internal working

Python code execute hone se pehle **bytecode** me compile hota hai (`.pyc` files
`__pycache__` me), jo CPython virtual machine interpret karta hai. Isliye Python "interpreted"
bhi hai "compiled" bhi — middle ground. Names dicts me rahte hain (`locals()`, `globals()`
me dekh sakte ho) — dynamic lookup fast hai lekin attribute access hot path me cache hota hai.

## 7. Visual explanation

```mermaid
flowchart LR
    src["app.py<br/>(source)"] -->|compile| bc["bytecode (.pyc)"]
    bc -->|CPython VM| mem["Objects in memory<br/>ints, strs, lists, functions"]
    mem -->|labels/names| v["Variables<br/>(references to objects)"]
```

**Diagram kya batata hai:** variables objects ko point karte hain; objects type ke saath
memory me rahte hain; yahi model mutability aur copy semantics explain karta hai.

## 8. Code demonstration — ek complete mini program

```python
# token_estimator.py — chat messages ka token estimate (approx)
def estimate_tokens(text: str) -> int:
    """Rough estimate: ~4 characters = 1 token (English text ke liye heuristic)."""
    return max(1, len(text) // 4)

def context_size(messages: list[dict]) -> int:
    total = 0
    for msg in messages:
        total += estimate_tokens(msg["content"])
        total += 4  # per-message overhead (role, delimiters)
    return total

if __name__ == "__main__":
    convo = [
        {"role": "system", "content": "Tum ek helpful AI tutor ho."},
        {"role": "user", "content": "Attention mechanism samjhao simple words me."},
    ]
    print(f"Estimated context tokens: {context_size(convo)}")
```

## 9. Line-by-line explanation

- `def estimate_tokens(text: str) -> int:` — type hints documentation + tooling ke liye
  (runtime enforce nahi hote, lekin readability aur IDE support dete hain).
- `max(1, ...)` — empty text par bhi minimum 1 (protects division edge case semantics).
- `if __name__ == "__main__":` — file ko import karne par yeh block nahi chalega; direct run
  par chalega. Standard Python idiom.
- dict access `msg["content"]` — KeyError dega agar key missing; safe variant:
  `msg.get("content", "")`.

## 10. Execution

=== "Windows PowerShell"

    ```powershell
    python token_estimator.py
    ```

=== "Linux / Bash"

    ```bash
    python3 token_estimator.py
    ```

## 11. Expected output

```text
Estimated context tokens: 22
```

(Yeh estimate heuristic hai — exact tokenization tokenizer pe depend karta hai; Part 05 me
detail me aayega.)

## 12. Practical application

Yehi basics har jagah use honge: message lists ko manage karna, config dicts padhna, cost
estimators likhna, data cleaning scripts. Jaise jaise chapters aage badhenge, yehi patterns
OOP aur async ke andar reuse honge.

## 13. Common mistakes

- **Mutable default args** (upar dekha) — `None` sentinel use karo.
- **`is` vs `==`** — `is` identity hai; sirf `None`/singletons ke liye (`if x is None`).
- **Loop me list modify karna** — `for x in items: items.remove(x)` classic bug; iterate
  over a copy ya list comprehension se naya list banao.
- **Integer division assumptions** — `/` float deta hai; indices chahiye to `//`.
- **Exception swallow karna** — bare `except:` saare errors (including `KeyboardInterrupt`)
  pakad leta hai; hamesha specific: `except ValueError:`.

## 14. Performance aur security

- **Performance:** string concatenation loop me `+=` O(n²) pattern hai; `"".join(parts)` use
  karo. Hot loops me built-ins/comprehensions fastest hote hain.
- **Security:** `input()` user-controlled hai — kabhi `eval()`/`exec()` mat karo user input
  par. File paths me user data ho to path traversal socho (`../`) —
  [AI security chapter](../production-ai/ai-security.md) me detail hai.

## 15. Exercises

1. `count_vowels(text)` likho — vowels count kare, case-insensitive.
2. `median(values)` likho bina `statistics` module ke (sorted list ka middle logic).
3. `flatten()` ko generic banao — dicts ke andar bhi nested lists handle karein.
4. Mutable default bug ko fix karo aur test cases likho jo bug prove karte the.

**Answers (verification):**

```python
def count_vowels(text):
    return sum(1 for ch in text.lower() if ch in "aeiou")

def median(values):
    s = sorted(values)
    n = len(s)
    mid = n // 2
    if n % 2:
        return s[mid]
    return (s[mid - 1] + s[mid]) / 2
```

`median([1,3,2])` → `2`; `median([1,2,3,4])` → `2.5`. #4 — test: call twice, pehli baar
after `add_task("a")`, doosri baar after `add_task("b")` with fresh calls — fixed version me
har call apna list banati hai.

## 16. Interview Questions

**Q1. Python me variables kaise kaam karte hain?**
*Answer:* Names are references to objects; assignment binds name to object in the current
namespace. Type belongs to object, not the variable. Mutability is object-level property. Mutable lists/dicts function me pass hone par caller object mutate ho sakta hai — graph states ya shared configs me copy/frozen dataclasses use karo.

**Q2. Mutable default argument problem kya hai?**
*Answer:* Defaults evaluate at function definition time — ek hi mutable object reuse hota hai
across calls. Fix: `None` sentinel + inside function naya object. FastAPI multi-request environment me ek shared default list subtle cross-request state corruption create kar sakti hai, isliye dataclasses `field(default_factory=list)` maangti hain.

**Q3. LEGB kya hai?**
*Answer:* Name lookup order — Local, Enclosing, Global, Built-in. `global`/`nonlocal` keywords
rebinding allow karte hain, lekin clean design me avoidable hote hain. Closures ke andar loop variable late-binding bug (`lambda: i`) aksar aata hai — default arg `lambda i=i: i` se current loop value bind hoti hai.

**Q4. `==` vs `is`?**
*Answer:* `==` value equality (`__eq__`), `is` identity (`id()` same). `is` sirf None ya
singletons ke liye idiomatically use hota hai. Small integers (`-5..256`) interned hone se `x is 10` galti se True dikh sakta hai par `x is 1000` False hoga — values ke liye hamesha `==` use karo.

## 17. Quick Revision

- Names → objects; mutability object ki property hai.
- Mutable defaults = bug; `None` sentinel = fix.
- f-strings, `enumerate`/`zip`, truthiness — daily idioms.
- Recursion: base case + limit awareness.
- Timeout + specific exceptions = production habits.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Python Fundamentals">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Function ke andar `x = 10` likhne se bahar wala global `x` kyun nahi badalta?",
        "options": ["Assignment function ke local scope me naya binding banata hai", "Python integers immutable hote hain isliye assignment error deta hai", "Functions global variables read nahi kar sakte"],
        "answer": 0,
        "explain": "LEGB rule: local assignment creates a local name unless `global` is explicitly declared."
      }
    ]
  }
  </script>
</div>

- [Data Structures](data-structures.md) — structures ki depth
- [Advanced Python](advanced-python.md) — closures ka real power
- [Python Engineering](python-engineering.md) — testing culture

## 19. References

- Python Tutorial — [docs.python.org/3/tutorial](https://docs.python.org/3/tutorial/) (verified 2026-12-18)
- Python Language Reference — [docs.python.org/3/reference](https://docs.python.org/3/reference/index.html) (verified 2026-12-18)
