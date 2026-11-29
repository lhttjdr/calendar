"""主序列逐月「距界」分层：推步朔日所依之时刻离日界（及进朔限）多远。推步与官历差一日只能发生在临界之月，
历日可信度（rili_credibility.py）据此分层估计不合率、分层外推。

时刻：
- 平朔诸历（三统、四分、景初、元嘉、大明、开皇、大业）：推步平朔时刻（pingshuo_time.pingshuo_hour），历元加朔策之整数算。
- 定朔诸历（619 年起，645—665 年戊寅平朔除外）：实际合朔（Skyfield + JPL DE441/DE406，都城地方平时）。诸历定朔与实际合朔相差
  不过一二时，定朔之日由合朔时刻定，与所复原之术细节无关。时刻记作距推步朔日子夜之时（合朔在前一日记负）。
- 其余（颛顼、太初元年改历之岁、戊寅平朔）不分层。

临界（阈值事先定，不按结果调）：时刻距子夜（0 时、24 时）不足 3 时；唐至宋（666—1279）诸历有进朔，时刻落在 15—21 时
（进朔限 16—20 时前后各让 1 时）亦为临界。时刻在 −9—27 时之外者（推步朔日距实际合朔一日以上）从严作临界。余为远界。

输出：data/calendar/main_series_month_strata.csv（历,年,月,推步朔JDN,依据,时刻,距界,层）。
用法（仓库根）：uv run --project scripts --with skyfield python scripts/calendar_data/month_strata.py
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gaiyuan_date as gd  # noqa: E402
from pingshuo_time import PING_EXACT, PING_LI, pingshuo_hour  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MONTHS = ROOT / "data/calendar/main_series_reckoning_months.csv"
OUT = ROOT / "data/calendar/main_series_month_strata.csv"
GZ = ["甲乙丙丁戊己庚辛壬癸"[i % 10] + "子丑寅卯辰巳午未申酉戌亥"[i % 12] for i in range(60)]
T_MID = 3.0
JIN_BAND = (15.0, 21.0)


def lab_parse(s):
    return (int(s[1:]), True) if s.startswith("闰") else (int(s), False)


def lon_of_year(y):
    """主序列都城经度（度）：唐以前长安、洛阳（差 0.25 时，略），五代北宋开封，南宋临安，元明清北京。"""
    if y <= 907:
        return 108.94
    if y <= 1126:
        return 114.35
    if y <= 1279:
        return 120.17
    return 116.40


def new_moons_ut1(y0, y1):
    """y0—y1 年间全部合朔（UT1 儒略日），分段求以省内存。"""
    from skyfield import almanac
    from skyfield.api import load, load_file
    ts = load.timescale(builtin=True)
    bsp = ROOT / ("vendor/jpl/de441/de441.bsp" if (ROOT / "vendor/jpl/de441/de441.bsp").exists() else "vendor/jpl/de406/de406.bsp")
    eph = load_file(str(bsp))
    f = almanac.moon_phases(eph)
    out = []
    for a in range(y0, y1 + 1, 50):
        t0 = ts.ut1_jd(1721058 + (a - 0.1) * 365.2425)
        t1 = ts.ut1_jd(1721058 + (min(a + 50, y1 + 1) + 0.1) * 365.2425)
        times, phases = almanac.find_discrete(t0, t1, f)
        out += [t.ut1 for t, p in zip(times, phases) if p == 0]
    return sorted(set(round(x, 6) for x in out))


def main():
    rows = list(csv.DictReader(open(MONTHS, encoding="utf-8")))
    # 逐月表个别年份不按时间排（如 278 年三月列于岁末），按（年, 月, 闰）排序
    rows.sort(key=lambda r: (int(r["年"]),) + lab_parse(r["月"]))
    zhang = {(y, m, l): j for y, m, l, j in gd._months()}
    # 推步朔日 JDN：以首个与张表同干支之月为锚（张表起于前 106 年），按干支逐月向前、向后推（月长 29、30 日）
    gi = [GZ.index(r["推步朔"]) for r in rows]
    i0 = next(i for i, r in enumerate(rows) if (z := zhang.get((int(r["年"]),) + lab_parse(r["月"]))) is not None and GZ[(z + 49) % 60] == r["推步朔"])
    jdn = [0] * len(rows)
    jdn[i0] = zhang[(int(rows[i0]["年"]),) + lab_parse(rows[i0]["月"])]
    def ok(i, j, d):
        # 换历之处（如 237 年四分改景初）前后两朔可差 27—32 日
        return d in (29, 30) or (rows[i]["历"] != rows[j]["历"] and 27 <= d <= 32)

    for i in range(i0 + 1, len(rows)):
        z = zhang.get((int(rows[i]["年"]),) + lab_parse(rows[i]["月"]))
        d = (gi[i] - gi[i - 1]) % 60
        if rows[i]["历"] != rows[i - 1]["历"] and z is not None and GZ[(z + 49) % 60] == rows[i]["推步朔"]:
            jdn[i] = z
            continue
        assert ok(i, i - 1, d), f"{rows[i]['年']} {rows[i]['月']} 月长 {d}"
        jdn[i] = jdn[i - 1] + d
    for i in range(i0 - 1, -1, -1):
        d = (gi[i + 1] - gi[i]) % 60
        assert ok(i, i + 1, d), f"{rows[i]['年']} {rows[i]['月']} 月长 {d}"
        jdn[i] = jdn[i + 1] - d
    need = [i for i, r in enumerate(rows) if int(r["年"]) >= 619 and not 645 <= int(r["年"]) <= 665]
    nm = new_moons_ut1(min(int(rows[i]["年"]) for i in need) - 1, max(int(rows[i]["年"]) for i in need) + 1)
    import bisect
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        fh.write("# 主序列逐月距界分层（scripts/calendar_data/month_strata.py 生成，勿手改）。时刻：距推步朔日子夜之时（平朔历为推步平朔，定朔历为实际合朔、都城地方平时）；"
                 f"距界：距子夜（及 666—1279 年进朔限 {JIN_BAND[0]:.0f}—{JIN_BAND[1]:.0f} 时带）之时；层：距界不足 {T_MID:.0f} 时或在进朔带内为临界。\n")
        w = csv.writer(fh)
        w.writerow(["历", "年", "月", "推步朔JDN", "依据", "时刻", "距界", "层"])
        for i, r in enumerate(rows):
            y, li, a = int(r["年"]), r["历"], jdn[i]
            basis, t = "—", None
            if li in PING_LI or li in PING_EXACT:
                h = pingshuo_hour(li, a)
                if h is not None:
                    basis, t = "平朔", h
            elif y >= 619 and not 645 <= y <= 665:
                lon = lon_of_year(y)
                k = bisect.bisect_left(nm, a - 0.5 - lon / 360 - 2)
                cands = [x for x in nm[k:k + 4]]
                x = min(cands, key=lambda c: abs(c + lon / 360 + 0.5 - (a + 0.5)))
                basis, t = "实际合朔", (x + lon / 360 + 0.5 - a) * 24
            if t is None:
                w.writerow([li, y, r["月"], a, basis, "", "", "不分"])
                continue
            dist = min(abs(t), abs(t - 24))
            jin = 666 <= y <= 1279 and basis == "实际合朔"
            if jin:
                tt = t % 24
                dist = min(dist, 0.0 if JIN_BAND[0] <= tt <= JIN_BAND[1] else min(abs(tt - JIN_BAND[0]), abs(tt - JIN_BAND[1])))
            # 时刻在 −9—27 时之外（推步朔日距实际合朔一日以上，如 937、938 年正月）：推步与天象本身相去甚远，从严作临界
            odd = not -9.0 <= t <= 27.0
            if odd:
                dist = 0.0
            crit = odd or dist < T_MID or (jin and JIN_BAND[0] <= t % 24 <= JIN_BAND[1])
            w.writerow([li, y, r["月"], a, basis, f"{t:.2f}", f"{dist:.2f}", "临界" if crit else "远界"])


if __name__ == "__main__":
    main()
