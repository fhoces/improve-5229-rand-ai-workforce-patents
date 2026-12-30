# Improvement report: Leading with Artificial Intelligence, chapter 15, work activities exposed to AI patents (RAND)

| | |
|---|---|
| Study | Leading with Artificial Intelligence: Insights for U.S. Civilian and Military Leaders on Strengthening the AI Workforce |
| Authors | Rachel Slama, Nelson Lim and Douglas Yeung (editors), many contributing authors; chapter 15 by Jonah Kushner, Tobias Sytsma and Éder M. Sousa, 2024 |
| Version used | RAND Expert Insights PE-A3414-1, October 2024, final PDF (91 pages), https://doi.org/10.7249/pea3414-1 |
| Census score before | 2 of 6: method described in detail (patents on AI matched to job tasks by a language model, as explained in an earlier report by two of the same authors, and averaged over work activities); no code or data published |
| Census score after | 3 of 6: code for the whole chain of Figure 15.1, written from chapter 15 and the earlier report, tested on made-up files; mark "our code, never run on the authors' data" |
| Date | 29 December 2026 |
| Done by | Claude Opus (build) and a second Claude Opus agent (second check), under the census project's improvement protocol |
| Cost | 7.11 dollars at API list prices: 3.52 for the searches, the code and its checks and 3.59 for the second check and this repository |

## 1. Summary
The study is a collection of 18 essays; the census scores it on chapter 15, whose Figure 15.1 ranks work activities by the average number of AI patents that match their tasks. The authors published no code or data. This improvement adds code for the whole chain, from patent titles and O*NET tasks to Figure 15.1, with each open choice as a named switch; it was tested on made-up files with planted errors, and its part that needs no patents was run on the public O*NET and wage files. The patent part was never run: its inputs are large and its language model is not called, so the figure itself is not reproduced.

