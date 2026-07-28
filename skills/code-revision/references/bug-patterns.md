# Bug Pattern Catalog

A menu of correctness failure modes to scan against. Not every item applies to
every review — use it as a prompt for "did I check this class of bug?", weighted
toward what the code actually does. General patterns first, then
language-specific sections.

## Contents

- General correctness patterns
- Python
- JavaScript / TypeScript
- SQL
- Shell / Bash
- R / Julia / Stata (data & stats code)

---

## General correctness patterns

**Boundaries and off-by-one**
- Loop bounds: does it process the first and last element? One too many / one too few iterations?
- Slice/substring indices: inclusive vs exclusive ends.
- `<` where `<=` was meant (or vice versa), especially in termination conditions.
- Empty collection: does the code do the right thing with zero elements? A single element?

**Missing / null values**
- Values that can legitimately be absent (lookups, optional fields, regex non-matches, API responses) flowing into code that dereferences them.
- Functions that fall off the end without an explicit return, yielding null/None/undefined the caller doesn't expect.
- Distinguishing "absent", "empty", and "zero/false" — conflating them is a classic bug.

**Edge-case inputs**
- Empty string, empty list, empty dict/map.
- Zero, negative numbers, the max/min of a numeric type.
- Duplicates where uniqueness is assumed.
- Very large inputs (overflow, timeout, memory).
- Unicode, whitespace, leading/trailing separators, mixed case.

**Control flow and error handling**
- Swallowed exceptions (`except: pass`, empty catch) hiding real failures.
- Over-broad catches masking bugs (catching `Exception` when only one error is expected).
- State left half-mutated when an error fires midway (no rollback / not atomic).
- Early returns or `break`/`continue` that skip necessary cleanup or leave invariants violated.
- Conditions that are always true or always false (dead code, tautologies).
- Fall-through in switch/case; missing default.

**Data and types**
- Integer vs float division; unintended truncation.
- Numeric precision: comparing floats with `==`; accumulating rounding error; money in floats.
- Implicit type coercion in comparisons.
- Off-by-timezone and datetime handling: naive vs aware, DST, parsing/formatting.
- Encoding/decoding assumptions (bytes vs str).
- Mutation of an input the caller still holds a reference to (aliasing surprises).

**State and lifecycle**
- Shared mutable state across calls, requests, or threads.
- Caches that never invalidate, or that key on the wrong thing.
- Resources (files, sockets, DB connections, locks) not released on every exit path, including exceptions.
- Order-dependence: code that only works if functions are called in a particular order, with nothing enforcing it.

**Concurrency (when relevant)**
- Read-modify-write on shared state without a lock (lost updates).
- Check-then-act races (TOCTOU): the state changes between the check and the action.
- Deadlock from inconsistent lock ordering.
- Assuming atomicity where there is none.

**Logic**
- Inverted conditions (`not`/`!` in the wrong place), De Morgan mistakes in compound booleans.
- Operator precedence surprises (`a and b or c`, bitwise vs logical).
- Copy-paste errors: a variable that should have been changed but wasn't.
- Wrong variable used (similar names), wrong index, wrong constant.

**Security (flag when present)**
- Untrusted input in SQL/shell/eval without parameterization or escaping.
- Hardcoded credentials or secrets.
- Unsafe deserialization (`pickle`, `yaml.load`, `eval` on external data).
- Path traversal from user-controlled filenames.
- Missing auth/authorization checks.

---

## Python

