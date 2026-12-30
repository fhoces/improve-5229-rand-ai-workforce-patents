# Improvement of "Leading with Artificial Intelligence: Insights for U.S. Civilian and Military Leaders on Strengthening the AI Workforce" (RAND, 2024), chapter 15

Chapter 15, "Identifying Resilient Skills in an AI-Enhanced Economy" (Kushner, Sytsma and Sousa), RAND Expert Insights PE-A3414-1, October 2024.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the
chapter and from the earlier report it builds on by the census project, for every step behind Figure 15.1 (the average number of AI patents
matched to the tasks of each work activity, and the value class of each activity). It was tested on made-up files, and the part that needs no
patents was run on public files. Everything is in `improved/`. It holds none of the authors' materials and no input data.

## Where to get the original materials

- **The report**: https://doi.org/10.7249/pea3414-1 (RAND, free). The authors published no code and no data for chapter 15. Section 2 of the
  report in this repository lists the places searched.
- **The earlier report with the matching method**: Sytsma and Sousa, "Artificial Intelligence and the Labor Force", RAND RR-A2655-1, 2023,
  https://www.rand.org/pubs/research_reports/RRA2655-1.html. No code or data either.
- **O*NET 28.3** (public, CC BY 4.0): https://www.onetcenter.org/dl_files/database/db_28_3_text.zip. Put it at `inputs/onet/db_28_3.zip`.
- **OEWS May 2023 wages** (public, Bureau of Labor Statistics; the site refuses scripts, a browser download works). The chapter implies the
  national file of all industries, https://www.bls.gov/oes/special-requests/oesm23nat.zip, which this improvement did not have. **The wage
  input used here is a stand-in**: the national table by sector of the same release, https://www.bls.gov/oes/special-requests/oesm23in4.zip
  (file `natsector_M2023_dl.xlsx`), with each occupation's mean annual wage averaged over sectors and weighted by employment. Put it at
  `inputs/oews/natsector_M2023_dl.xlsx`. With the national file at `inputs/oews/national_M2023_dl.xlsx`, run with
  `--set oews_source=national`.
- **USPTO AI Patent Dataset**, 2020 release, patents granted 1976 to 2020 (public, about 1 GB):
  https://www.uspto.gov/ip-policy/economic-research/research-datasets/artificial-intelligence-patent-dataset, file
  `ai_model_predictions.tsv`, at `inputs/aipd/`. Not downloaded in this improvement. Its column names in `code/settings.py` come from its
  documentation and were not checked against the file.
- **PatentsView granted patents** (public): https://s3.amazonaws.com/data.patentsview.org/download/g_patent.tsv.zip (table `g_patent.tsv`),
  at `inputs/patents/`. Not downloaded: the address refused the script.
- **BERT for Patents** (Google, public), the embedding model the earlier report names. Not downloaded or run. The code takes the model as one
  argument (a Python function that turns texts into vectors), or a file of task and patent similarity scores in its place.

## Running

Python 3 with pandas, numpy and openpyxl. From `improved/`:

    python3 test/run_tests.py                                  # made-up files, about 15 seconds
    python3 code/run_all.py inputs --out out --part value      # task values only; needs O*NET and OEWS
    python3 test/side_checks.py out                            # compares with the numbers printed in chapter 15
    python3 code/run_all.py inputs --out out --similarity <scores.tsv>       # whole chain, with the patent files
    python3 code/run_all.py inputs --out out --embedder <file.py>:<function> # whole chain, with a model

`out/` holds a run of the part without patents on the public files. No output made on made-up data is kept.
