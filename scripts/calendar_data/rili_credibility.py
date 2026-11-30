"""主序列历日可信度：各历推步按所经检验之最高证据等级分档，由检验样本估推步不合率，汇成逐十年、逐朝代与全时段之可信度。

输入（只读，均为本项目生成物）：
- data/calendar/main_series_reckoning_months.csv（main_series_reckoning_eval 逐月表：分类、证据等级、注）
- data/calendar/tongwu_causes.csv（同误逐条成因，scripts/calendar_data/tongwu_causes.py）
- data/calendar/exceptions_raw_diffs.csv（史载例外表改正前的推步与现行不同之月，exceptions_raw_diffs.py）
- doc/calendar/hanjian-checks.md（汉简公文书逐条检验表，scripts/calendar_data/hanjian_shuo_check.py；B 级当时文字）
- doc/calendar/qinhan-shiwu-checks.md（汉初实物分段拟合：「区间未定」「段界未定」月数）

方法：
1. 检验等级：一部历的推步，取它所碰到的最高一级证据之检验——A 实物、B 当时文字（汉简、墓志碑刻等）、C 史书（本纪明书朔、纪日、后修），
   该级检验月数不足 20 者往下取；三级合计仍不足 20 者为「检验稀少」，不估计。不合率则合并各级证据之检验样本（分子分母同源），等级只作标示。汉初颛顼历的实物是拟合合朔改正 δ 所用，
   不是独立检验，记「实物定参」，区间上界取实物仍定不下来之月（区间未定 + 段界未定）占比。
2. 推步可能不合之月：只计成因指向推步或实历之月（当时文字含汉简与墓志等）——
   - 史书（C 级）：同误之月，除去有「据」之史文讹误或纪日抽取误者、平朔时代食日书朔者；余下之中，明书朔、当时文字差一二日者，
     或纪日所需月界移动一二日者，计为推步可能不合（成因不论改历之年、代推还是无从判断；差三日以上而无「据」者是系月、系年、干支之讹，推步不能差这么多，不计）。
     ②（证据证推步误）之月亦计。
   - 史载例外：历日已依证据改正之月，检验样本按改正前的推步计（有证、① 之月而改正前推步不同者计不合），否则改正即自证，外推偏乐观；
     历日之「证实」不受影响。互异取错率同此：改正前推步 ≠ 张表而证据合张表者计取错，改正前推步 = 张表者不是互异样本。
   - 汉简（B 级）：同误之月中判「合前后月（月名、年号抄误或闰位异）」或「待核」者计；差十日以上判抄误、释读误者不计；
     合前后月之简检闰位异：简朔合推步前（后）一月，若是实历与推步闰位不同，则自推步前（后）一闰月至该月，实历月名整段比推步
     大（小）一月；这一段中有他简或史书合推步月名之月，闰位异不能成立，判月名、年号之讹，不计。
   - 实物（A 级）：不合即计。
3. 不合率 p = 可能不合月数 / 检验月数（逐历表另列 Wilson 95%）。所计之月仍可能是史书之误，故偏高。
   外推用经验贝叶斯：诸历不合率先验 Beta(a, b) 按矩估计，各历后验 Beta(a+k, b+n−k)，检验月少之历向总不合率收缩。
4. 距界分层（data/calendar/main_series_month_strata.csv，month_strata.py）：推步与官历差一日只能发生在朔日时刻贴近日界（及进朔限）之月。
   日界类不合按层估率——远界诸历合并一率（Jeffreys），临界按历经验贝叶斯；闰位类不合（汉简合前后月）按历另估一率，加于分层之月；
   颛顼、太初元年、戊寅平朔不分层。无证之月逐月按所在之层取率。不分层（各历一率平摊）之结果另列对照。
5. 无证之月的估计错月 = 逐月率之和；检验稀少之历借全部已检验月份的总不合率估计，单列。两家互异无据之月，按互异而有证之月中
   主序列所取一家错者之比估计。点估计取后验均值，合计之 95% 区间按各历后验独立抽样求得；各项上界相加另列为最保守之界。

输出：doc/calendar/rili-credibility.md（方法、总账、逐朝代、逐历、待核月清单）、data/calendar/rili_credibility_decades.csv（逐十年）。

用法（仓库根）：python3 scripts/calendar_data/rili_credibility.py
"""
from __future__ import annotations

import csv
import math
import random
import re
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MONTHS = ROOT / "data/calendar/main_series_reckoning_months.csv"
TONGWU = ROOT / "data/calendar/tongwu_causes.csv"
STRATA = ROOT / "data/calendar/main_series_month_strata.csv"
RAWDIFF = ROOT / "data/calendar/exceptions_raw_diffs.csv"
HANJIAN = ROOT / "doc/calendar/hanjian-checks.md"
QINHAN = ROOT / "doc/calendar/qinhan-shiwu-checks.md"
OUT_MD = ROOT / "doc/calendar/rili-credibility.md"
OUT_CSV = ROOT / "data/calendar/rili_credibility_decades.csv"
MIN_N = 20
GZ60 = ["甲乙丙丁戊己庚辛壬癸"[i % 10] + "子丑寅卯辰巳午未申酉戌亥"[i % 12] for i in range(60)]
MC_N = 20000
ERAS = [(-221, -104, "秦—汉初"), (-104, 220, "两汉"), (220, 589, "魏晋南北朝"), (589, 960, "隋唐五代"), (960, 1279, "宋"),
        (1279, 1368, "元"), (1368, 1644, "明"), (1644, 1912, "清")]