## 2. What the authors published
The report only. No code, data or file of scores was found.
- 25 December 2026 (the census project's first look): text of the report searched for repository and data links, none; GitHub, Zenodo, Hugging Face and two web searches, nothing; the RAND pages of the study, of the earlier report and of its companion visualization, OSF and Harvard Dataverse refused automated requests.
- 29 December 2026: three GitHub repository searches (title, topic words, method words), no results; a DataCite search for the study, no candidate.
- The earlier report that chapter 15 builds on (Sytsma and Sousa, "Artificial Intelligence and the Labor Force", RAND RR-A2655-1, 2023) also published no code or data. The census project read a saved copy of it.

## 3. What was improved
Code of ours in `code/`, one command for the whole chain. It reads O*NET 28.3 task statements, importance ratings and the links from tasks to work activities, and OEWS May 2023 earnings. It weights each task by its importance within the occupation and turns weights into task values with the occupation's mean earnings, as note 2 of chapter 15 states. It counts, for each task, the AI patents whose titles match it: the same embedding for task texts and patent titles, cosine similarity of at least 0.80, at most the 200 highest per task, as the earlier report states. AI patents are those the USPTO AI Patent Dataset marks as AI, granted 1976 to 2020. It averages patents and values over the tasks of each work activity, first within each occupation and then across occupations, and writes the 12 most and 12 least exposed activities with their value class.

The language model is passed in as one argument and is never called here. When the model cannot be run, a file of task and patent similarity scores can be given in its place.

Tests in `test/`: made-up files with the layout of the real ones, a small stand-in for the model, a case worked out by hand, and an independent version of the chain written with plain loops. Nine planted errors of the build (a weight not normalised, a pooled mean in place of the two-step mean, earnings joined on the broad occupation group, a threshold of 0.75, the cap of 200 ignored, every patent counted as AI, a task counted once per detailed activity instead of once per work activity, O*NET's own sub-occupations kept, earnings not weighted by employment) each make the tests fail. The second check added a test of the grant years at the edges of 1976 to 2020 and of where the cap of 200 applies (section 4).

## 4. How it was checked
- Tests on made-up files: 26 of 26 passed (23 of the build, 3 added at the second check), and each of the nine planted errors of the build fails them. Made-up data give no number of the study.
- Second check, by an agent that had not built the code: an independent version of the chain, written from the chapter, the earlier report and the note of choices before the build's code was opened, gave the same work-activity values, patent averages, value classes and cut-offs on the made-up files (largest gap 4e-8, from rounding in the output) and the same sample counts and cut-offs on the public files. Eight further errors were planted (2020 patents dropped by the year filter, the importance scale not filtered, cut-offs as quartiles, the value averaged in one step, weights renormalised over tasks that reach a work activity, the cap keeping the lowest scores, missing wages counted in the employment weight, the least exposed group in the wrong order). The build's tests caught 6 of 8; the two misses (the year at the edge, and the cap keeping the lowest scores, which matters only when the cap applies among all patents) are now caught by the added test, 8 of 8. No error was found in the code; no number changed.
- A run from a clean copy gave the same output files byte for byte.
- Side checks on the real public files (the part that needs no patents):
  - O*NET 28.3 has 19,281 task statements in 923 occupations; the chapter says "more than 19,000 tasks" in 923 occupations. Passed.
  - Sample occupations: 711 against 715 printed. Passed (4 percent band).
  - Sample tasks: 14,561 against 16,817 printed. Failed. Keeping tasks without a rating gives 15,474 (in 744 occupations), and O*NET's own sub-occupations with rated tasks give 17,474 (in 846).
  - Found at the second check, after the result, and not adopted: if an occupation is the SOC detailed code with O*NET's own sub-occupations pooled into it, the sample is 17,474 tasks in 735 occupations, both within 4 percent of the printed counts. The cut-offs are then 3,149 and 3,825 dollars (7 and 6 percent above the printed ones, still outside the band), and 19 of 24 value classes agree instead of 22. No reading tried closes every side check, so the frozen reading stays.
  - Value cut-offs of the figure's legend: 3,482 and 4,247 dollars against 2,934 and 3,627 printed, about 18 percent higher. Failed. Fewer tasks per occupation give each task a larger weight, which is in line with the gap in the task count.
  - Value class (low, medium, high) of the 24 activities shown: 22 of 24 agree with the colours of the figure.
- The main number, the average number of AI patents per task for each work activity, was not computed: it needs the patent files and the model.

## 5. What it does not do
It does not reproduce Figure 15.1. The patent part ran only on made-up files. The real AI Patent Dataset (listed at 1.02 GB) and the PatentsView patent titles were not downloaded, and the embedding model (BERT for Patents) was not run. The wage input is a stand-in (section 7). The other two calculations of the study (graduates in AI fields, chapter 13; keeping trained staff, chapter 12) are not covered. The folder `out/` holds a run of the part without patents on public files; the outputs on made-up files are not kept.

## 6. Choices the paper does not state
Each is a switch in `code/settings.py`, listed with its place in `out/choices.tsv`.
- Which occupations count as "detailed": O*NET codes ending in .00 whose SOC code has OEWS earnings (alternative: O*NET's own sub-occupations too). A third reading, each SOC detailed code with its sub-occupations pooled, is not a switch; its side-check numbers are in section 4.
- Tasks need an importance rating for the weight; ratings that O*NET suggests suppressing are kept.
- Earnings: OEWS May 2023, the latest release on the access date the chapter gives. The release is not printed.
- Where the cap of 200 applies: among AI patents only (alternative: among all patents, then the AI ones counted).
- A task linked to several detailed activities of one work activity counts once in it.
- The average of patents over a work activity follows the two-step average that note 2 gives for value (alternative: one pooled mean).
- The value cut-offs are taken as the thirds of the values of all work activities (alternative: of the 24 shown). The figure's 8, 7 and 9 bars per class suggest they were not the thirds of the 24 shown.
- Seven labels of the figure differ from O*NET names; the mapping is in `test/targets.tsv` (for example, "Interacting with computers" is the earlier O*NET name of "Working with Computers").
- From the earlier report: the embedding model (BERT for Patents, exact file not printed), mean pooling, patent grant year.
- Patents that the patent office withdrew before issue are kept if they are in the patent table and the AI Patent Dataset (not stated in either report; noted at the second check, not a switch).
- The column names of the AI Patent Dataset in `code/settings.py` are taken from its documentation and were not checked against the file.

## 7. How to get the data
- O*NET 28.3 text files: onetcenter.org, database archive, free (CC BY 4.0). Used here.
- OEWS May 2023: bls.gov (the site refuses scripts; a browser download works). The national file of all industries (oesm23nat.zip) is the input the chapter implies; the census project did not hold it, so this improvement used the national table by sector of the same release (oesm23in4.zip) and averaged each occupation's mean wage over sectors, weighted by employment. Switch `oews_source=national` reads the national file.
- USPTO AI Patent Dataset, 2020 release (patents granted 1976 to 2020): uspto.gov, research datasets, free; the predictions file is listed at 1.02 GB. Not downloaded.
- PatentsView granted patents table (patent titles): patentsview.org, free. Not downloaded.
- BERT for Patents (Google), free. Not downloaded or run.
The repository holds no data.

## 8. How to run it
Python 3 with pandas, numpy and openpyxl. From the folder `improved/`:
- `python3 test/run_tests.py` (made-up files; writes `test/RESULTS.txt`).
- `python3 code/run_all.py inputs --out out --part value` (task values only; needs O*NET and OEWS), then `python3 test/side_checks.py out`.
- `python3 code/run_all.py inputs --out out --embedder <file.py>:<function>` or `--similarity <scores.tsv>` (the whole chain; also needs the patent files).
Paths of the inputs inside the folder are in `code/settings.py`.

## 9. Files
All in `improved/` (`README.md` there lists them); where to get the inputs is in the top `README.md`.
- `code/`: `run_all.py` (one command), `chain.py` (the steps), `settings.py` (every open choice).
- `test/`: `make_fake.py`, `standin_embedder.py`, `reference.py` (independent version), `run_tests.py`, `side_checks.py`, `targets.tsv` (the numbers printed in chapter 15 and the bar lengths of Figure 15.1, read from the PDF's vector shapes), `RESULTS.txt`.
- `out/`: a run of the part without patents on the public O*NET and wage files: `gwa.tsv` (value of each work activity), `summary.tsv`, `checks.txt`, `choices.tsv`, `diagnostics.txt` (readings tried after the side checks, marked as such). No output on made-up files is kept.
- `inputs/SOURCES.tsv`: each input with its address, date and checksum.