- **Mutable default arguments:** `def f(x=[])` / `def f(x={})` — the default is created once and shared across calls. Use `None` and initialize inside.
- **Late binding in closures / loops:** `[lambda: i for i in range(3)]` all capture the final `i`. Same trap with lambdas in loops and deferred callbacks.
- **`is` vs `==`:** `is` compares identity. It works for `None` by luck of interning but is a bug for numbers/strings in general (`x is 256` may differ from `x is 257`).
- **Integer division:** `/` is float division in Py3, `//` floors. `-7 // 2 == -4`, not `-3` — floor, not truncation.
- **Modifying a list/dict while iterating over it:** skips elements or raises `RuntimeError`.
- **Exception breadth:** bare `except:` catches `KeyboardInterrupt`/`SystemExit`; `except Exception` is usually what's meant, and even that is often too broad.
- **`dict.get(k)` returns `None`** when the key is missing — check before using the result as if present.
- **Truthiness traps:** `if x:` is false for `0`, `0.0`, `''`, `[]`, `{}`, `None` — often you meant `if x is not None:`.
- **Default `sort`/`sorted` stability and mixed-type comparisons** (TypeError in Py3).
- **`==` on floats**, and `sum` of floats accumulating error; use `math.isclose` / `Decimal` for money.
- **String/bytes confusion**, especially at I/O and encoding boundaries.
- **`range` off-by-one:** `range(n)` is `0..n-1`; `range(1, n)` drops `n`.
- **Shadowing builtins** (`list`, `dict`, `id`, `type`) — usually harmless but occasionally the cause of a confusing bug.
- **Async:** forgetting to `await`; blocking calls inside `async def`; sharing a non-reentrant client across tasks.
- **Resource handling:** prefer `with`; a manual `open` without `try/finally` leaks on exceptions.

## JavaScript / TypeScript

- **`==` vs `===`:** loose equality coerces (`0 == ''`, `null == undefined`, `[] == false`). Prefer `===` unless coercion is intended.
- **`this` binding:** lost when a method is passed as a callback; arrow functions capture lexical `this`.
- **`var` hoisting and function-scope**, vs block-scoped `let`/`const`; the loop-closure trap with `var`.
- **`async/await`:** unawaited promises (silent failures, unhandled rejections); `forEach` with async callbacks doesn't await; `await` inside a loop serializing what should be parallel (or vice versa).
- **Floating point:** `0.1 + 0.2 !== 0.3`.
- **`null` vs `undefined`:** distinct; optional chaining `?.` and `??` help but change semantics vs `||`.
- **Array holes / `map` over sparse arrays; `parseInt` without a radix.**
- **Mutating state directly in React** (or other frameworks) instead of via setState/immutable update.
- **`NaN` propagation** and `typeof NaN === 'number'`; `Number()` vs `parseInt` vs `parseFloat` differences.

## SQL

- **Injection:** string-concatenated queries with user input — use parameterized queries.
- **NULL semantics:** `= NULL` is never true; use `IS NULL`. `NOT IN (subquery with NULLs)` returns no rows unexpectedly. Aggregates skip NULLs.
- **Join fan-out:** a one-to-many join inflates row counts and breaks `SUM`/`COUNT`; use `DISTINCT` or aggregate in a subquery.
- **`GROUP BY` correctness:** selecting non-aggregated columns not in the GROUP BY.
- **Implicit type coercion** in comparisons; index-defeating functions on columns in `WHERE`.
- **Missing `WHERE` on `UPDATE`/`DELETE`** — catastrophic.
- **Float money; rounding in aggregation.**

## Shell / Bash

- **Unquoted variables:** `$var` word-splits and globs; quote as `"$var"`. `"$@"` vs `"$*"`.
- **`set -euo pipefail`** absent — errors pass silently; unset variables expand to empty.
- **Exit-code checks** on the wrong command (pipelines return the last command's status without `pipefail`).
- **Filenames with spaces/newlines** breaking `for f in $(ls)`; use globs or `find -print0`.
- **`rm -rf "$dir/"` when `$dir` is empty** → `rm -rf /`.

## R / Julia / Stata (data & statistics code)

- **1-based indexing** (R/Julia/Stata) — off-by-one when porting from 0-based logic.
- **Silent recycling** in R vector operations (mismatched lengths don't error).
- **`NA`/missing handling:** functions returning `NA` because `na.rm`/missing options weren't set; missing values silently dropped from regressions.
- **Factor vs character/numeric coercion** surprises in R; `as.numeric(factor)` returning level codes, not values.
- **Copy-on-modify vs reference semantics** (data.table, Julia arrays) — in-place mutation aliasing.
- **Integer vs float division and overflow** (Julia `Int` overflow is silent).
- **Column-order / merge-key assumptions** in joins/merges; unmatched rows dropped or duplicated.