TIER_NAME = {"A": "实物检验", "fit": "实物定参", "B": "当时文字检验", "C": "史书检验", "few": "检验稀少"}


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (c - h) / d), min(1.0, (c + h) / d)


def dicts(path: Path):
    return list(csv.DictReader(l for l in open(path, encoding="utf-8") if not l.startswith("#")))


def tongwu_residual():
    """同误之月中推步可能不合者：{(历,年,月): 说明}。"""
    by = defaultdict(list)
    for r in dicts(TONGWU):
        by[(r["历"], r["年"], r["月"])].append(r)
    out = {}
    for k, v in by.items():
        if any(r["强度"] == "据" and r["成因"] in ("史文讹误", "纪日抽取误") for r in v):
            continue
        if any("食日书朔" in r["细目"] for r in v):
            continue
        # 推步（或当时实历）能差的只是朔日一二日：明书朔、当时文字差一二日者，纪日所需月界移动一二日者。
        # 差三日以上（含差约一月而非邻月之朔）是系月、系年、干支之讹，推步不能差这么多，不计。
        def shift_ok(r):
            if r["证据类"] in ("明书朔", "当时文字", "实录书朔") and re.fullmatch(r"[+-]?\d+", r["差日"]):
                return abs(int(r["差日"])) <= 2
            return r["证据类"] == "纪日" and r["细目"].startswith("距月界")
        small = [r for r in v if shift_ok(r)]
        if small:
            r0 = small[0]
            out[k] = f"{r0['证据原文'][:16]}（差 {r0['差日']} 日；{r0['成因']}：{r0['细目'][:24]}）"
    return out


def eb_prior(kn):
    """诸历 (k, n) 之 Beta 先验矩估计：均值取总不合率，历间真方差 = 加权样本方差 − 平均抽样方差；不足以估者取等效样本 50。"""
    K, N = sum(k for k, _ in kn), sum(n for _, n in kn)
    m = (K + 0.5) / (N + 1)
    w = [n / N for _, n in kn]
    var_obs = sum(wi * (k / n - m) ** 2 for wi, (k, n) in zip(w, kn))
    var_samp = sum(wi * m * (1 - m) / n for wi, (_, n) in zip(w, kn))
    v = var_obs - var_samp
    s = m * (1 - m) / v - 1 if v > 0 else 50.0
    s = max(s, 2.0)
    return m * s, (1 - m) * s


def hanjian_months():
    """汉简逐条表按（公元年, 简文日期）归月：{(年, 日期): [分类…]}。"""
    hj = defaultdict(list)
    for line in open(HANJIAN, encoding="utf-8"):
        c = [x.strip() for x in line.split("|")]
        if len(c) < 13:
            continue
        m = re.fullmatch(r"(前 ?)?(\d+)", c[4])
        if not m:
            continue
        y = -int(m.group(2)) + 1 if m.group(1) else int(m.group(2))
        hj[(y, c[3])].append((c[11], c[12][:20], c[5]))
    return hj


MONTH_N = {"正": 1, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10, "十一": 11, "十二": 12}


def month_no(lab: str):
    """简文日期之月序（闰月记作 x.5）：「建昭3年五月」→ 5；「鸿嘉3年閏九月」→ 9.5；不明者 None。"""
    m = re.search(r"年(閏|闰)?(十[一二]?|[正一二三四五六七八九])月$", lab)
    if not m:
        return None
    return MONTH_N[m.group(2)] + (0.5 if m.group(1) else 0)


def month_key(y: int, lab: str):
    """简文日期 → 逐月表之（年, 月）键：「鸿嘉3年閏九月」→ (y, "闰9")。"""
    n = month_no(lab)
    if n is None:
        return None
    return (y, ("闰" if n % 1 else "") + str(int(n)))


def leap_refuted(seq, idx, conf, key, gz, bare_leap=False) -> bool:
    """合前后月之简能否排除闰位异：设实历只是把推步某一闰月（位置 b）移到 a（a 不越过推步相邻之闰），
    a、b 之间各月实历月名与推步错一月。穷举 (a, b)：若无一种使简文之月（年、月名）落在简朔所合之推步月上、
    且错开的一段中没有合推步月名之有证月，则闰位异不成立，判月名、年号之讹。简文只书「閏月」不书月数者，同年任一闰月皆合。"""
    i = idx.get(key)
    if i is None:
        return False
    leaps = [j for j in range(max(0, i - 40), min(len(seq), i + 41)) if seq[j][1].startswith("闰")]
    targets = [j for j in (i - 2, i - 1, i + 1, i + 2) if 0 <= j < len(seq) and seq[j][2] == gz]
    if not targets:
        return False
    for b in leaps:
        lo = max([j for j in leaps if j < b], default=b - 40)
        hi = min([j for j in leaps if j > b], default=b + 40)
        for a_ in range(lo + 1, hi):
            if a_ == b:
                continue
            def actual(q):
                if a_ < b and a_ <= q <= b:
                    return (seq[a_ - 1][0], "闰" + seq[a_ - 1][1].lstrip("闰")) if q == a_ else seq[q - 1][:2]
                if b < a_ and b <= q <= a_:
                    return (seq[a_ - 1][0], "闰" + seq[a_][1].lstrip("闰")) if q == a_ else seq[q + 1][:2]
                return seq[q][:2]
            if not any(actual(p) == key or (bare_leap and actual(p)[0] == key[0] and actual(p)[1].startswith("闰")) for p in targets):
                continue
            span = range(min(a_, b), max(a_, b) + 1)
            if not any(seq[q][:2] in conf for q in span):
                return False
    return True


