"""进朔定限假说检验：大衍系定朔诸历（麟德、大衍、五纪、正元、宣明）逐月定小余、术文进朔限与朔证据对照。

缘起：正元历两个「证推步误」之月（795 年十月、796 年三月）方向相反——一月定小余过限而官历不进，
一月未过限而官历进朔。术文进朔限随节气变（五纪、正元借大衍步轨漏刻），若官历实用不随节气之定限，
两月可同时相合。此程序检验：以证据（B 级当时文字；另列加 C 级史书）判各月官历进与不进，
比较「术文进朔限」与「定限 L」（扫 15—24 时）的相合条数，并列正元历临界附近有证之月。

用法（仓库根）：uv run --project scripts python scripts/calendar_data/jinshuo_fixed_limit_check.py
先以 cargo 跑 dayan_months_dump 导出逐月定小余与进朔限，生成 doc/calendar/jinshuo-fixed-limit-check.md。
"""
import csv
import io
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIS = ["麟德历", "大衍历", "五纪历", "正元历", "宣明历"]
GZ = ["甲乙丙丁戊己庚辛壬癸"[i % 10] + "子丑寅卯辰巳午未申酉戌亥"[i % 12] for i in range(60)]


def gz(jdn):
    return GZ[(jdn + 49) % 60]


def rows(path):
    return csv.DictReader(l for l in open(path, encoding="utf-8") if not l.startswith("#"))


