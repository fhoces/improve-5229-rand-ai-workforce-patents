"""An independent version of the chain for tests, written from the frozen note with plain loops (no pandas groupby, a
brute-force cosine). Defaults of the note only. Returns a dict with the same items as the chain's outputs."""
import csv
import io
import math
import zipfile

import pandas as pd

from standin_embedder import embed


def rows(z, name):
    with zipfile.ZipFile(z) as zf:
        txt = zf.read(f"db_28_3_text/{name}.txt").decode()
    return list(csv.DictReader(io.StringIO(txt), delimiter="\t", quoting=csv.QUOTE_NONE))


def fnum(x):
    try:
        v = float(x)
        return None if math.isnan(v) else v
    except (TypeError, ValueError):
        return None


def quantile(vals, q):
    v = sorted(vals)
    pos = q * (len(v) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


def reference(d, similarity=None, threshold=0.80, cap=200, n_shown=12, y0=1976, y1=2020):
    z = f"{d}/onet/db_28_3.zip"
    # earnings: employment-weighted mean of A_MEAN over sector rows of detailed codes
    o = pd.read_excel(f"{d}/oews/natsector_M2023_dl.xlsx", dtype=str)
    num, den = {}, {}
    for r in o.to_dict("records"):
        if str(r["O_GROUP"]).strip() != "detailed":
            continue
        a, e = fnum(r["A_MEAN"]), fnum(r["TOT_EMP"])
        if a is None or e is None or e <= 0:
            continue
        num[r["OCC_CODE"]] = num.get(r["OCC_CODE"], 0.0) + a * e
        den[r["OCC_CODE"]] = den.get(r["OCC_CODE"], 0.0) + e
    wage = {k: num[k] / den[k] for k in num}
    imp = {}
    for r in rows(z, "Task Ratings"):
        if r["Scale ID"] == "IM" and fnum(r["Data Value"]) is not None:
            imp.setdefault((r["O*NET-SOC Code"], r["Task ID"]), fnum(r["Data Value"]))
    tasks = []
    for r in rows(z, "Task Statements"):
        c = r["O*NET-SOC Code"]
        if c.endswith(".00") and c[:7] in wage and (c, r["Task ID"]) in imp:
            tasks.append({"onet": c, "tid": r["Task ID"], "text": r["Task"].strip(), "imp": imp[(c, r["Task ID"])]})
    tot = {}
    for t in tasks:
        tot[t["onet"]] = tot.get(t["onet"], 0.0) + t["imp"]
    for t in tasks:
        t["value"] = t["imp"] / tot[t["onet"]] * wage[t["onet"][:7]]
    # AI patents per task text
    ai = set()
    import csv as _c
    with open(f"{d}/aipd/ai_model_predictions.tsv") as f:
        for r in _c.DictReader(f, delimiter="\t"):
            if r["flag_patent"] == "1" and r["predict50_any_ai"] == "1":
                ai.add(r["doc_id"].lstrip("0"))
    pats = []
    with open(f"{d}/patents/g_patent.tsv") as f:
        for i, r in enumerate(_c.DictReader(f, delimiter="\t", quoting=_c.QUOTE_NONE)):
            y = int(r["patent_date"][:4])
            if y0 <= y <= y1 and r["patent_id"].lstrip("0") in ai and r["patent_title"]:
                pats.append((i, r["patent_id"].lstrip("0"), r["patent_title"]))
    units = sorted(set(t["text"] for t in tasks))
    sims = {u: [] for u in units}
    if similarity is None:
        uv, pv = embed(units), embed([p[2] for p in pats])
        def unit(v):
            n = math.sqrt(sum(x * x for x in v)) or 1.0
            return [x / n for x in v]
        uv = [unit(v) for v in uv]; pv = [unit(v) for v in pv]
        for a, u in enumerate(units):
            for b, p in enumerate(pats):
                c = sum(x * y for x, y in zip(uv[a], pv[b]))
                if c >= threshold:
                    sims[u].append((-c, p[0]))
    else:
        order = {p[1]: p[0] for p in pats}
        with open(similarity) as f:
            for r in _c.DictReader(f, delimiter="\t"):
                pid = r["patent_id"].lstrip("0")
                if r["task_text"] in sims and pid in order and float(r["cosine"]) >= threshold:
                    sims[r["task_text"]].append((-float(r["cosine"]), order[pid]))
    count = {u: len(sorted(v)[:cap]) for u, v in sims.items()}
    # tasks to GWAs, once per GWA
    dwa_g = {r["DWA ID"]: r["Element ID"] for r in rows(z, "DWA Reference")}
    tg = {}
    for r in rows(z, "Tasks to DWAs"):
        g = dwa_g.get(r["DWA ID"])
        if g:
            tg.setdefault((r["O*NET-SOC Code"], r["Task ID"]), set()).add(g)
    cell = {}
    for t in tasks:
        for g in tg.get((t["onet"], t["tid"]), ()):
            cell.setdefault(g, {}).setdefault(t["onet"], []).append((t["value"], count[t["text"]]))
    out = {}
    for g, occs in cell.items():
        vm = [sum(x[0] for x in L) / len(L) for L in occs.values()]
        pm = [sum(x[1] for x in L) / len(L) for L in occs.values()]
        out[g] = (sum(vm) / len(vm), sum(pm) / len(pm))
    c1 = quantile([v[0] for v in out.values()], 1 / 3)
    c2 = quantile([v[0] for v in out.values()], 2 / 3)
    rank = sorted(out, key=lambda g: (-out[g][1], g))
    return {"gwa": out, "cut": (c1, c2), "shown": rank[:n_shown] + rank[-n_shown:],
            "n_tasks": len(tasks), "max_uncapped": max(len(v) for v in sims.values()), "n_occ": len(set(t["onet"] for t in tasks))}
