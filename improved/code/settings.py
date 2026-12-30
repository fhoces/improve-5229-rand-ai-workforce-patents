"""Every choice that chapter 15 of "Leading with Artificial Intelligence" (RAND PE-A3414-1, 2024) and the earlier report
it builds on (Sytsma and Sousa, RAND RR-A2655-1, 2023) leave open, with its place. The K numbers are those of the note
frozen before any run (listed in out/choices.tsv). Change a value here, or pass --set name=value to run_all.py."""

SETTINGS = {
    "occupations": "detailed",       # K2: detailed | all_onet ; chapter 15 note 1
    "keep_suppressed": True,         # K3: keep ratings flagged Recommend Suppress = Y
    "importance_scale": "IM",        # K4: chapter 15 note 2
    "oews_source": "sector",         # K6: sector (stand-in, employment-weighted over sectors) | national (cross-industry row)
    "threshold": 0.80,               # K10: earlier report, page 10
    "max_matches": 200,              # K10: earlier report, page 10
    "match_pool": "ai",              # K10: ai | all_then_ai
    "year_min": 1976, "year_max": 2020,  # K10: chapter 15 note 1, patents granted 1976 to 2020
    "gwa_patent_mean": "two_step",   # K12: two_step | pooled
    "n_shown": 12,                   # K13: bars in each group of Figure 15.1
    "cutoff_set": "all",             # K14: all | shown
    "embed_model": "BERT for Patents (Google), named in the earlier report; exact file not printed",  # K15, label only
}

# Input files, relative to the inputs folder given to run_all.py.
FILES = {
    "onet_zip": "onet/db_28_3.zip",
    "oews_sector": "oews/natsector_M2023_dl.xlsx",
    "oews_national": "oews/national_M2023_dl.xlsx",
    "aipd": "aipd/ai_model_predictions.tsv",
    "patents": "patents/g_patent.tsv",
}
ONET_MEMBERS = {
    "tasks": "db_28_3_text/Task Statements.txt",
    "ratings": "db_28_3_text/Task Ratings.txt",
    "task_dwa": "db_28_3_text/Tasks to DWAs.txt",
    "dwa": "db_28_3_text/DWA Reference.txt",
    "content": "db_28_3_text/Content Model Reference.txt",
}
# Column names of the AI Patent Dataset, from its documentation as recalled; not checked against the file.
COLS = {"aipd_id": "doc_id", "aipd_is_patent": "flag_patent", "aipd_any_ai": "predict50_any_ai"}
