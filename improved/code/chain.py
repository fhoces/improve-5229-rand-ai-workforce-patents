"""The chain of chapter 15 of "Leading with Artificial Intelligence" (RAND PE-A3414-1, 2024): AI patents matched to O*NET
tasks (method of Sytsma and Sousa, RAND RR-A2655-1, 2023), task values from importance ratings and earnings, and the
average number of AI patents and the average value of tasks for each generalized work activity (GWA), Figure 15.1.
Choices K1..K16 are those of the note frozen before any run. The language model is never called here: `embedder` is a
function passed in that maps a list of texts to an array of vectors; or a file of similarity scores is read instead."""
import os
import zipfile
import numpy as np
import pandas as pd

from settings import FILES, ONET_MEMBERS, COLS


class MissingInput(SystemExit):
    pass


def path(indir, key):
    p = os.path.join(indir, FILES[key])
    if not os.path.exists(p):
        raise MissingInput(f"STOP: input missing: {FILES[key]} (expected under the inputs folder)")
    return p


def require_cols(df, cols, name):
    miss = [c for c in cols if c not in df.columns]
    if miss:
        raise MissingInput(f"STOP: {name} lacks column(s) {miss}")


def read_onet(indir, key):
    z = path(indir, "onet_zip")
    with zipfile.ZipFile(z) as zf:
        if ONET_MEMBERS[key] not in zf.namelist():
            raise MissingInput(f"STOP: {FILES['onet_zip']} lacks {ONET_MEMBERS[key]}")
        with zf.open(ONET_MEMBERS[key]) as f:
            return pd.read_csv(f, sep="\t", dtype=str, keep_default_na=False, na_values=[""], quoting=3)


def num(s):
    return pd.to_numeric(s, errors="coerce")


# ---------- earnings (K6) ----------

def earnings(indir, S):
    """Mean annual wage by detailed SOC code, OEWS May 2023."""
    if S["oews_source"] == "national":
        o = pd.read_excel(path(indir, "oews_national"), dtype=str)
        require_cols(o, ["OCC_CODE", "O_GROUP", "A_MEAN"], FILES["oews_national"])
        o = o[o["O_GROUP"].str.strip() == "detailed"]
        if "I_GROUP" in o:
            o = o[o["I_GROUP"].str.strip() == "cross-industry"]
        o = o.assign(a=num(o["A_MEAN"])).dropna(subset=["a"])
        return o.groupby("OCC_CODE")["a"].first()
    o = pd.read_excel(path(indir, "oews_sector"), dtype=str)
    require_cols(o, ["OCC_CODE", "O_GROUP", "A_MEAN", "TOT_EMP"], FILES["oews_sector"])
    o = o[o["O_GROUP"].str.strip() == "detailed"]
    o = o.assign(a=num(o["A_MEAN"]), e=num(o["TOT_EMP"])).dropna(subset=["a", "e"])
    o = o[o["e"] > 0]
    o["ae"] = o["a"] * o["e"]
    g = o.groupby("OCC_CODE")[["ae", "e"]].sum()
    return g["ae"] / g["e"]                                                              # employment-weighted mean


# ---------- sample, weights, values (K1 to K9) ----------

def sample(indir, S, wage):
    t = read_onet(indir, "tasks")
    require_cols(t, ["O*NET-SOC Code", "Task ID", "Task"], ONET_MEMBERS["tasks"])
    t = t.rename(columns={"O*NET-SOC Code": "onet", "Task ID": "task_id", "Task": "text"})[["onet", "task_id", "text"]]
    t["text"] = t["text"].str.strip()
    t["soc"] = t["onet"].str[:7]
    if S["occupations"] == "detailed":
        t = t[t["onet"].str.endswith(".00")]                                             # K2
    t = t[t["soc"].isin(wage.index)]
    r = read_onet(indir, "ratings")
    require_cols(r, ["O*NET-SOC Code", "Task ID", "Scale ID", "Data Value"], ONET_MEMBERS["ratings"])
    r = r[r["Scale ID"] == S["importance_scale"]]                                        # K4
    if not S["keep_suppressed"] and "Recommend Suppress" in r:
        r = r[r["Recommend Suppress"] != "Y"]
    r = r.rename(columns={"O*NET-SOC Code": "onet", "Task ID": "task_id"})
    r = r.assign(imp=num(r["Data Value"]))[["onet", "task_id", "imp"]].dropna().drop_duplicates(["onet", "task_id"])
    t = t.merge(r, on=["onet", "task_id"], how="inner", validate="1:1")                   # K3
    t["weight"] = t["imp"] / t.groupby("onet")["imp"].transform("sum")                   # K5
    t["earn"] = t["soc"].map(wage)
    t["value"] = t["weight"] * t["earn"]                                                 # K7
    return t.reset_index(drop=True)


def task_gwa(indir, tasks):
    td = read_onet(indir, "task_dwa")
    require_cols(td, ["O*NET-SOC Code", "Task ID", "DWA ID"], ONET_MEMBERS["task_dwa"])
    dw = read_onet(indir, "dwa")
    require_cols(dw, ["Element ID", "DWA ID"], ONET_MEMBERS["dwa"])
    td = td.rename(columns={"O*NET-SOC Code": "onet", "Task ID": "task_id"})
    m = td.merge(dw[["DWA ID", "Element ID"]].drop_duplicates(), on="DWA ID", how="inner", validate="m:1")
    m = m[["onet", "task_id", "Element ID"]].drop_duplicates().rename(columns={"Element ID": "gwa"})   # K8
    return tasks.merge(m, on=["onet", "task_id"], how="inner")


