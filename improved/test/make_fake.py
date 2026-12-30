"""Made-up inputs with the layout of the real files (O*NET 28.3 text files in a zip, the OEWS national sector table, the
AI Patent Dataset, PatentsView g_patent). No number of the study is in here. Usage: python3 make_fake.py <folder> [seed]"""
import os
import random
import sys
import zipfile

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from standin_embedder import embed  # noqa: E402

TS = ["O*NET-SOC Code", "Task ID", "Task", "Task Type", "Incumbents Responding", "Date", "Domain Source"]
TR = ["O*NET-SOC Code", "Task ID", "Scale ID", "Category", "Data Value", "N", "Standard Error", "Lower CI Bound",
      "Upper CI Bound", "Recommend Suppress", "Date", "Domain Source"]
TD = ["O*NET-SOC Code", "Task ID", "DWA ID", "Date", "Domain Source"]
DW = ["Element ID", "IWA ID", "DWA ID", "DWA Title"]
CM = ["Element ID", "Element Name", "Description"]
OE = ['AREA', 'AREA_TITLE', 'AREA_TYPE', 'PRIM_STATE', 'NAICS', 'NAICS_TITLE', 'I_GROUP', 'OWN_CODE', 'OCC_CODE', 'OCC_TITLE',
      'O_GROUP', 'TOT_EMP', 'EMP_PRSE', 'JOBS_1000', 'LOC_QUOTIENT', 'PCT_TOTAL', 'PCT_RPT', 'H_MEAN', 'A_MEAN', 'MEAN_PRSE',
      'H_PCT10', 'H_PCT25', 'H_MEDIAN', 'H_PCT75', 'H_PCT90', 'A_PCT10', 'A_PCT25', 'A_MEDIAN', 'A_PCT75', 'A_PCT90', 'ANNUAL', 'HOURLY']


def write_folder(d, tasks, ratings, tdwa, dwa, content, oews, patents=None, aipd=None):
    """Each argument is a list of dicts keyed by the real column names; missing columns are left blank."""
    os.makedirs(os.path.join(d, "onet"), exist_ok=True)
    with zipfile.ZipFile(os.path.join(d, "onet", "db_28_3.zip"), "w") as z:
        for name, rows, cols in [("Task Statements", tasks, TS), ("Task Ratings", ratings, TR), ("Tasks to DWAs", tdwa, TD),
                                 ("DWA Reference", dwa, DW), ("Content Model Reference", content, CM)]:
            df = pd.DataFrame(rows).reindex(columns=cols)
            z.writestr(f"db_28_3_text/{name}.txt", df.to_csv(sep="\t", index=False))
    os.makedirs(os.path.join(d, "oews"), exist_ok=True)
    pd.DataFrame(oews).reindex(columns=OE).to_excel(os.path.join(d, "oews", "natsector_M2023_dl.xlsx"), index=False)
    if patents is not None:
        os.makedirs(os.path.join(d, "patents"), exist_ok=True)
        pd.DataFrame(patents).to_csv(os.path.join(d, "patents", "g_patent.tsv"), sep="\t", index=False)
        os.makedirs(os.path.join(d, "aipd"), exist_ok=True)
        pd.DataFrame(aipd).to_csv(os.path.join(d, "aipd", "ai_model_predictions.tsv"), sep="\t", index=False)


WORDS = ("analyze inspect monitor schedule record design operate repair negotiate coach teach sell advise compute "
         "measure assemble load drive plan budget review test install clean report sort weld paint survey").split()
OBJ = ("data equipment budgets reports machines patients students clients schedules materials systems records parts "
       "vehicles software contracts samples structures staff products").split()
SECTORS = [("11", "5"), ("31-33", "5"), ("52", "5"), ("54", "5"), ("62", "58"), ("99", "123")]


