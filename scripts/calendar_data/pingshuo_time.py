"""平朔诸历推步朔日的平朔时刻（时，0—24）。参数同 rust/core/src/calendar/push_calendar.rs（LiParams 与 ExactPingLi）；
同误成因（tongwu_causes.py「平朔距日界远」）与逐月分层（month_strata.py）共用。"""
import math

PING_LI = {"四分历": (1662610.5 + 1e-3, 29 + 499 / 940), "景初历": (1811120.5 + 1e-4, 29 + 2419 / 4559),
           "开皇历": (1934971.5 + 19841 / 36384 + 1e-6, 29 + 96529 / 181920)}
PING_EXACT = {"太初历（三统历）": (2392, 81, 562120, 1539, -104, 143126, False), "元嘉历": (22207, 752, 111035, 304, 443, 5703, True),
              "大明历（祖冲之）": (116321, 3939, 14423804, 39491, 463, 51939, False),
              "大业历": (33783, 1144, 15573963, 42640, 608, 1427644, False),
              "张胄玄历（开皇十七年术不传，以大业历代推）": (33783, 1144, 15573963, 42640, 608, 1427644, False)}


def _exact_epoch(yue, ri, sn, sd, y0, ji0, ys):
    """ExactPingLi::epoch_jdn 之移植：上元甲子日，y0 岁天正冬至距平均冬至不过 30 日。"""
    d12 = 12 * ji0 * sn + (-2 * sn if ys else 0)
    d = d12 // (12 * sd)
    approx = 2451900 + (36_524_220 * (y0 - 1 - 2000)) // 100_000
    lo = approx - d - 30
    return next(e for e in range(lo, lo + 61) if (e + 49) % 60 == 0 and abs(e + d - approx) <= 30)


def pingshuo_hour(li: str, a: int):
    """平朔诸历推步朔日 a 之平朔时刻（时，0—24）；非平朔或未移植之历返回 None。"""
    if li in PING_LI:
        jde, lun = PING_LI[li]
        i = round((a - jde) / lun)
        for k in (i - 1, i, i + 1):
            t = jde + k * lun + 0.5
            if math.floor(t) == a:
                return (t - a) * 24
        return None
    if li in PING_EXACT:
        yue, ri, *_ = PING_EXACT[li]
        e0 = _exact_epoch(*PING_EXACT[li])
        k = ((a - e0) * ri) // yue
        for kk in (k - 1, k, k + 1, k + 2):
            if e0 + (kk * yue) // ri == a:
                return (kk * yue % ri) / ri * 24
    return None
