# Code for Figure 15.1 of "Leading with Artificial Intelligence" (RAND, 2024), written from the chapter

What was done, the checks and the choices: [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md). Where to get the inputs: [../README.md](../README.md).

- `code/run_all.py`: one command for the chain. `code/chain.py`: the steps. `code/settings.py`: every open choice, as a switch.
- `test/`: made-up files with the layout of the real ones (`make_fake.py`), a small stand-in for the model (`standin_embedder.py`), an
  independent version of the chain (`reference.py`), the tests (`run_tests.py`, results in `RESULTS.txt`), and the numbers printed in chapter 15
  and the bar lengths read from Figure 15.1 (`targets.tsv`, used only by `side_checks.py`).
- `out/`: a run of the part without patents on the public O*NET 28.3 and OEWS May 2023 files. No output on made-up data is kept.
- `inputs/SOURCES.tsv`: each input with its address, date and checksum. The inputs themselves are not in the repository.
