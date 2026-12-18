# Topic 6 — Text Editor with Undo/Redo and an Expression Calculator

## 1. Assignment alignment
This project is prepared for Topic 6 of the supplied DSA Group Project assignment. It uses C++17 for the hand-written data-structure/algorithm core and Python 3.10+ for the Tkinter interface, test orchestration, benchmark, and visualization.

## 2. Features
- Doubly linked list text buffer; each node stores one line.
- Hand-written linked stacks for Undo and Redo, each bounded to 100 operations (oldest operation is discarded when full).
- Hand-written circular deque storing the latest 100 operation records.
- Stack-based bracket matching for `()`, `[]`, `{}`.
- Shunting-yard infix-to-postfix conversion and postfix evaluation.
- Operators `+ - * / ^`, unary minus, functions `sin`, `cos`, `tan`, `log`, `sqrt`, `abs`, and variables.
- Find–Replace, file Open/Save, Tkinter calculator, postfix display, expression-tree visualization.
- Python Shunting-yard baseline, 26 automated tests, and five-repeat benchmark.

## 3. Requirements
- g++ with C++17 support (or a C++17-compatible compiler)
- Python 3.10 or later
- Python package: matplotlib

Install:
```bash
python -m pip install -r python/requirements.txt
```

## 4. Build
From the project root:

Linux/macOS:
```bash
mkdir -p cpp/build
g++ -std=c++17 -O2 -Wall -Wextra cpp/src/main.cpp -o cpp/build/text_editor_core
```

Windows with MinGW:
```powershell
mkdir cpp\build
g++ -std=c++17 -O2 -Wall -Wextra cpp\src\main.cpp -o cpp\build\text_editor_core.exe
```

Alternatively use CMake:
```bash
cmake -S cpp -B cpp/build
cmake --build cpp/build --config Release
```

## 5. Run
```bash
python python/app.py
```
The app expects the compiled executable at `cpp/build/text_editor_core` (or `.exe` on Windows).

## 6. Tests
```bash
python -m unittest discover -s cpp/tests -p "test_*.py" -v
```
The tests invoke the compiled C++ process and also verify the pure-Python Shunting-yard/evaluation baseline. Compile before running tests.

## 7. Benchmark
```bash
python python/benchmark.py
```
The script compares a Python doubly linked list and Python dynamic array on identical middle insert/delete workloads. It uses 5 text sizes, 100 insert/delete pairs per run, and 5 repetitions; it records mean and sample standard deviation in `results/benchmark.csv` and writes `results/benchmark.png`. This is a Python data-structure experiment, not a direct measurement of the C++ editor's text buffer. The linked-list measurement includes locating the middle node; pointer rewiring itself is O(1).

## 8. Architecture and protocol
Tkinter is the presentation layer. Python starts one persistent C++ process and communicates through standard input/output. Each request and response occupies one line. Text payloads are UTF-8 hexadecimal strings, preserving spaces and newlines. The C++ core owns the editor state during the session.

## 9. Complexity and limitations
- Linked-stack push/pop: O(1); when capacity is reached, discarding the oldest bottom node is O(H), where H ≤ 100.
- Circular deque insertion/eviction: O(1).
- Bracket matching: O(N) time and O(N) space.
- Shunting-yard conversion and postfix evaluation: O(T) time and O(T) space.
- Find–Replace uses straightforward repeated substring search; worst-case O(NM).
- Moving between adjacent line nodes is O(1). Finding an absolute byte offset traverses line nodes; edits then update only the affected line nodes. String movement within an affected line is O(line length). Do not claim locating an arbitrary text position is O(1).
- Undo/Redo stores operation deltas, not complete snapshots. A bounded history means the oldest operation becomes unavailable after the 100-operation limit.

## 10. Included deliverables
- `docs/GroupXX_Proposal.pdf` — project proposal draft.
- `docs/GroupXX_Report.pdf` — 20-page report draft.
- `docs/GroupXX_Slides.pptx` and `docs/GroupXX_Slides.pdf` — 14-slide presentation.
- `docs/Demo_Script.md` — script for the required screen recording.
- `docs/Task_Allocation_Template.csv` — member allocation template.

## 11. Final submission checklist
- Replace GroupXX and all member placeholders with actual group details.
- Every member must commit meaningful C++ and Python work to the group's Git repository.
- Run tests and benchmark on the actual submission computer; record CPU, RAM, compiler, OS, Python version.
- Review and understand every code line before the individual oral defense.
- Record the required 3–5 minute demo video and submit its actual link.
- Confirm the lecturer's exact submission channel and deadline.


## Group member information (current)
1. Trần Thành — N25DECE067
2. Nguyễn Minh Nhật — N25DECE060
3. Tôn Phương Uyên — student ID not yet provided
4. Nguyễn Thị Quỳnh Như — student ID not yet provided

The two unknown student IDs are intentionally marked as pending, not guessed. Confirm each member's official name spelling and student ID before submission.

## Undo/Redo fix for Windows + UniKey (updated 2026-12-17)

The editor now delays text synchronization briefly after keyboard input so UniKey can finish composing Vietnamese characters. Text replacements are sent to the C++ core as one atomic `EDIT` operation, allowing Undo/Redo to restore both the removed and inserted text. Python character positions are converted to UTF-8 byte offsets before calling C++.

After replacing the project files, rebuild the Windows executable from the project root:

```powershell
g++ -std=c++17 -O2 -Wall -Wextra .\cpp\src\main.cpp -o .\cpp\build\text_editor_core.exe
py .\python\app.py
```

When typing English words such as `world` with UniKey in Telex Vietnamese mode, switch UniKey to English mode (E) first; in Telex, the `w` key is a Vietnamese tone/vowel shortcut that can become `ư`.

## 12. Text-buffer implementation note

The text buffer keeps one doubly linked-list node per line. Range edits locate the starting and ending line, unlink only the affected intermediate nodes, and rebuild only the edited line segment. The implementation no longer serializes and reconstructs the entire document for every edit. Absolute byte-offset lookup remains O(number of lines), while local string edits depend on the lengths of the affected lines. UTF-8 byte offsets are used by the C++ protocol; the Tkinter bridge converts Python character positions to UTF-8 byte offsets.
