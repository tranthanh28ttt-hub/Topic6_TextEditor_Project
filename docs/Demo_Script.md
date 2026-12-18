# 3–5 minute demo script (Topic 6)

**0:00–0:25 — Introduction**
- State the real-world purpose and show the two-pane Tkinter interface.
- Explain Python Tkinter → subprocess bridge → C++17 core.

**0:25–1:10 — Text editing and history**
- Type a short multi-line note.
- Demonstrate Undo and Redo.
- Explain that each operation stores position, removed text and inserted text; the two stacks are bounded to 100 operations.

**1:10–1:45 — Find–Replace and brackets**
- Replace a repeated word and show the replacement count.
- Test a valid nested expression such as `a[(b+c)]`.
- Test an invalid expression such as `(]`.

**1:45–2:55 — Scientific calculator**
- Calculate `sin(0.5) + 2^3`.
- Show the postfix expression and expression tree.
- Enter variable assignment `x=2;y=3` and calculate `x^2+y`.
- Explain that trigonometric functions use radians.

**2:55–3:45 — Testing and experiments**
- Run the 22 automated tests.
- Open `results/benchmark.png` and `results/benchmark.csv`.
- Explain five input sizes, 100 operations per run, five repetitions, mean and standard deviation.

**3:45–4:30 — Complexity and limitations**
- Explain O(1) stack push/pop and O(T) Shunting-yard.
- Be precise: locating an absolute line offset and rebuilding the current line-based buffer is not O(1).
- Close with future improvements.
