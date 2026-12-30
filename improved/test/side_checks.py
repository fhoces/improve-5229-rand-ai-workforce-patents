"""Side checks SC1 to SC4 of the frozen note: the outputs of a run on the real public files against the numbers printed in
chapter 15 (test/targets.tsv). Usage: python3 test/side_checks.py <out folder>  (appends to <out>/checks.txt)"""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))


def band(ours, target):
    return abs(ours - target) <= 0.04 * abs(target)


def main(out):
    t = pd.read_csv(os.path.join(HERE, "targets.tsv"), sep="\t", dtype={"onet_gwa": str})
    side = t[t["kind"] == "side"].set_index("label_printed")["target"].astype(float)
    s = pd.read_csv(os.path.join(out, "summary.tsv"), sep="\t").set_index("item")["value"]
    g = pd.read_csv(os.path.join(out, "gwa.tsv"), sep="\t", index_col=0)
    L = []
    def add(name, ours, target, ok, note=""):
        L.append(f"{'passed' if ok else 'failed'}\t{name}\tours {ours:,.6g}\tpaper {target:,.6g}\t{note}".rstrip())
    rows, codes = s["onet_task_rows"], s["onet_codes"]
    add("SC1 O*NET task rows, more than 19,000", rows, side["O*NET task rows above"], 19000 < rows < 20000)
    add("SC1 O*NET occupations", codes, side["O*NET occupations"], codes == side["O*NET occupations"], "exact")
    for k, lab in [("sample_tasks", "sample tasks"), ("sample_occupations", "sample occupations")]:
        add(f"SC2 {lab}", s[k], side[lab], band(s[k], side[lab]), f"4 percent band; gap {s[k] - side[lab]:+.0f}")
    for k, lab in [("cutoff_low", "cut-off low"), ("cutoff_high", "cut-off high")]:
        add(f"SC3 {lab} (dollars)", s[k], side[lab], band(s[k], side[lab]), f"4 percent band; ratio {s[k] / side[lab]:.4f}")
    bars = t[t["kind"] == "bar"]
    ours = g["value_class"].reindex(bars["onet_gwa"]).values
    agree = int((ours == bars["value_class"].values).sum())
    L.append(f"report\tSC4 value class of the 24 GWAs shown\t{agree} of 24 agree\t\t"
             + "; ".join(f"{gw} ours {o} paper {p}" for gw, o, p in zip(bars["onet_gwa"], ours, bars["value_class"]) if o != p))
    with open(os.path.join(out, "checks.txt"), "a") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1])
