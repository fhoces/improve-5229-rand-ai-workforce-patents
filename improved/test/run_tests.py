"""Tests of the chain on made-up files (frozen note: T1 to T5 must pass, planted errors P1 to P9 must fail T2).
Usage: python3 test/run_tests.py   (writes test/RESULTS.txt)"""
import os
import shutil
import subprocess
import sys
import tempfile

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(os.path.dirname(HERE), "code")
sys.path.insert(0, HERE)
from make_fake import make, write_folder  # noqa: E402
from reference import reference  # noqa: E402

EMB = os.path.join(HERE, "standin_embedder.py") + ":embed"
LOG = []


def say(ok, name, detail=""):
    LOG.append(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}".rstrip())
    print(LOG[-1])
    return ok


def run(code, indir, out, *extra):
    r = subprocess.run([sys.executable, "-I", os.path.join(code, "run_all.py"), indir, "--out", out, *extra],
                       capture_output=True, text=True)
    return r


def read(out):
    g = pd.read_csv(os.path.join(out, "gwa.tsv"), sep="\t", index_col=0)
    f = pd.read_csv(os.path.join(out, "figure.tsv"), sep="\t")
    s = pd.read_csv(os.path.join(out, "summary.tsv"), sep="\t").set_index("item")["value"]
    return g, f, s


def compare(out, ref, tol=1e-9):
    """Largest gap between the chain's outputs and the reference; inf when the set of GWAs or the ranking differs."""
    g, f, s = read(out)
    if set(g.index) != set(ref["gwa"]) or list(f["gwa"]) != ref["shown"]:
        return float("inf")
    gaps = [abs(g.loc[k, "value"] - v[0]) / max(1, abs(v[0])) for k, v in ref["gwa"].items()]
    gaps += [abs(g.loc[k, "patents"] - v[1]) for k, v in ref["gwa"].items()]
    gaps += [abs(s["cutoff_low"] - ref["cut"][0]) / ref["cut"][0], abs(s["cutoff_high"] - ref["cut"][1]) / ref["cut"][1]]
    gaps += [abs(s["sample_tasks"] - ref["n_tasks"]), abs(s["sample_occupations"] - ref["n_occ"])]
    return max(gaps)


def hand_case(d):
    T = lambda c, i, x: {"O*NET-SOC Code": c, "Task ID": i, "Task": x}
    R = lambda c, i, v: {"O*NET-SOC Code": c, "Task ID": i, "Scale ID": "IM", "Data Value": v, "Recommend Suppress": "N"}
    D = lambda c, i, w: {"O*NET-SOC Code": c, "Task ID": i, "DWA ID": w}
    tasks = [T("11-1111.00", "1", "alpha"), T("11-1111.00", "2", "beta"), T("11-2222.00", "3", "gamma"),
             T("11-2222.00", "4", "delta"), T("11-1111.01", "5", "alpha")]
    ratings = [R("11-1111.00", "1", "4"), R("11-1111.00", "2", "2"), R("11-2222.00", "3", "3"), R("11-2222.00", "4", "1"),
               R("11-1111.01", "5", "5"),
               {"O*NET-SOC Code": "11-1111.00", "Task ID": "1", "Scale ID": "RT", "Data Value": "90"}]
    dwa = [{"Element ID": "G1", "DWA ID": "G1.a"}, {"Element ID": "G1", "DWA ID": "G1.b"}, {"Element ID": "G2", "DWA ID": "G2.a"}]
    tdwa = [D("11-1111.00", "1", "G1.a"), D("11-1111.00", "1", "G1.b"), D("11-1111.00", "2", "G1.a"),
            D("11-1111.00", "2", "G2.a"), D("11-2222.00", "3", "G1.b"), D("11-2222.00", "4", "G2.a"), D("11-1111.01", "5", "G2.a")]
    content = [{"Element ID": "G1", "Element Name": "One"}, {"Element ID": "G2", "Element Name": "Two"}]
    O = lambda soc, emp, am, grp="detailed": {"NAICS": "54", "OCC_CODE": soc, "O_GROUP": grp, "TOT_EMP": emp, "A_MEAN": am}
    oews = [O("11-1111", "100", "60000"), O("11-1111", "300", "100000"), O("11-2222", "50", "40000"),
            O("11-2222", "70", "*"), O("11-1110", "999", "1", "broad")]
    P = lambda i, y: {"patent_id": i, "patent_type": "utility", "patent_date": f"{y}-01-01", "patent_title": "t" + i}
    patents = [P("1", 2000), P("2", 2000), P("3", 2000), P("4", 2000), P("5", 2000), P("6", 2021)]
    aipd = [{"doc_id": i, "flag_patent": 1, "predict50_any_ai": int(i != "3")} for i in "123456"]
    write_folder(d, tasks, ratings, tdwa, dwa, content, oews, patents, aipd)
    sim = pd.DataFrame([("alpha", "1", .9), ("alpha", "2", .85), ("alpha", "3", .95), ("alpha", "4", .79),
                        ("beta", "5", .80), ("gamma", "6", .99), ("delta", "1", .81)], columns=["task_text", "patent_id", "cosine"])
    sim.to_csv(os.path.join(d, "similarity.tsv"), sep="\t", index=False)
    # worked by hand: wages A 90000, B 40000; values A 60000, 30000; B 30000, 10000; patents 2, 1, 0, 1
    return {"G1": (37500.0, 0.75), "G2": (20000.0, 1.0)}, (20000 + 17500 / 3, 20000 + 2 * 17500 / 3)


