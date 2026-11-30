"""史载例外表改正前的推步：在临时工作树里去掉 dingshuo_exceptions.csv 的进、不进、退诸条（留置闰），
重跑 main_series_reckoning_eval，与现行逐月表对比，写 data/calendar/exceptions_raw_diffs.csv（历,年,月,现推步朔,改正前推步朔,张表朔）。

表列之条有的已被排月规则覆盖（改正前后同），不能按表直接数；邻月顺移之月亦在此列出。供 rili_credibility.py 用。
例外表、排月规则改后须重跑（约需 1.5 GB 磁盘）。用法（仓库根）：python3 scripts/calendar_data/exceptions_raw_diffs.py
"""
import csv
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MONTHS = "data/calendar/main_series_reckoning_months.csv"


def load(p):
    return list(csv.DictReader(l for l in open(p, encoding="utf-8") if not l.startswith("#")))


def main():
    cur = load(ROOT / MONTHS)
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as td:
        wt = Path(td) / "wt"
        subprocess.run(["git", "worktree", "add", "-q", "--detach", str(wt), "HEAD"], cwd=ROOT, check=True)
        try:
            p = wt / "data/calendar/dingshuo_exceptions.csv"
            keep = []
            for l in (ROOT / "data/calendar/dingshuo_exceptions.csv").read_text(encoding="utf-8").splitlines(True):
                c = l.split(",")
                keep.append("" if (not l.startswith(("#", "历,")) and len(c) > 7 and c[6] in ("进", "不进", "退")) else l)
            p.write_text("".join(keep), encoding="utf-8")
            subprocess.run(["cargo", "run", "-q", "--release", "--manifest-path", "rust/Cargo.toml", "-p", "lunar-core", "--no-default-features",
                            "--features", "real-f64", "--example", "main_series_reckoning_eval"], cwd=wt, check=True, stdout=subprocess.DEVNULL)
            raw = {(r["历"], r["年"], r["月"]): r["推步朔"] for r in load(wt / MONTHS)}
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT, check=True)
    out = ROOT / "data/calendar/exceptions_raw_diffs.csv"
    with open(out, "w", encoding="utf-8", newline="") as fh:
        fh.write("# 史载例外表进、不进、退诸条（含所致邻月顺移）改正前的推步朔，与现行不同之月（scripts/calendar_data/exceptions_raw_diffs.py 生成，勿手改）。\n")
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["历", "年", "月", "现推步朔", "改正前推步朔", "张表朔", "分类", "证据等级"])
        n = 0
        for r in cur:
            q = raw.get((r["历"], r["年"], r["月"]))
            if q and q != r["推步朔"]:
                w.writerow([r["历"], r["年"], r["月"], r["推步朔"], q, r["张表朔"], r["分类"], r["证据等级"]])
                n += 1
    print("写", out, n, "月；键不合", sum((r["历"], r["年"], r["月"]) not in raw for r in cur))


if __name__ == "__main__":
    main()