def main():
    out = subprocess.run(["cargo", "run", "-q", "--release", "--manifest-path", "rust/Cargo.toml", "-p", "lunar-core",
                          "--no-default-features", "--features", "real-f64", "--example", "dayan_months_dump", *LIS],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    dump = {(r["历"], int(r["排月朔日JDN"])): r for r in csv.DictReader(io.StringIO(out))}
    strata = {(r["历"], r["年"], r["月"]): int(r["推步朔JDN"]) for r in rows(ROOT / "data/calendar/main_series_month_strata.csv")}
    R = []
    for r in rows(ROOT / "data/calendar/main_series_reckoning_months.csv"):
        k = (r["历"], r["年"], r["月"])
        d = dump.get((r["历"], strata.get(k, -1)))
        if not d or not d["进朔限时"]:
            continue
        ev = re.findall(r"「([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])朔」([ABC])", r["注"])
        # 「未判」之证在注中不带等级字母，须一并取，否则只剩合推步之证；史书记 C，余为当时文字 B
        for seg in re.findall(r"未判：([^；]*)", r["注"]):
            for src, c in re.findall(r"([^「」]*)「([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])朔」(?![ABC])", seg):
                ev.append((c, "C" if re.search("[a-z]|《唐會要", src) else "B"))
        ev += [(r["推步朔"], g) for g in re.findall(r"([ABC])合推步", r["注"])]
        ev += [(r["张表朔"], g) for g in re.findall(r"([ABC])合张表", r["注"])]
        D, P = int(d["定朔所在日JDN"]), int(d["排月朔日JDN"])
        f, lim = float(d["定小余时"]), float(d["进朔限时"])
        side = {}
        for lv in ("B", "BC"):
            e = [x for x in ev if x[1] in lv and x[0] in (gz(D), gz(D + 1))]
            j, b = sum(x[0] == gz(D + 1) for x in e), sum(x[0] == gz(D) for x in e)
            side[lv] = 1 if j and not b else (0 if b and not j else None)
        # 推步过限而不进（有交等术文例外）者，定限模型亦不进
        R.append(dict(li=r["历"], y=r["年"], m=r["月"], f=f, lim=lim, adv=int(P == D + 1), exc=int(f >= lim and P == D),
                      sB=side["B"], sA=side["BC"], cls=r["分类"]))
    grid = [x / 40 for x in range(600, 960)]
    md = ["# 进朔定限假说检验（生成文件）", "",
          "由 `scripts/calendar_data/jinshuo_fixed_limit_check.py` 生成，勿手改。", "",
          "**问题**：正元历有两个月由墓志判为推步误——贞元十一年（795）十月定小余 20.84 时、术文进朔限 20.00 时，推步进朔而官历（路江志「甲子朔」）不进；"
          "贞元十二年（796）三月定小余 21.12 时、限 21.53 时，推步不进而官历（韩氏志、《洛阳新获墓志续编》一志「癸巳朔」）进朔。"
          "五纪、正元的进朔限借大衍步轨漏刻、随节气变，而大衍步轨清明、寒露两组疑讹。两月方向相反，单把术文限整体移动不能兼合；"
          "若官历实用不随节气的定限 L，取在 20.84—21.12 时之间则两月皆合。此检验看定限能否同时不坏其余有证之月。", "",
          "**方法**：逐月取推步定朔所在日 D、定小余（时）与术文进朔限（`dayan_months_dump`）；证据取主序列逐月表注列之「某朔」与「合推步／合张表」，"
          "朔为 D 者判官历不进、为 D+1 者判进（两向皆有者不计）。「未判」之反证一并计入。现行＝推步实际排月（含连大连小、有交、停进朔、史载例外表诸细则，不单是进朔限）；定限 L＝定小余 ≥ L 则进（推步因有交等术文例外不进者仍不进）。"
          "L 自 15 至 24 时每 0.025 时扫一遍，取相合最多者。", "",
          "## 诸历相合条数", "",
          "| 历 | 证据 | 有证月 | 现行（推步排月）合 | 定限最佳合 | 最佳 L（时） |", "|---|---|---|---|---|---|"]
    for li in LIS:
        for key, name in (("sB", "B 级"), ("sA", "B 级 + C 级史书")):
            X = [r for r in R if r["li"] == li and r[key] is not None]
            cur = sum(r["adv"] == r[key] for r in X)
            sc = [(sum((0 if r["exc"] else int(r["f"] >= L)) == r[key] for r in X), L) for L in grid]
            best = max(s for s, _ in sc)
            Ls = [L for s, L in sc if s == best]
            md.append(f"| {li} | {name} | {len(X)} | {cur} | {best} | {min(Ls):.3f}—{max(Ls):.3f} |")
    md += ["", "## 正元历临界附近有证之月（定小余 18.5—23.5 时）", "",
           "| 年 | 月 | 定小余（时） | 术文限（时） | 推步 | 证据 | 证据等级 | 术文例外 | 分类 |", "|---|---|---|---|---|---|---|---|---|"]
    for r in sorted((r for r in R if r["li"] == "正元历" and r["sA"] is not None and 18.5 <= r["f"] <= 23.5), key=lambda r: r["f"]):
        md.append(f"| {r['y']} | {r['m']} | {r['f']:.2f} | {r['lim']:.2f} | {'进' if r['adv'] else '不进'} | {'进' if r['sA'] else '不进'} | "
                  f"{'B' if r['sB'] is not None else 'C'} | {'是' if r['exc'] else ''} | {r['cls']} |")
    md += ["", "## 结论", "",
           "- 单一定限不能兼合正元历全部 B 级证据：793 年十月定小余 20.16 时进，795 年十月 20.84 时不进，两月术文限都约 20.0 时。"
           "若两志所书皆不误，只看定小余的限（定限或同季同值之限）不能同时相合；连大连小、有交等排月细则能否解释，未检验。",
           "- **「现行合」之数不能证明进朔限正确**：麟德、大衍的进朔限、停进朔年段与史载例外表，本是依这些当时文字与本纪定的，"
           "以同一批证据检验是循环；互异之月以外，朔不在定朔日或其次日之证、两向皆有之月也不计。"
           "大衍、宣明改用定限与现行相差无几，本表分不出进朔限是否随节气而变。",
           "- 795 年十月、796 年三月之异出于进朔限、排月细则、定小余还是志文书误，未定。两月仍按证据判推步误（②），推步不改。",
           "- 更正（2026-11-30）：本文初稿漏取「未判」之证，并据以谓诸历术文限全合、异必在定小余，皆不成立，已撤。", ""]
    (ROOT / "doc/calendar/jinshuo-fixed-limit-check.md").write_text("\n".join(md), encoding="utf-8")
    print("写 doc/calendar/jinshuo-fixed-limit-check.md", len(R))


if __name__ == "__main__":
    main()