def edge_case(d):
    """Added at the second check: patents granted on the first and last days of 1976 to 2020 and just outside, and a task
    whose highest match is not an AI patent (so that the place of the cap matters). Returns AI patents per task text
    for the defaults, for max_matches=2, and for max_matches=2 with match_pool=all_then_ai, worked out by hand."""
    hand_case(d)
    P = lambda i, day: {"patent_id": i, "patent_type": "utility", "patent_date": day, "patent_title": "t" + i}
    patents = [P("11", "1976-01-06"), P("12", "2020-12-29"), P("13", "1975-12-30"), P("14", "2021-01-05"),
               P("21", "2000-01-01"), P("22", "2000-01-01"), P("23", "2000-01-01"), P("24", "2000-01-01")]
    aipd = [{"doc_id": p["patent_id"], "flag_patent": 1, "predict50_any_ai": int(p["patent_id"] != "21")} for p in patents]
    pd.DataFrame(patents).to_csv(os.path.join(d, "patents", "g_patent.tsv"), sep="\t", index=False)
    pd.DataFrame(aipd).to_csv(os.path.join(d, "aipd", "ai_model_predictions.tsv"), sep="\t", index=False)
    sim = pd.DataFrame([("alpha", "11", .90), ("alpha", "12", .85), ("alpha", "13", .95), ("alpha", "14", .95),
                        ("beta", "21", .99), ("beta", "22", .95), ("beta", "23", .90), ("beta", "24", .85)],
                       columns=["task_text", "patent_id", "cosine"])
    sim.to_csv(os.path.join(d, "similarity.tsv"), sep="\t", index=False)
    return {(): {"alpha": 2, "beta": 3}, ("max_matches=2",): {"alpha": 2, "beta": 2},
            ("max_matches=2", "match_pool=all_then_ai"): {"alpha": 2, "beta": 1}}


PLANTS = {
    "P1 weight not normalised": ('t["weight"] = t["imp"] / t.groupby("onet")["imp"].transform("sum")', 't["weight"] = t["imp"]'),
    "P2 GWA means pooled": ('out["patents"] = two_step(tg, "patents") if', 'out["patents"] = tg.groupby("gwa")["patents"].mean() if'),
    "P3 earnings by broad group": ('t["earn"] = t["soc"].map(wage)', 't["earn"] = t["soc"].str[:6].map(wage.groupby(wage.index.str[:6]).mean())'),
    "P4 threshold 0.75": ('return cos >= S["threshold"]', 'return cos >= 0.75'),
    "P5 cap ignored": ('pairs = pairs.groupby("unit", sort=False).head(int(S["max_matches"]))', 'pass'),
    "P6 non-AI patents counted": ('p["ai"] = p["pid"].isin(ai)', 'p["ai"] = True'),
    "P7 once per DWA": ('m = m[["onet", "task_id", "Element ID"]].drop_duplicates()', 'm = m[["onet", "task_id", "Element ID"]]'),
    "P8 breakout codes kept": ('t = t[t["onet"].str.endswith(".00")]', 'pass'),
    "P9 plain mean over sectors": ('return g["ae"] / g["e"]', 'return o.groupby("OCC_CODE")["a"].mean()'),
}