def hanjian_li(y: int) -> str:
    return "太初历（太初元年，五月改历）" if y == -103 else ("太初历（三统历）" if y <= 84 else "四分历")


def qinhan_undetermined() -> tuple[int, int]:
    t = QINHAN.read_text(encoding="utf-8")
    m = re.search(r"合计 (\d+) 月：.*?区间未定 (\d+)，段界未定 (\d+)", t)
    return int(m.group(2)) + int(m.group(3)), int(m.group(1))


def main():
    rows = dicts(MONTHS)
    # 逐月距界分层（month_strata.py）：临界 / 远界 / 不分
    layer = {(r["历"], r["年"], r["月"]): r["层"] for r in dicts(STRATA)}
    resid = tongwu_residual()
    rawd = {(r["历"], r["年"], r["月"]): r for r in dicts(RAWDIFF)}
    nraw = 0
    seg = OrderedDict()
    for r in rows:
        li, y = r["历"], int(r["年"])
        s = seg.setdefault(li, dict(y0=y, y1=y, months=0, ev={"A": [0, 0], "B": [0, 0], "C": [0, 0]}, res=[],
                                    sv={G_: dict(n=Counter(), kd=Counter(), kl=0) for G_ in "ABC"}, all=Counter()))
        s["all"][layer.get((li, r["年"], r["月"]), "不分")] += 1
        s["y0"], s["y1"], s["months"] = min(s["y0"], y), max(s["y1"], y), s["months"] + 1
        f, g = r["分类"], r["证据等级"][:1]
        G = g if g in ("A", "B") else ("C" if g in ("C", "D", "E") else None)
        if not G:
            continue
        L_ = layer.get((li, r["年"], r["月"]), "不分")
        if f == "有证" or f.startswith("①"):
            s["ev"][G][0] += 1
            s["sv"][G]["n"][L_] += 1
            if (li, r["年"], r["月"]) in rawd:
                s["ev"][G][1] += 1
                s["sv"][G]["kd"][L_] += 1
                nraw += 1
        elif f == "同误" or f.startswith("②"):
            s["ev"][G][0] += 1
            s["sv"][G]["n"][L_] += 1
            k = (li, r["年"], r["月"])
            if f.startswith("②") or k in resid:
                s["ev"][G][1] += 1
                s["sv"][G]["kd"][L_] += 1
                s["res"].append((f"{r['年']}年{r['月']}月", G, resid.get(k, "证据证推步误")))
    hj_conf = 0
    hjm = hanjian_months()
    # 合前后月之简检闰位异：推步逐月序列与有证之月（汉简合两家者、逐月表有证者）
    seq = [(int(r["年"]), r["月"], r["推步朔"]) for r in rows if -110 <= int(r["年"]) <= 240]
    idx = {(y, m): i for i, (y, m, _) in enumerate(seq)}
    conf = {(int(r["年"]), r["月"]) for r in rows if r["分类"] == "有证" and -110 <= int(r["年"]) <= 240}
    for (y, lab), cls in hjm.items():
        if any(c[0] == "有证" for c in cls) and month_key(y, lab):
            conf.add(month_key(y, lab))
    hj_leap = []
    for (y, lab), cls in hjm.items():
        if not -104 <= y <= 236:
            continue
        li = hanjian_li(y)
        if li not in seg:
            continue
        e = seg[li]["ev"]["B"]
        mk = month_key(y, lab)
        L_ = layer.get((li, str(mk[0]), mk[1]), "不分") if mk else "不分"
        sv = seg[li]["sv"]["B"]
        if any(c[0] == "有证" for c in cls):
            e[0] += 1
            sv["n"][L_] += 1
            seg[li]["hjn"] = seg[li].get("hjn", 0) + 1
            hj_conf += 1
            continue
        n0 = e[0]
        bad = [c for c in cls if "合前后月" in c[0] or "待核" in c[0]]
        # 判语按月给，同月他简逐简按各自之朔重算差日：差三日以上而不足一月者是该简抄误、释读误，不计
        i0 = idx.get(month_key(y, lab))
        if i0 is not None:
            bad = [c for c in bad if c[2] not in GZ60 or (lambda d: d <= 2 or d in (29, 30))(abs((GZ60.index(c[2]) - GZ60.index(seq[i0][2]) + 30) % 60 - 30))]
        live = [c for c in bad if not ("合前后月" in c[0] and leap_refuted(seq, idx, conf, month_key(y, lab), c[2], "閏月" in c[1] or "闰月" in c[1]))]
        if bad and not live:
            e[0] += 1  # 闰位异不成立：月名、年号之讹
            hj_leap.append(f"{y}年{lab}")
        elif live:
            e[0] += 1
            e[1] += 1
            if "合前后月" in live[0][0]:
                sv["kl"] += 1  # 闰位类：不随日界
            else:
                sv["kd"][L_] += 1
            seg[li]["res"].append((f"{y}年{lab}", "B", live[0][0][:30]))
        elif any(c[0].startswith("同误") for c in cls):
            e[0] += 1
        sv["n"][L_] += e[0] - n0
        seg[li]["hjn"] = seg[li].get("hjn", 0) + (e[0] - n0)
    und, qn = qinhan_undetermined()
    for li, s in seg.items():
        if li.startswith("颛顼"):
            s.update(tier="fit", n=s["ev"]["A"][0], k=0, p=0.0, lo=0.0, hi=und / qn)
            continue
        for G in "ABC":
            if s["ev"][G][0] >= MIN_N:
                n, k = s["ev"][G]
                s.update(tier=G, n=n, k=k)
                break
        else:
            n = sum(v[0] for v in s["ev"].values())
            k = sum(v[1] for v in s["ev"].values())
            s.update(tier="few", n=n, k=k)
        s["p"] = s["k"] / s["n"] if s["n"] else 0.0
        s["lo"], s["hi"] = wilson(s["k"], s["n"])
        # 检验样本合并各级证据（等级只标该历所及最高一级）：只取最高一级则别级所见之不合（尤其史载例外月）漏计；
        # 只把别级之不合加入而不加其检验月数，则分子分母不同源、偏高
        if s["tier"] in ("A", "B", "C"):
            s["n"] = sum(v[0] for v in s["ev"].values())
            s["k"] = sum(v[1] for v in s["ev"].values())
            s["p"] = s["k"] / s["n"]
            s["lo"], s["hi"] = wilson(s["k"], s["n"])
        st = dict(n=Counter(), kd=Counter(), kl=0)
        for G_ in "ABC":
            st["n"].update(s["sv"][G_]["n"])
            st["kd"].update(s["sv"][G_]["kd"])
            st["kl"] += s["sv"][G_]["kl"]
        s["st"] = st
    tested = [s for s in seg.values() if s["tier"] not in ("few", "fit")]
    pool_k, pool_n = sum(s["k"] for s in tested), sum(s["n"] for s in tested)
    pool_p, (pool_lo, pool_hi) = pool_k / pool_n, wilson(pool_k, pool_n)

    # 总账：证实、查明、存疑、无证
    led = Counter()
    exp = dict(p=0.0, lo=0.0, hi=0.0)
    few = dict(n=0)
    wz = Counter()
    wzL = Counter()  # (历, 层) → 无证月数（含检验稀少之历）
    # 两家互异而有证之月：主序列所取（逐历缺省皆取推步）对者为①、错者为②，以其比例估无证之互异月取错之率
    hd = Counter(r["分类"][0] for r in rows if r["分类"][:1] in "①②")
    hd_k, hd_n = hd["②"], hd["①"] + hd["②"]
    # 史载例外改正前：① 而改正前推步 = 张表者不是互异；有证（证据合张表）而改正前推步 ≠ 张表者是取错
    raw_out = sum(1 for d in rawd.values() if d["分类"].startswith("①") and d["改正前推步朔"] == d["张表朔"])
    raw_in = sum(1 for d in rawd.values() if d["分类"] == "有证" and d["改正前推步朔"] != d["张表朔"])
    hd_k, hd_n = hd_k + raw_in, hd_n - raw_out + raw_in
    hd_p, (hd_lo, hd_hi) = (hd_k / hd_n if hd_n else 0.5), wilson(hd_k, hd_n)
    for r in rows:
        f, k, s = r["分类"], (r["历"], r["年"], r["月"]), seg[r["历"]]
        if f == "有证" or f.startswith("①"):
            led["证实"] += 1
        elif f.startswith("②"):
            led["证实"] += 1
        elif f == "同误":
            led["存疑·同误待核" if k in resid else "查明·证据之误"] += 1
        elif f.startswith("③"):
            led["存疑·两家互异无据"] += 1
        else:
            led["无证"] += 1
            wzL[(r["历"], layer.get(k, "不分"))] += 1
            if s["tier"] == "few":
                few["n"] += 1
            else:
                exp["p"] += s["p"]
                exp["lo"] += s["lo"]
                exp["hi"] += s["hi"]
                wz[r["历"]] += 1
    total = len(rows)

    eb_a, eb_b = eb_prior([(seg[li]["k"], seg[li]["n"]) for li in seg if seg[li]["tier"] not in ("few", "fit") and seg[li]["n"]])
    post = {li: (eb_a + sg["k"], eb_b + sg["n"] - sg["k"]) for li, sg in seg.items()}
    # 各历后验均值与 95% 区间（抽样）：逐十年、逐朝代之估计皆用之（汉初实物定参取 0 至上界均匀）
    rq = random.Random(1128)
    for li, sg in seg.items():
        if sg["tier"] == "fit":
            sg["pm"], sg["qlo"], sg["qhi"] = sg["hi"] / 2, sg["hi"] * 0.025, sg["hi"] * 0.975
            continue
        xs = sorted(rq.betavariate(*post[li]) for _ in range(4000))
        sg["pm"], sg["qlo"], sg["qhi"] = post[li][0] / sum(post[li]), xs[100], xs[3900]
    # 分层：远界之月推步与官历差一日在物理上不可能（与所复原之术细节无关），诸历合并估一率（Jeffreys）；
    # 临界之月按历经验贝叶斯；闰位类不合（汉简合前后月）不随日界，按历另估一率，加于分层之月；不分层之月仍用上面不分层之后验
    tli = [li for li, sg in seg.items() if sg["tier"] not in ("few", "fit")]
    Kf = sum(seg[li]["st"]["kd"]["远界"] for li in tli)
    Nf = sum(seg[li]["st"]["n"]["远界"] for li in tli)
    far = (Kf + 0.5, Nf - Kf + 0.5)
    ca, cb = eb_prior([(seg[li]["st"]["kd"]["临界"], seg[li]["st"]["n"]["临界"]) for li in tli if seg[li]["st"]["n"]["临界"]])
    # 闰位类只在汉简检验中测得（史书、墓志差一月之条一律判系月之讹，测不出闰位异），只施于检验含汉简之历
    hjli = {hanjian_li(y) for (y, _lab) in hjm}
    lli = [li for li in tli if li in hjli]
    # 闰位类之分母为汉简检验月数（只有汉简测得出闰位异）
    la, lb = eb_prior([(seg[li]["sv"]["B"]["kl"], seg[li]["hjn"]) for li in lli if seg[li].get("hjn")])
    for li, sg in seg.items():
        if sg["tier"] == "fit":
            continue
        st = sg["st"]
        nc, kc, N_ = st["n"]["临界"], st["kd"]["临界"], sum(st["n"].values())
        sg["pc"] = (ca + kc, cb + nc - kc)
        kl_, hn = sg["sv"]["B"]["kl"], sg.get("hjn", 0)
        sg["pl"] = (la + kl_, lb + hn - kl_) if li in hjli else None
    bm = lambda ab: ab[0] / (ab[0] + ab[1])
    rq2 = random.Random(1129)
    qs = lambda ab: (lambda xs: (xs[100], xs[3900]))(sorted(rq2.betavariate(*ab) for _ in range(4000)))
    far_q = qs(far)

    def month_rate(li, L_):
        """无证之月推步不合率之后验均值与 95% 分位（近似）、Wilson 上界（最保守）。"""
        sg = seg[li]
        if sg["tier"] == "fit":
            return sg["pm"], sg["qlo"], sg["qhi"], sg["hi"]
        if L_ == "不分":
            return sg["pm"], sg["qlo"], sg["qhi"], sg["hi"]
        st = sg["st"]
        if "_lq" not in sg:
            sg["_lq"] = qs(sg["pl"]) if sg["pl"] else (0.0, 0.0)
        lq = sg["_lq"]
        lm = bm(sg["pl"]) if sg["pl"] else 0.0
        if L_ == "远界":
            m, (a_, b_), w = bm(far), far_q, wilson(Kf, Nf)[1]
        else:
            if "_cq" not in sg:
                sg["_cq"] = qs(sg["pc"])
            cq = sg["_cq"]
            m, (a_, b_) = bm(sg["pc"]), cq
            n_ = st["n"]["临界"]
            w = wilson(st["kd"]["临界"], n_)[1] if n_ >= MIN_N else sg["hi"]
        N_ = sum(st["n"].values())
        hn = sg.get("hjn", 0)
        return m + lm, a_ + lq[0], b_ + lq[1], w + (wilson(sg["sv"]["B"]["kl"], hn)[1] if (hn and sg["pl"]) else 0.0)

    # 逐十年
    bins = OrderedDict()
    for r in rows:
        y = int(r["年"])
        s = seg[r["历"]]
        b = bins.setdefault((y // 10) * 10, dict(n=0, tier=Counter(), t=0, e=0.0, lo=0.0, hi=0.0, li=Counter()))
        b["n"] += 1
        b["tier"][s["tier"]] += 1
        b["li"][r["历"]] += 1
        if s["tier"] != "few":
            m_, lo_, hi_, _ = month_rate(r["历"], layer.get((r["历"], r["年"], r["月"]), "不分"))
            b["t"] += 1
            b["e"] += m_
            b["lo"] += lo_
            b["hi"] += hi_
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as fh:
        fh.write("# 主序列逐十年历日可信度（scripts/calendar_data/rili_credibility.py 生成，勿手改）。估计不合为推步可能不合月数之后验均值（经验贝叶斯），上下限为各历后验 95% 分位之和（逐十年之界偏宽）。\n")
        w = csv.writer(fh)
        w.writerow(["十年起", "月数", "实物检验", "实物定参", "当时文字检验", "史书检验", "检验稀少", "已估计月数", "估计不合", "估计不合下限", "估计不合上限", "所行之历"])
        for d, b in bins.items():
            w.writerow([d, b["n"], *(b["tier"].get(t, 0) for t in ("A", "fit", "B", "C", "few")), b["t"], f"{b['e']:.2f}", f"{b['lo']:.2f}", f"{b['hi']:.2f}",
                        "、".join(k for k, _ in b["li"].most_common())])

    pct = lambda x: f"{x * 100:.1f}%"
    L = ["# 主序列历日可信度", "",
         "> 由 `scripts/calendar_data/rili_credibility.py` 生成，勿手改。逐十年数据 `data/calendar/rili_credibility_decades.csv`。", "",
         "## 一、问题与方法", "",
         "主序列（前 221—1911 年）每个月的历日，可信到什么程度？有证据之月看证据；无证据之月只有推步，可信程度取决于这部历的推步经得起多少检验。"
         "本页按资料可靠性排序（实物 > 当时文字 > 史书 > 推步）标出各历推步所碰到的最高一级证据，合并各级证据的检验样本估不合率，再外推到同一部历的无证之月。", "",
         "- **检验等级**：A 实物（整年、单月实物历日）→ B 当时文字（汉简公文书，见 [hanjian-checks.md](hanjian-checks.md)；墓志、碑等，`data/calendar/dangshi_wenzi_shuo.csv`）→ C 史书（本纪明书朔、纪日、后修，见 [benji-checks.md](benji-checks.md)），"
         f"该级检验不足 {MIN_N} 月者往下取，三级合计仍不足者为「检验稀少」。汉初颛顼历的实物是拟合合朔改正 δ 所用（[qin-han-calendar-evaluation.md](qin-han-calendar-evaluation.md)），不是独立检验，记「实物定参」。",
         "- **推步可能不合**：证据与推步不合之月，先按 [tongwu-causes.md](tongwu-causes.md) 逐条查成因。有「据」之史文讹误（校勘记、已考讹误、判语、同书相邻朔距不可能）、纪日抽取误、平朔时代食日书朔，都是证据之误，不计；"
         "余下之中，明书朔、当时文字与推步差一二日者（进朔、退朔、以晦为朔之类），或纪日所需月界移动一二日者，计为推步可能不合，成因不论改历之年、代推之段还是无从判断。差三日以上而无「据」者是系月、系年、干支之讹，推步不能差这么多，不计。汉简之条，判「合前后月」「待核」者计，差十日以上判抄误者不计（判语按月给，同月诸简逐简按各自之朔重算，差三日以上而不足一月者亦不计）；合前后月之简检闰位异：简朔合推步前（后）一月，若是实历闰位不同，自推步前（后）一闰月至该月实历月名整段错一月；这一段中有他简或史书合推步月名之月者，闰位异不成立，是月名、年号之讹，亦不计（" + ("、".join(hj_leap) or "今无") + "）。",
         "- **样本合并**：不合率 = 各级证据所检月中不合之数 / 各级证据所检之月数，不只取最高一级；等级栏只标该历所及最高一级证据。",
         f"- **史载例外**：{len(rawd)} 月历日曾依证据改正（`exceptions_raw_diffs.csv`），其中有证 {nraw} 月，检验时按改正前的推步计不合；"
         f"互异取错率同此（改正前推步与张表不同而证据合张表者 {raw_in} 月计取错，改正前推步与张表相同者 {raw_out} 月不计）。",
         "- **不合率**：可能不合月数 / 检验月数，区间 Wilson 95%。所计之月仍可能是史书之误，故偏高。外推时用经验贝叶斯：诸历不合率之先验按矩估计，检验月少之历向总不合率收缩，免得 0/30 之历当作 0、或按 Wilson 上界当作 10%。",
         "- **外推**：无证之月按距界分层外推（见「距界分层」），逐月按所在之层取率；不分层（各历一率平摊）之结果另列对照。外推的前提是同一层中有证之月与无证之月同质（有证之月多是本纪记了事的月份），此前提未经检验。", "",
         "## 二、总账", "",
         "| 类别 | 月数 | 占比 | 说明 |", "|---|---|---|---|",
         f"| 证实 | {led['证实']} | {pct(led['证实'] / total)} | 实物、史书明书或两条以上纪日合所取历日（汉简另有 {hj_conf} 月证实，未并入主序列逐月表） |",
         f"| 查明·证据之误 | {led['查明·证据之误']} | {pct(led['查明·证据之误'] / total)} | 同误之月，成因已查明是史文讹误等，推步不受影响 |",
         f"| 存疑·同误待核 | {led['存疑·同误待核']} | {pct(led['存疑·同误待核'] / total)} | 同误之月，成因指向推步或行用之历（见第五节） |",
         f"| 存疑·两家互异无据 | {led['存疑·两家互异无据']} | {pct(led['存疑·两家互异无据'] / total)} | 推步与张表不同而无证据可判；主序列按缺省取法取一家 |",
         f"| 无证 | {led['无证']} | {pct(led['无证'] / total)} | 只有推步 |",
         f"| 合计 | {total} | 100% | |", "",
         "@EXPLINE@", ""]
    # 不分层之对照（旧法：各历一率平摊于无证之月）
    flat_pt = led["存疑·同误待核"] + few["n"] * eb_a / (eb_a + eb_b) + led["存疑·两家互异无据"] * (hd_k + 0.5) / (hd_n + 1)
    for li, m in wz.items():
        sg = seg[li]
        flat_pt += m * (sg["hi"] / 2 if sg["tier"] == "fit" else post[li][0] / sum(post[li]))
    # 分层：无证之月逐月按所在之层取率（检验稀少之历用本历后验，向先验收缩）
    exp = dict(p=0.0, lo=0.0, hi=0.0)
    few_e = 0.0
    for (li, L_), m in wzL.items():
        mr = month_rate(li, L_)
        if seg[li]["tier"] == "few":
            few_e += m * mr[0]
            continue
        exp["p"] += m * mr[0]
        exp["lo"] += m * mr[1]
        exp["hi"] += m * mr[3]
    few_hi = sum(m * month_rate(li, L_)[3] for (li, L_), m in wzL.items() if seg[li]["tier"] == "few")
    hi = exp["hi"] + few_hi + led["存疑·两家互异无据"] * hd_hi + led["存疑·同误待核"]
    # 合计：经验贝叶斯后验均值；95% 区间按后验独立抽样（远界合并率每次抽一值，临界、闰位类、不分层按历各抽；汉初实物定参取 0 至上界均匀；
    # 互异无据之月取 Beta(½+②, ½+①)），同误待核全计；种子固定，结果可复现。各项 Wilson 上界相加另列为最保守之界。
    pt = led["存疑·同误待核"] + exp["p"] + few_e + led["存疑·两家互异无据"] * (hd_k + 0.5) / (hd_n + 1)
    rnd = random.Random(20261128)
    draws = []
    for _ in range(MC_N):
        t = led["存疑·同误待核"]
        fx = rnd.betavariate(*far)
        cache = {}
        for (li, L_), m in wzL.items():
            sg = seg[li]
            if li not in cache:
                cache[li] = (rnd.uniform(0, sg["hi"]),) * 3 if sg["tier"] == "fit" else (
                    rnd.betavariate(*post[li]), rnd.betavariate(*sg["pc"]), rnd.betavariate(*sg["pl"]) if sg["pl"] else 0.0)
            fl, cr, lp = cache[li]
            if sg["tier"] == "fit" or L_ == "不分":
                t += m * fl
            else:
                t += m * ((fx if L_ == "远界" else cr) + lp)
        t += led["存疑·两家互异无据"] * rnd.betavariate(hd_k + 0.5, hd_n - hd_k + 0.5)
        draws.append(t)
    draws.sort()
    q_lo, q_hi = draws[int(0.025 * MC_N)], draws[int(0.975 * MC_N)]
    # 分层验证：已检验之月中临界、远界之月数与不合数（日界类），见第三节之二
    tot_n, tot_k = Counter(), Counter()
    for li in tli:
        tot_n.update(seg[li]["st"]["n"])
        tot_k.update(seg[li]["st"]["kd"])
    kl_all = sum(seg[li]["st"]["kl"] for li in tli)
    expline = (f"无证之月按距界分层外推（方法见下）：所属之历已检验者估计错 **{exp['p']:.0f}** 月（各层 2.5% 分位之和 {exp['lo']:.0f}，Wilson 上界之和 {exp['hi']:.0f}）；"
               f"检验稀少之历 {few['n']} 月，按本历后验（向诸历先验收缩）估计约 {few_e:.0f} 月。不分层（各历一率平摊于无证之月）时合计估计错 {flat_pt:.0f} 月，可信率 {pct(1 - flat_pt / total)}，留作对照。"
               f"两家互异无据之月：互异而有证之 {hd_n} 月中主序列所取（推步）错者 {hd_k} 月，取错率 {pct(hd_p)}（{pct(hd_lo)}—{pct(hd_hi)}），计 {led['存疑·两家互异无据'] * hd_p:.0f} 月（上界 {led['存疑·两家互异无据'] * hd_hi:.0f}）；同误待核之月全计 {led['存疑·同误待核']} 月。")
    L = [expline if x == "@EXPLINE@" else x for x in L]
    L += ["### 距界分层", "",
          "推步与官历差一日，只能发生在朔日所依之时刻贴近日界之月：平朔历看推步平朔时刻，定朔历看实际合朔（诸历定朔与实际合朔相差不过一二时，"
          "定朔之日由合朔时刻定，与所复原之术细节无关）。逐月分层见 `data/calendar/main_series_month_strata.csv`（`scripts/calendar_data/month_strata.py`）："
          "时刻距子夜不足 3 时，或唐至宋（666—1279）落在进朔带 15—21 时，为**临界**；余为**远界**；颛顼、太初元年、戊寅平朔不分层。阈值事先定，不按结果调。"
          "闰位类之不合（汉简合前后月）不随日界，按历另估一率，加于该历分层之月；史书、墓志等差一月之条一律判系月之讹，测不出闰位异，故闰位类只施于检验含汉简之历（"
          + "、".join(lli) + "），他历不计（不分层估计亦同）。最保守界中，临界层检验不足 " + str(MIN_N) + " 月之历用该历整体之 Wilson 上界。", "",
          "| 层 | 已检验月 | 日界类不合 | 不合率 | 无证月 |", "|---|---|---|---|---|",
          f"| 临界 | {tot_n['临界']} | {tot_k['临界']} | {pct(tot_k['临界'] / tot_n['临界']) if tot_n['临界'] else '—'} | {sum(m for (li, L_), m in wzL.items() if L_ == '临界')} |",
          f"| 远界 | {tot_n['远界']} | {tot_k['远界']} | {pct(tot_k['远界'] / tot_n['远界']) if tot_n['远界'] else '—'} | {sum(m for (li, L_), m in wzL.items() if L_ == '远界')} |",
          f"| 不分 | {tot_n['不分']} | {tot_k['不分']} | {pct(tot_k['不分'] / tot_n['不分']) if tot_n['不分'] else '—'} | {sum(m for (li, L_), m in wzL.items() if L_ == '不分')} |", "",
          f"闰位类不合 {kl_all} 月（另计）。远界诸历合并：后验 Beta({far[0]:.1f}, {far[1]:.1f})，均值 {pct(bm(far))}；临界按历经验贝叶斯，先验 Beta({ca:.2f}, {cb:.1f})，均值 {pct(ca / (ca + cb))}；"
          f"闰位类先验 Beta({la:.2f}, {lb:.1f})。", ""]
    L += [f"诸历不合率先验（经验贝叶斯，矩估计）Beta({eb_a:.2f}, {eb_b:.1f})，均值 {pct(eb_a / (eb_a + eb_b))}。合计估计错 **{pt:.0f}** 月（后验均值），历日可信率点估计 **{pct(1 - pt / total)}**；按后验独立抽样（{MC_N} 次），错月 95% 区间 {q_lo:.0f}—{q_hi:.0f}，"
          f"可信率 95% 区间 **{pct(1 - q_hi / total)}—{pct(1 - q_lo / total)}**。各项都取上界相加（诸历同时最坏）为最保守之界，可信率 {pct(1 - hi / total)}。", "",
          "## 三、逐朝代", "", "| 时段 | 月数 | 检验等级构成 | 估计不合率（后验均值） | 95% 区间（各历分位之和，偏宽） |", "|---|---|---|---|---|"]
    for a, b_, n in ERAS:
        bs = [b for d, b in bins.items() if a <= d < b_]
        N = sum(b["n"] for b in bs)
        T = sum(b["t"] for b in bs)
        tc = Counter()
        for b in bs:
            tc.update(b["tier"])
        comp = "、".join(f"{TIER_NAME[t]} {tc[t] * 100 // N}%" for t in ("A", "fit", "B", "C", "few") if tc[t])
        e, lo, hi_ = (sum(b[x] for b in bs) for x in ("e", "lo", "hi"))
        L.append(f"| {n} | {N} | {comp} | {pct(e / T) if T else '—'} | {pct(lo / T) + '—' + pct(hi_ / T) if T else '—'} |")
    L += ["", "## 四、逐历", "",
          "| 历 | 行用 | 月数 | 检验等级 | 实物检验/不合 | 当时文字检验/不合 | 史书检验/不合 | 不合率 | 95% 区间 |", "|---|---|---|---|---|---|---|---|---|"]
    for li, s in seg.items():
        ev = s["ev"]
        est = "—" if s["tier"] == "few" else pct(s["p"])
        ci = "—" if s["tier"] == "few" else f"{pct(s['lo'])}—{pct(s['hi'])}"
        L.append(f"| {li} | {s['y0']}—{s['y1']} | {s['months']} | {TIER_NAME[s['tier']]} | {ev['A'][0]}/{ev['A'][1]} | {ev['B'][0]}/{ev['B'][1]} | {ev['C'][0]}/{ev['C'][1]} | {est} | {ci} |")
    L += ["", "## 五、推步可能不合之月（待核清单）", "",
          "这些月份是推步本身最值得再查的地方：补证据（墓志、出土历日、他书）可以把它们转为证实或查明。", "",
          "| 历 | 月 | 等级 | 证据与成因 |", "|---|---|---|---|"]
    for li, s in seg.items():
        for lab, g, why in s["res"]:
            L.append(f"| {li} | {lab} | {g} | {why} |")
    L += ["", "## 六、限制", "",
          "- 不合率偏高（所计之月仍可能是史书之误）；同时也只覆盖有证之月。无证之月是否与有证之月同质，未经检验。诸历视为独立，未计同一系统性偏差。",
          "- 汉简按「年 + 简文日期」归月，新莽建丑月名未逐条换算，个别月份可能归错；汉简证实之月未并入主序列逐月表。",
          "- 检验稀少之历借总不合率，是权宜之计；补证据后应改用本历之数。",
          "- 两家互异无据之月取错率借互异而有证之月估计；有证之互异月多由墓志库按月检得，与无证之互异月是否同质未经检验。", ""]
    OUT_MD.write_text("\n".join(L), encoding="utf-8")
    print(f"总 {total} 月；{dict(led)}；无证估计错 {exp['p']:.0f}；合计 {pt:.0f}（95% {q_lo:.0f}—{q_hi:.0f}）；可信率 {pct(1 - pt / total)}（95% {pct(1 - q_hi / total)}—{pct(1 - q_lo / total)}；最保守 {pct(1 - hi / total)}）")


if __name__ == "__main__":
    main()