def make(d, seed=7):
    rng = random.Random(seed)
    gwas = [f"4.A.{i}.a.{j}" for i in (1, 2, 3, 4, 5) for j in (1, 2, 3, 4, 5, 6)]   # 30 GWAs, more than the 24 shown
    content = [{"Element ID": g, "Element Name": f"Activity {k + 1}", "Description": ""} for k, g in enumerate(gwas)]
    dwa = []
    for g in gwas:
        for i in range(1, 3):
            for j in range(1, 3):
                dwa.append({"Element ID": g, "IWA ID": f"{g}.I0{i}", "DWA ID": f"{g}.I0{i}.D0{j}", "DWA Title": "x"})
    socs = [f"{a}-{b}{c:02d}" for a in (11, 13, 15, 29, 41, 47, 51) for b in (10, 20) for c in (11, 12)]   # 28 detailed
    socs = sorted(socs)
    tasks, ratings, tdwa, oews = [], [], [], []
    tid = 1000
    texts = []
    for si, soc in enumerate(socs):
        codes = [soc + ".00"] + ([soc + ".01"] if si % 5 == 0 else [])            # O*NET breakouts on some codes
        for code in codes:
            for k in range(rng.randint(4, 9)):
                tid += 1
                if texts and rng.random() < 0.15:
                    text = rng.choice(texts)                                       # a text shared by occupations
                else:
                    text = f"{rng.choice(WORDS).capitalize()} {rng.choice(OBJ)} and {rng.choice(WORDS)} {rng.choice(OBJ)} for {rng.choice(OBJ)}."
                    texts.append(text)
                tasks.append({"O*NET-SOC Code": code, "Task ID": str(tid), "Task": text, "Task Type": "Core",
                              "Incumbents Responding": "50", "Date": "08/2023", "Domain Source": "Incumbent"})
                for cat in range(1, 8):
                    ratings.append({"O*NET-SOC Code": code, "Task ID": str(tid), "Scale ID": "FT", "Category": str(cat),
                                    "Data Value": f"{rng.uniform(0, 40):.2f}", "N": "50", "Recommend Suppress": "N"})
                if rng.random() < 0.9:                                             # some tasks carry no rating
                    ratings.append({"O*NET-SOC Code": code, "Task ID": str(tid), "Scale ID": "IM", "Category": "",
                                    "Data Value": f"{rng.uniform(2.5, 5):.2f}", "N": "50",
                                    "Recommend Suppress": "Y" if rng.random() < 0.05 else "N"})
                ratings.append({"O*NET-SOC Code": code, "Task ID": str(tid), "Scale ID": "RT", "Category": "",
                                "Data Value": f"{rng.uniform(50, 100):.2f}", "N": "50", "Recommend Suppress": "N"})
                if rng.random() < 0.92:                                            # some tasks reach no GWA
                    g = rng.choice(gwas)
                    ds = [x for x in dwa if x["Element ID"] == g]
                    for x in rng.sample(ds, rng.randint(1, 3)):                    # several DWAs of one GWA
                        tdwa.append({"O*NET-SOC Code": code, "Task ID": str(tid), "DWA ID": x["DWA ID"]})
                    if rng.random() < 0.3:
                        g2 = rng.choice(gwas)
                        tdwa.append({"O*NET-SOC Code": code, "Task ID": str(tid),
                                     "DWA ID": rng.choice([x for x in dwa if x["Element ID"] == g2])["DWA ID"]})
        # OEWS rows: the occupation in several sectors, with blanks as the BLS writes them
        base = rng.uniform(35000, 140000)
        for naics, own in SECTORS:
            if rng.random() < 0.25:
                continue
            emp = rng.choice([str(rng.randint(30, 90000))] * 9 + ["**"])
            am = rng.choice([f"{base * rng.uniform(0.7, 1.4):.0f}"] * 9 + ["*"])
            oews.append({"AREA": 99, "AREA_TITLE": "U.S.", "AREA_TYPE": 1, "PRIM_STATE": "US", "NAICS": naics, "I_GROUP": "sector",
                         "OWN_CODE": own, "OCC_CODE": soc, "OCC_TITLE": f"Occupation {soc}", "O_GROUP": "detailed",
                         "TOT_EMP": emp, "A_MEAN": am})
    # a detailed SOC code with no wage anywhere, and broad rows that share the first 6 characters
    oews.append({"AREA": 99, "NAICS": "54", "I_GROUP": "sector", "OWN_CODE": "5", "OCC_CODE": socs[3], "O_GROUP": "broad",
                 "TOT_EMP": "500", "A_MEAN": "999999"})
    for naics, own in SECTORS:
        oews.append({"AREA": 99, "NAICS": naics, "I_GROUP": "sector", "OWN_CODE": own, "OCC_CODE": "00-0000",
                     "O_GROUP": "total", "TOT_EMP": "100000", "A_MEAN": "50000"})
    # patents: near copies of task texts, so that some pairs pass 0.80, some fall between 0.75 and 0.80
    uniq = sorted(set(t["Task"] for t in tasks))
    patents, aipd = [], []
    pid = 5000000
    def add(title, ai, year):
        nonlocal pid
        pid += 1
        patents.append({"patent_id": str(pid), "patent_type": "utility", "patent_date": f"{year}-06-0{rng.randint(1, 9)}",
                        "patent_title": title, "withdrawn": "0"})
        aipd.append({"doc_id": str(pid), "flag_patent": 1, "predict50_any_ai": int(ai), "predict50_ml": int(ai and rng.random() < .5),
                     "ai_score_any_ai": f"{rng.random():.3f}"})
    for u in uniq:
        for _ in range(rng.randint(0, 6)):
            w = u.rstrip(".").split()
            k = rng.randint(0, 3)
            for _ in range(k):
                w[rng.randrange(len(w))] = rng.choice(WORDS + OBJ)
            add(" ".join(w) + (" system" if rng.random() < .5 else ""), rng.random() < 0.5, rng.randint(1976, 2023))
    big = uniq[0]
    for _ in range(260):                                                           # one task with more than 200 AI matches
        add(big.rstrip(".") + rng.choice(["", " method", " apparatus"]), True, rng.randint(1990, 2020))
    for _ in range(40):
        add(big.rstrip("."), False, rng.randint(1990, 2020))
    for _ in range(600):
        add(" ".join(rng.choice(WORDS + OBJ) for _ in range(5)), rng.random() < 0.3, rng.randint(1976, 2020))
    write_folder(d, tasks, ratings, tdwa, dwa, content, oews, patents, aipd)
    # the same scores as a file, for the --similarity path (pairs at 0.5 and above)
    tv = embed(uniq); pv = embed([p["patent_title"] for p in patents])
    tv = tv / np.linalg.norm(tv, axis=1, keepdims=True); pv = pv / np.maximum(np.linalg.norm(pv, axis=1, keepdims=True), 1e-12)
    s = tv @ pv.T
    ti, pj = np.nonzero(s >= 0.5)
    pd.DataFrame({"task_text": np.array(uniq)[ti], "patent_id": [patents[j]["patent_id"] for j in pj], "cosine": s[ti, pj]}) \
        .to_csv(os.path.join(d, "similarity.tsv"), sep="\t", index=False, float_format="%.17g")


if __name__ == "__main__":
    make(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 7)