def main():
    tmp = tempfile.mkdtemp()
    try:
        # T1 hand case, through the similarity path and with n_shown = 1
        h = os.path.join(tmp, "hand"); want, cut = hand_case(h)
        r = run(CODE, h, os.path.join(h, "out"), "--similarity", os.path.join(h, "similarity.tsv"), "--set", "n_shown=1")
        ok = r.returncode == 0
        if ok:
            g, f, s = read(os.path.join(h, "out"))
            gap = max([abs(g.loc[k, "value"] - v[0]) for k, v in want.items()] + [abs(g.loc[k, "patents"] - v[1]) for k, v in want.items()]
                      + [abs(s["cutoff_low"] - cut[0]), abs(s["cutoff_high"] - cut[1])])
            ok = gap < 1e-9 and list(f["gwa"]) == ["G2", "G1"] and s["sample_tasks"] == 4 and s["sample_occupations"] == 2 \
                and list(g["value_class"]) == ["high", "low"]
        say(ok, "T1 hand case", r.stderr[-300:] if r.returncode else "")
        # T2 chain against the reference on made-up files
        d = os.path.join(tmp, "fake"); make(d, 7)
        ref = reference(d)
        say(ref["max_uncapped"] > 200, "T2 setup: made-up files hold a task with more than 200 AI matches",
            f"({ref['max_uncapped']} before the cap; the reference has {len(ref['gwa'])} GWAs, {ref['n_tasks']} tasks)")
        r = run(CODE, d, os.path.join(tmp, "o2"), "--embedder", EMB)
        gap = compare(os.path.join(tmp, "o2"), ref) if r.returncode == 0 else float("inf")
        say(gap < 1e-9, "T2 chain equals reference (embedder path)", f"largest gap {gap:.3g} {r.stderr[-300:]}")
        # T5 similarity path gives the same result
        r = run(CODE, d, os.path.join(tmp, "o5"), "--similarity", os.path.join(d, "similarity.tsv"))
        gap5 = compare(os.path.join(tmp, "o5"), reference(d, similarity=os.path.join(d, "similarity.tsv"))) if r.returncode == 0 else float("inf")
        say(gap5 < 1e-9, "T5 similarity path equals reference", f"largest gap {gap5:.3g}")
        g2, f2, s2 = read(os.path.join(tmp, "o2"))
        # T3 each switch alternative runs and moves the result
        for sw in ["occupations=all_onet", "keep_suppressed=False", "match_pool=all_then_ai", "gwa_patent_mean=pooled",
                   "cutoff_set=shown", "threshold=0.9", "max_matches=50", "year_max=2010"]:
            o = os.path.join(tmp, "o3-" + sw.split("=")[0])
            r = run(CODE, d, o, "--embedder", EMB, "--set", sw)
            if r.returncode:
                say(False, f"T3 {sw}", r.stderr[-200:]); continue
            g3, f3, s3 = read(o)
            moved = not (g3[["value", "patents"]].round(9).equals(g2[["value", "patents"]].round(9)) and s3.equals(s2))
            say(moved, f"T3 switch {sw} changes the result")
        # T6 (added at the second check) years at the edges of 1976 to 2020, and the cap applied before or after the AI filter
        e = os.path.join(tmp, "edge"); want6 = edge_case(e)
        for sets, w in want6.items():
            o = os.path.join(tmp, "o6-" + "-".join(x.split("=")[1] for x in sets))
            r = run(CODE, e, o, "--similarity", os.path.join(e, "similarity.tsv"), *(("--set",) + sets if sets else ()))
            got = pd.read_csv(os.path.join(o, "patents_per_task.tsv"), sep="\t").set_index("text")["patents"].to_dict() \
                if r.returncode == 0 else {}
            ok = all(got.get(k) == v for k, v in w.items())
            say(ok, f"T6 edge case {' '.join(sets) or 'defaults'}", f"want {w} got {got} {r.stderr[-200:]}".rstrip())
        # T4 missing input
        e = os.path.join(tmp, "empty"); os.makedirs(e)
        r = run(CODE, e, os.path.join(tmp, "o4"), "--part", "value")
        say(r.returncode != 0 and "STOP: input missing" in (r.stderr + r.stdout), "T4 missing input stops with its name")
        r = run(CODE, d, os.path.join(tmp, "o4b"))
        say(r.returncode != 0 and "no model is called" in (r.stderr + r.stdout), "T4 no embedder and no scores: stops")
        # planted errors must fail T2
        for name, (old, new) in PLANTS.items():
            c = os.path.join(tmp, "code-" + name.split()[0]); shutil.copytree(CODE, c)
            src = open(os.path.join(c, "chain.py")).read()
            if old not in src:
                say(False, name, "plant text not found"); continue
            open(os.path.join(c, "chain.py"), "w").write(src.replace(old, new, 1))
            o = os.path.join(tmp, "op-" + name.split()[0])
            r = run(c, d, o, "--embedder", EMB)
            gap = compare(o, ref) if r.returncode == 0 else float("inf")
            say(gap > 1e-6, f"{name}: T2 fails as it must", f"largest gap {gap:.3g}")
    finally:
        shutil.rmtree(tmp)
    open(os.path.join(HERE, "RESULTS.txt"), "w").write("\n".join(LOG) + "\n")
    bad = [l for l in LOG if l.startswith("FAIL")]
    print(f"{len(LOG) - len(bad)} of {len(LOG)} passed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