def gwa_names(indir):
    c = read_onet(indir, "content")
    return c.set_index("Element ID")["Element Name"]


# ---------- AI patents per task (K10, K11) ----------

def unit_vectors(x):
    x = np.asarray(x, dtype=np.float64)
    n = np.linalg.norm(x, axis=1, keepdims=True)
    n[n == 0] = 1.0
    return x / n


def load_ai_patents(indir, S):
    p = pd.read_csv(path(indir, "patents"), sep="\t", dtype=str, keep_default_na=False, na_values=[""], quoting=3)
    require_cols(p, ["patent_id", "patent_date", "patent_title"], FILES["patents"])
    a = pd.read_csv(path(indir, "aipd"), sep="\t", dtype=str, keep_default_na=False, na_values=[""])
    require_cols(a, [COLS["aipd_id"], COLS["aipd_is_patent"], COLS["aipd_any_ai"]], FILES["aipd"] + " (names in settings COLS)")
    a = a[num(a[COLS["aipd_is_patent"]]) == 1]
    ai = set(norm_pid(a.loc[num(a[COLS["aipd_any_ai"]]) == 1, COLS["aipd_id"]]))
    p = p[p["patent_title"].notna()].copy()
    p["pid"] = norm_pid(p["patent_id"])
    p["year"] = pd.to_datetime(p["patent_date"], errors="coerce").dt.year
    p = p[(p["year"] >= S["year_min"]) & (p["year"] <= S["year_max"])]
    p["ai"] = p["pid"].isin(ai)
    return p[["pid", "year", "patent_title", "ai"]].reset_index(drop=True)


def norm_pid(s):
    s = s.astype(str).str.strip().str.upper()
    return s.str.replace(r"^([A-Z]*)0*(\d+)$", r"\1\2", regex=True)


def passes(cos, S):
    return cos >= S["threshold"]                                                         # K10, the one place of the threshold


def capped(pairs, S):
    """pairs: unit, pid, cos, ai, order. Keep cos >= threshold, the k highest per unit, ties by patent order."""
    pairs = pairs[passes(pairs["cos"], S)]
    if S["match_pool"] == "ai":
        pairs = pairs[pairs["ai"]]
    pairs = pairs.sort_values(["unit", "cos", "order"], ascending=[True, False, True], kind="mergesort")
    pairs = pairs.groupby("unit", sort=False).head(int(S["max_matches"]))
    return pairs[pairs["ai"]].groupby("unit").size()


def counts_from_embedder(units, patents, embedder, S, chunk=50_000):
    tv = unit_vectors(embedder(list(units)))
    pool = patents if S["match_pool"] == "all_then_ai" else patents[patents["ai"]]
    keep = []
    for s in range(0, len(pool), chunk):
        sub = pool.iloc[s:s + chunk]
        pv = unit_vectors(embedder(sub["patent_title"].tolist()))
        sim = tv @ pv.T
        ti, pj = np.nonzero(passes(sim, S))
        if len(ti):
            keep.append(pd.DataFrame({"unit": np.asarray(units)[ti], "pid": sub["pid"].values[pj], "cos": sim[ti, pj],
                                      "ai": sub["ai"].values[pj], "order": sub.index.values[pj]}))
    if not keep:
        return pd.Series(0, index=pd.Index(units), dtype=float)
    return capped(pd.concat(keep), S).reindex(units, fill_value=0).astype(float)


def counts_from_similarity(units, patents, simfile, S):
    """simfile: task_text, patent_id, cosine (scores made elsewhere with the model). Pairs below the threshold may be left out."""
    s = pd.read_csv(simfile, sep="\t", dtype={"patent_id": str})
    require_cols(s, ["task_text", "patent_id", "cosine"], os.path.basename(simfile))
    s = s.rename(columns={"task_text": "unit", "cosine": "cos"})
    s["pid"] = norm_pid(s["patent_id"])
    s = s.merge(patents[["pid", "ai"]].assign(order=patents.index), on="pid", how="inner")
    if S["match_pool"] == "ai":
        s = s[s["ai"]]
    return capped(s, S).reindex(units, fill_value=0).astype(float)


# ---------- GWA averages, display, value classes (K9, K12 to K14) ----------

def two_step(df, col):
    occ = df.groupby(["gwa", "onet"])[col].mean()
    return occ.groupby("gwa").mean()


def gwa_table(tg, S):
    out = pd.DataFrame({"value": two_step(tg, "value")})                                 # K9
    if "patents" in tg:
        out["patents"] = two_step(tg, "patents") if S["gwa_patent_mean"] == "two_step" \
            else tg.groupby("gwa")["patents"].mean()                                     # K12
    out["n_occ"] = tg.groupby("gwa")["onet"].nunique()
    out["n_task"] = tg.groupby("gwa").size()
    return out.sort_index()


def shown(g, S):
    n = int(S["n_shown"])
    o = g.reset_index().sort_values(["patents", "gwa"], ascending=[False, True], kind="mergesort")   # K13
    top, bot = o.head(n).assign(group="most"), o.tail(n).assign(group="least")
    return pd.concat([top, bot]).reset_index(drop=True)


def value_classes(g, fig, S):
    base = g["value"] if S["cutoff_set"] == "all" or fig is None else g.loc[fig["gwa"], "value"]  # K14
    c1, c2 = np.quantile(base.values, [1 / 3, 2 / 3])
    cls = np.where(g["value"] < c1, "low", np.where(g["value"] > c2, "high", "medium"))
    return float(c1), float(c2), pd.Series(cls, index=g.index)
