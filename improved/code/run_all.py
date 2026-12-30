"""Runs the chain of chapter 15 (Figure 15.1) from the inputs folder.

    python3 code/run_all.py <inputs folder> [--out out] [--part all|value]
                            [--embedder file.py:function | --similarity scores.tsv] [--set name=value ...]

--part value runs only the task values (O*NET and OEWS); --part all also needs the patent files and either an embedder
(a Python function that maps a list of texts to vectors; none is called by default) or a file of similarity scores."""
import argparse
import importlib.util
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from settings import SETTINGS  # noqa: E402
import chain  # noqa: E402

CHOICES = [
    ("K1", "onet_release", "28.3", "chapter 15, note 1 and references"),
    ("K2", "occupations", None, "chapter 15, note 1 (detailed SOC occupations that map to OEWS)"),
    ("K3", "keep_suppressed", None, "not stated; tasks need an importance rating for the weight of note 2"),
    ("K4", "importance_scale", None, "chapter 15, note 2"),
    ("K5", "task_weight", "IM / sum of IM in the occupation", "chapter 15, note 2"),
    ("K6", "oews_source", None, "chapter 15, note 2; release not printed (BLS cited as undated, accessed 1 August 2024)"),
    ("K7", "task_value", "weight x mean annual earnings", "chapter 15, note 2"),
    ("K8", "task_to_gwa", "Tasks to DWAs, DWA Reference; once per GWA", "chapter 15, note 2 (mapping file not named)"),
    ("K9", "gwa_value", "mean within occupation, then across occupations", "chapter 15, note 2"),
    ("K10", "threshold", None, "earlier report (RR-A2655-1), page 10"),
    ("K10", "max_matches", None, "earlier report, page 10"),
    ("K10", "match_pool", None, "chapter 15, page 63 ('AI patents'); not stated where the cap applies"),
    ("K10", "year_min", None, "chapter 15, note 1"),
    ("K10", "year_max", None, "chapter 15, note 1"),
    ("K11", "task_unit", "unique task text", "earlier report, page 7"),
    ("K12", "gwa_patent_mean", None, "not stated; same as the value of note 2"),
    ("K13", "n_shown", None, "Figure 15.1 shows two groups of 12"),
    ("K14", "cutoff_set", None, "Figure 15.1 legend; how the cut-offs were set is not stated"),
    ("K15", "embed_model", None, "earlier report, pages 4, 8 to 9"),
    ("K16", "figure_labels", "seven printed labels mapped to O*NET 28.3 names (test/targets.tsv)", "Figure 15.1"),
]


def load_embedder(spec):
    f, fn = spec.rsplit(":", 1)
    sp = importlib.util.spec_from_file_location("embedder_mod", f)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return getattr(m, fn)


def parse_set(items, S):
    for it in items or []:
        k, v = it.split("=", 1)
        if k not in S:
            raise SystemExit(f"STOP: unknown setting {k}")
        t = type(S[k])
        S[k] = (v == "True") if t is bool else t(v)
    return S


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("indir")
    ap.add_argument("--out", default="out")
    ap.add_argument("--part", choices=["all", "value"], default="all")
    ap.add_argument("--embedder")
    ap.add_argument("--similarity")
    ap.add_argument("--set", nargs="*")
    a = ap.parse_args(argv)
    S = parse_set(a.set, dict(SETTINGS))
    os.makedirs(a.out, exist_ok=True)

    wage = chain.earnings(a.indir, S)
    t = chain.sample(a.indir, S, wage)
    if a.part == "all":
        if not (a.embedder or a.similarity):
            raise SystemExit("STOP: --part all needs --embedder (a model function) or --similarity (a file of scores); "
                             "no model is called by default")
        pats = chain.load_ai_patents(a.indir, S)
        units = sorted(t["text"].unique())
        cnt = chain.counts_from_similarity(units, pats, a.similarity, S) if a.similarity \
            else chain.counts_from_embedder(units, pats, load_embedder(a.embedder), S)
        t["patents"] = t["text"].map(cnt).fillna(0.0)
        t[["text", "patents"]].drop_duplicates().to_csv(os.path.join(a.out, "patents_per_task.tsv"), sep="\t", index=False)
    tg = chain.task_gwa(a.indir, t)
    g = chain.gwa_table(tg, S)
    g.insert(0, "name", chain.gwa_names(a.indir).reindex(g.index).values)
    fig = chain.shown(g, S) if "patents" in g else None
    c1, c2, cls = chain.value_classes(g, fig, S)
    g["value_class"] = cls
    g.to_csv(os.path.join(a.out, "gwa.tsv"), sep="\t", float_format="%.17g")
    if fig is not None:
        fig["value_class"] = fig["gwa"].map(cls)
        fig.to_csv(os.path.join(a.out, "figure.tsv"), sep="\t", index=False, float_format="%.17g")
    raw = chain.read_onet(a.indir, "tasks")
    summ = pd.DataFrame([
        ("onet_task_rows", len(raw)), ("onet_codes", raw["O*NET-SOC Code"].nunique()),
        ("sample_tasks", len(t)), ("sample_occupations", t["onet"].nunique()),
        ("tasks_in_a_gwa", tg[["onet", "task_id"]].drop_duplicates().shape[0]), ("gwas", len(g)),
        ("cutoff_low", c1), ("cutoff_high", c2)], columns=["item", "value"])
    summ.to_csv(os.path.join(a.out, "summary.tsv"), sep="\t", index=False, float_format="%.17g")
    rows = [(k, n, S.get(n, d) if d is None else d, w) for k, n, d, w in CHOICES]
    pd.DataFrame(rows, columns=["id", "switch", "value", "place"]).to_csv(os.path.join(a.out, "choices.tsv"), sep="\t", index=False)
    print(summ.to_string(index=False))
    return g, fig, summ


if __name__ == "__main__":
    main()
