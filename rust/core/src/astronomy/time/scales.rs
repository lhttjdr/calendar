//! 天文时间尺度与时间点。标量用 math::Real。

use crate::astronomy::constant::{J2000, JULIAN_MILLENNIUM};
use crate::math::real::{real_const, from_i32, Real, RealOps};
use crate::quantity::duration::Duration;

/// 时标。相互换算见 [`TimePoint::to_scale`]：UTC 按内建闰秒表（1972 年前以 UT1 近似），UT1 = TT − ΔT（模型 ΔT，见
/// [`delta_t`]）；不另设上下文对象，需用别的 ΔT 的场合（史料检验、日月食）由调用方显式传入 ΔT。
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum TimeScale {
    TT,
    TAI,
    TDB,
    UTC,
    UT1,
    GPST,
}

/// 秒/日
pub const SECONDS_PER_DAY: Real = real_const(86400.0);
/// TT = TAI + 32.184 s（非 const：底层除法非 const）
#[inline]
pub fn tt_tai_offset_days() -> Real {
    real_const(32.184) / SECONDS_PER_DAY
}

/// JD → MJD（MJD = JD − 2400000.5）
#[inline]
pub fn jd_to_mjd(jd: Real) -> Real {
    jd - real_const(2400000.5)
}

/// 闰秒表：(MJD_UTC, TAI−UTC 秒)；与 IERS Bulletin 一致，更晚日期沿用 37 秒
const LEAP_SECONDS_TABLE: &[(Real, i32)] = &[
    (real_const(41317.0), 10),   // 1972-01-01
    (real_const(41499.0), 11),   // 1972-07-01
    (real_const(41683.0), 12),   // 1973-01-01
    (real_const(42048.0), 13),   // 1974-01-01
    (real_const(42413.0), 14),   // 1975-01-01
    (real_const(42778.0), 15),   // 1976-01-01
    (real_const(43144.0), 16),   // 1977-01-01
    (real_const(43509.0), 17),   // 1978-01-01
    (real_const(43874.0), 18),   // 1979-01-01
    (real_const(44239.0), 19),   // 1980-01-01
    (real_const(44786.0), 20),   // 1981-07-01
    (real_const(45151.0), 21),   // 1982-07-01
    (real_const(45516.0), 22),   // 1983-07-01
    (real_const(46247.0), 23),   // 1985-07-01
    (real_const(47161.0), 24),   // 1988-01-01
    (real_const(47892.0), 25),   // 1990-01-01
    (real_const(48257.0), 26),   // 1991-01-01
    (real_const(48804.0), 27),   // 1992-07-01
    (real_const(49169.0), 28),   // 1993-07-01
    (real_const(49534.0), 29),   // 1994-07-01
    (real_const(50083.0), 30),   // 1996-01-01
    (real_const(50630.0), 31),   // 1997-07-01
    (real_const(51179.0), 32),   // 1999-01-01
    (real_const(53736.0), 33),   // 2006-01-01
    (real_const(54832.0), 34),   // 2009-01-01
    (real_const(56109.0), 35),   // 2012-07-01
    (real_const(57204.0), 36),   // 2015-07-01
    (real_const(57754.0), 37),   // 2017-01-01
];

/// 给定 UTC 儒略日，查该时刻的 TAI − UTC（秒）
pub fn tai_minus_utc_at_utc_jd(jd_utc: Real) -> i32 {
    let mjd = jd_to_mjd(jd_utc);
    if mjd < LEAP_SECONDS_TABLE[0].0 {
        return 0;
    }
    let idx = LEAP_SECONDS_TABLE
        .iter()
        .rposition(|(m, _)| *m <= mjd)
        .unwrap_or(0);
    LEAP_SECONDS_TABLE[idx].1
}

/// 给定 TAI 儒略日，返回该时刻的 TAI − UTC（秒）；迭代查表
pub fn leap_seconds_at_tai(jd_tai: Real) -> i32 {
    let mjd_tai = jd_to_mjd(jd_tai);
    let mut leap = 0i32;
    for _ in 0..20 {
        let mjd_utc = mjd_tai - from_i32(leap) / SECONDS_PER_DAY;
        let jd_utc = mjd_utc + real_const(2400000.5);
        let next = tai_minus_utc_at_utc_jd(jd_utc);
        if next == leap {
            return leap;
        }
        leap = next;
    }
    leap
}

/// 闰秒制 UTC 起点 1972-01-01 0h（JD）。此前无今义的 UTC（1961—1971 年为频率偏置的「橡皮」UTC，更早则只有世界时），
/// 以 UT1 近似：UTC ≈ UT1 = TT − ΔT，误差在 1 s 以内。
pub const UTC_LEAP_SECOND_START_JD: f64 = 2441317.5;

/// UTC 儒略日 → TAI 儒略日（1972 年以前按 UT1 近似 UTC，经 ΔT）
#[inline]
pub fn utc_to_tai_jd(jd_utc: Real) -> Real {
    if jd_utc < real_const(UTC_LEAP_SECOND_START_JD) {
        return ut1_to_tt_jd(jd_utc) - tt_tai_offset_days();
    }
    jd_utc + from_i32(tai_minus_utc_at_utc_jd(jd_utc)) / SECONDS_PER_DAY
}

/// TAI 儒略日 → UTC 儒略日（1972 年以前按 UT1 近似 UTC，经 ΔT）
pub fn tai_to_utc_jd(jd_tai: Real) -> Real {
    if jd_tai < real_const(UTC_LEAP_SECOND_START_JD + 10.0 / 86400.0) {
        let jd_tt = jd_tai + tt_tai_offset_days();
        return jd_tt - delta_t(jd_tt).seconds() / SECONDS_PER_DAY;
    }
    let leap = leap_seconds_at_tai(jd_tai);
    jd_tai - from_i32(leap) / SECONDS_PER_DAY
}

/// 时长（日为单位，可正可负）。
#[derive(Clone, Copy, Debug)]
pub struct TimeInterval {
    days: Real,
}

impl TimeInterval {
    pub fn from_days(days: Real) -> Self {
        Self { days }
    }
    pub fn from_seconds(seconds: Real) -> Self {
        Self {
            days: seconds / SECONDS_PER_DAY,
        }
    }
    pub fn in_days(self) -> Real {
        self.days
    }
    pub fn in_seconds(self) -> Real {
        self.days * SECONDS_PER_DAY
    }
}

/// 时间点：某时标下的儒略日。
#[derive(Clone, Copy, Debug)]
pub struct TimePoint {
    pub scale: TimeScale,
    pub jd: Real,
}

impl TimePoint {
    pub fn new(scale: TimeScale, jd: Real) -> Self {
        Self { scale, jd }
    }

    /// TT → TDB（近似，周期项）。内部用 f64 算，结果转 R。
    fn tt_to_tdb(jd_tt: Real) -> Real {
        let t = (jd_tt - J2000) / real_const(36525.0);
        let g = 2.0 * core::f64::consts::PI * (357.528 + 35999.050 * t) / 360.0;
        let delta_sec = 0.001658 * (g + 0.0167 * g.sin()).sin();
        jd_tt + delta_sec / SECONDS_PER_DAY
    }

    /// TDB → TT
    fn tdb_to_tt(jd_tdb: Real) -> Real {
        let t = (jd_tdb - J2000) / real_const(36525.0);
        let g = 2.0 * core::f64::consts::PI * (357.528 + 35999.050 * t) / 360.0;
        let delta_sec = 0.001658 * (g + 0.0167 * g.sin()).sin();
        jd_tdb - delta_sec / SECONDS_PER_DAY
    }

    /// 换算到目标时标：一律经 TT 中转，任意两时标之间皆可换。
    /// - TAI = TT − 32.184 s；GPST = TAI − 19 s；TDB 按周期项近似（见 [`Self::tt_to_tdb`]）。
    /// - UTC：1972 年起按内建闰秒表（[`LEAP_SECONDS_TABLE`]，至 2017-01-01 的 37 s，此后沿用）；此前以 UT1 近似。
    /// - UT1 = TT − ΔT，ΔT 取模型（[`delta_t`]：Morrison–Stephenson 2021 并按缺省月历表配套），不读 IERS 实测 UT1−UTC
    ///   （近代实测与模型之差在 1 s 内，见 doc/astronomy/time-and-timescales.md「换算现状」）。
    pub fn to_scale(self, target: TimeScale) -> TimePoint {
        if self.scale == target {
            return self;
        }
        let gps_tai = real_const(19.0) / SECONDS_PER_DAY;
        let jd = self.jd;
        let tt = match self.scale {
            TimeScale::TT => jd,
            TimeScale::TAI => jd + tt_tai_offset_days(),
            TimeScale::TDB => Self::tdb_to_tt(jd),
            TimeScale::UTC => utc_to_tai_jd(jd) + tt_tai_offset_days(),
            TimeScale::UT1 => ut1_to_tt_jd(jd),
            TimeScale::GPST => jd + gps_tai + tt_tai_offset_days(),
        };
        let out = match target {
            TimeScale::TT => tt,
            TimeScale::TAI => tt - tt_tai_offset_days(),
            TimeScale::TDB => Self::tt_to_tdb(tt),
            TimeScale::UTC => tai_to_utc_jd(tt - tt_tai_offset_days()),
            TimeScale::UT1 => tt - delta_t(tt).seconds() / SECONDS_PER_DAY,
            TimeScale::GPST => tt - tt_tai_offset_days() - gps_tai,
        };
        TimePoint::new(target, out)
    }

    /// 返回 TDB 儒略日（历表约定）
    pub fn jd_tdb(self) -> Real {
        self.to_scale(TimeScale::TDB).jd
    }

    /// 加上时长，保持时标
    pub fn plus(self, d: TimeInterval) -> TimePoint {
        TimePoint::new(self.scale, self.jd + d.days)
    }

    /// 减去另一时间点，得到时长（仅同时标有效）
    pub fn minus(self, other: TimePoint) -> TimeInterval {
        assert_eq!(self.scale, other.scale, "minus 仅支持相同时标");
        TimeInterval::from_days(self.jd - other.jd)
    }
}

/// 历元与时刻的对应关系：历元约定为 TT 儒略日，故可互转。
impl From<crate::quantity::epoch::Epoch> for TimePoint {
    fn from(epoch: crate::quantity::epoch::Epoch) -> Self {
        TimePoint::new(TimeScale::TT, epoch.jd)
    }
}

impl From<TimePoint> for crate::quantity::epoch::Epoch {
    fn from(t: TimePoint) -> Self {
        crate::quantity::epoch::Epoch::new(t.to_scale(TimeScale::TT).jd)
    }
}

/// J2000.0 在 TT 下为 JD 2451545.0
pub fn j2000_tt() -> TimePoint {
    TimePoint::new(TimeScale::TT, J2000)
}

// -----------------------------------------------------------------------------
// 儒略日与归一化时间（历表通用：VSOP87、岁差等）。不写死 f64。
// -----------------------------------------------------------------------------

/// 儒略日（日），用于历表时刻。
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct JulianDay(pub Real);

/// 无量纲 T = (JD − J2000) / 365250，儒略千年数，常用作历表级数自变量。
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct JulianMillennia(pub Real);

/// JD → T（儒略千年）。
#[inline]
pub fn jd_to_t(jd: Real) -> JulianMillennia {
    JulianMillennia((jd - J2000) / JULIAN_MILLENNIUM)
}

/// 从 TimePoint 转 T（儒略千年）；历表约定用 TDB。
#[inline]
pub fn time_point_to_t_julian_millennia(t: TimePoint) -> JulianMillennia {
    jd_to_t(t.jd_tdb())
}

// -----------------------------------------------------------------------------
// ΔT = TT − UT1（秒），NASA 多项式（Five Millennium Canon of Solar Eclipses）
// 参考：https://eclipse.gsfc.nasa.gov/SEhelp/deltatpoly2004.html
// -----------------------------------------------------------------------------

/// JD(TT) → 十进制年（用于 ΔT 多项式）
#[inline]
pub fn jd_to_decimal_year(jd: Real) -> Real {
    real_const(2000.0) + (jd - J2000) / real_const(365.25)
}

/// ΔT = TT − UT1，时间尺度换算所用：Morrison–Stephenson 2021，按所用月历表相对 DE431 的黄经差配套
/// （[`super::delta_t::time_scale_delta_t`]，缺省月历表 ELPMPP02(DE431)）。jd 为 TT 儒略日。
pub fn delta_t(jd_tt: Real) -> Duration {
    super::delta_t::time_scale_delta_t(jd_tt)
}

/// Espenak–Meeus 2006 多项式原值（NASA 五千年日食典；假定 ṅ = −26″/cy²，未配套）。
pub fn espenak_meeus_2006(jd_tt: Real) -> Duration {
    let y = jd_to_decimal_year(jd_tt);
    Duration::in_seconds(delta_t_eval(y))
}

fn delta_t_eval(y: Real) -> Real {
    if y < -500.0 {
        let u = (y - 1820.0) / 100.0;
        -20.0 + 32.0 * u * u
    } else if y <= 500.0 {
        let u = y / 100.0;
        10583.6 - 1014.41 * u + 33.78311 * u * u - 5.952053 * u * u * u
            - 0.1798452 * u * u * u * u + 0.022174192 * u * u * u * u * u
            + 0.0090316521 * u * u * u * u * u * u
    } else if y <= 1600.0 {
        let u = (y - 1000.0) / 100.0;
        1574.2 - 556.01 * u + 71.23472 * u * u + 0.319781 * u * u * u
            - 0.8503463 * u * u * u * u - 0.005050998 * u * u * u * u * u
            + 0.0083572073 * u * u * u * u * u * u
    } else if y < 1700.0 {
        let t = y - 1600.0;
        120.0 - 0.9808 * t - 0.01532 * t * t + t * t * t / 7129.0
    } else if y < 1800.0 {
        let t = y - 1700.0;
        8.83 + 0.1603 * t - 0.0059285 * t * t + 0.00013336 * t * t * t
            - t * t * t * t / 1174000.0
    } else if y < 1860.0 {
        let t = y - 1800.0;
        13.72 - 0.332447 * t + 0.0068612 * t * t + 0.0041116 * t * t * t
            - 0.00037436 * t * t * t * t + 0.0000121272 * t * t * t * t * t
            - 0.0000001699 * t * t * t * t * t * t
            + 0.000000000875 * t * t * t * t * t * t * t
    } else if y < 1900.0 {
        let t = y - 1860.0;
        7.62 + 0.5737 * t - 0.251754 * t * t + 0.01680668 * t * t * t
            - 0.0004473624 * t * t * t * t + t * t * t * t * t / 233174.0
    } else if y < 1920.0 {
        let t = y - 1900.0;
        -2.79 + 1.494119 * t - 0.0598939 * t * t + 0.0061966 * t * t * t
            - 0.000197 * t * t * t * t
    } else if y < 1941.0 {
        let t = y - 1920.0;
        21.20 + 0.84493 * t - 0.076100 * t * t + 0.0020936 * t * t * t
    } else if y < 1961.0 {
        let t = y - 1950.0;
        29.07 + 0.407 * t - t * t / 233.0 + t * t * t / 2547.0
    } else if y < 1986.0 {
        let t = y - 1975.0;
        45.45 + 1.067 * t - t * t / 260.0 - t * t * t / 718.0
    } else if y < 2005.0 {
        let t = y - 2000.0;
        63.86 + 0.3345 * t - 0.060374 * t * t + 0.0017275 * t * t * t
            + 0.000651814 * t * t * t * t + 0.00002373599 * t * t * t * t * t
    } else if y <= 2050.0 {
        let t = y - 2000.0;
        62.92 + 0.32217 * t + 0.005589 * t * t
    } else if y < 2150.0 {
        -20.0 + 32.0 * ((y - 1820.0) / 100.0).powi(2) - 0.5628 * (2150.0 - y)
    } else {
        let u = (y - 1820.0) / 100.0;
        -20.0 + 32.0 * u * u
    }
}

/// JD(UT1) → JD(TT)：jd_ut1 + ΔT/86400
#[inline]
pub fn ut1_to_tt_jd(jd_ut1: Real) -> Real {
    // ΔT 以 TT 为自变量：先取近似 TT 求 ΔT，再迭代一次（古代 ΔT 达数小时，单次近似差约 10⁻⁴ s）
    let mut jd_tt = jd_ut1 + 69.0 / SECONDS_PER_DAY;
    for _ in 0..2 {
        jd_tt = jd_ut1 + delta_t(jd_tt).seconds() / SECONDS_PER_DAY;
    }
    jd_tt
}

// -----------------------------------------------------------------------------
// Stephenson–Morrison ΔT 外推（文献：Stephenson et al 2016, Morrison et al 2021）
// 用于未来年代 TT−UT1 近似；可与 delta_t 在 y > 2050 时择一使用。
// -----------------------------------------------------------------------------

/// 由 JD 得十进制年（与 PDF 式一致）：y = (JD − 2451544.5)/365.2425 + 2000
#[inline]
pub fn stephenson_morrison_year_from_jd(jd: Real) -> Real {
    (jd - real_const(2451544.5)) / real_const(365.2425) + real_const(2000.0)
}

/// ΔT，Stephenson–Morrison 外推公式；y 为十进制年。返回 Duration，与 delta_t 一致。
pub fn stephenson_morrison_delta_t_seconds(y: Real) -> Duration {
    let t = (y - real_const(1825.0)) / real_const(100.0);
    let f = real_const(31.4115) * t * t + real_const(284.8436) * (real_const(2.0 * core::f64::consts::PI) * (t + real_const(0.75)) / real_const(14.0)).cos();
    let c2 = real_const(-150.568);
    let term = (y / real_const(100.0) - real_const(19.55)) * (y / real_const(100.0) - real_const(19.55)) - real_const(0.49);
    Duration::in_seconds(c2 + f + real_const(0.1056) * term)
}

/// 由 TT 儒略日得 ΔT，Stephenson–Morrison 外推。返回 Duration。
#[inline]
pub fn stephenson_morrison_delta_t_from_jd(jd_tt: Real) -> Duration {
    stephenson_morrison_delta_t_seconds(stephenson_morrison_year_from_jd(jd_tt))
}

#[cfg(test)]
mod tests_stephenson_morrison {
    use super::*;
    use crate::math::real::{real, RealOps};

    #[test]
    fn stephenson_morrison_year_from_jd_j2000() {
        let y = stephenson_morrison_year_from_jd(J2000);
        assert!(y.is_near(real_const(2000.0), 0.01));
    }

    #[test]
    fn stephenson_morrison_delta_t_future() {
        let dt_2050 = stephenson_morrison_delta_t_seconds(real_const(2050.0));
        let dt_2100 = stephenson_morrison_delta_t_seconds(real_const(2100.0));
        assert!(dt_2050.seconds() > real(0) && dt_2100.seconds() > real(0));
        assert!(dt_2100.seconds() > dt_2050.seconds());
    }
}

#[cfg(test)]
mod tests_delta_t {
    use super::*;
    use crate::math::real::real;

    #[test]
    fn delta_t_j2000() {
        let dt = delta_t(J2000);
        assert!(dt.seconds() > real(60.0) && dt.seconds() < real(70.0), "ΔT near 2000 ~ 64s");
    }
}

#[cfg(test)]
mod tests_leap_seconds {
    use super::*;
    use crate::math::real::RealOps;

    #[test]
    fn leap_2017() {
        let jd_utc = real_const(2457754.5); // 2017-01-01 0h UTC
        assert_eq!(tai_minus_utc_at_utc_jd(jd_utc), 37);
    }

    #[test]
    fn utc_tai_roundtrip() {
        let jd_utc = real_const(2457754.5);
        let jd_tai = utc_to_tai_jd(jd_utc);
        let back = tai_to_utc_jd(jd_tai);
        assert!(jd_utc.is_near(back, 1e-9));
    }

    /// 任意两时标往返一致，且经 TT 中转与直接关系相符（UTC↔UT1、TDB↔UT1、GPST↔UTC 等旧实现缺省返回原值的组合）。
    #[test]
    fn all_scale_pairs_roundtrip() {
        use TimeScale::*;
        let all = [TT, TAI, TDB, UTC, UT1, GPST];
        for jd in [real_const(2457754.5 + 0.3), real_const(2400000.5), real_const(1721425.5)] {
            for &a in &all {
                for &b in &all {
                    let t = TimePoint::new(a, jd);
                    let back = t.to_scale(b).to_scale(a);
                    assert!((back.jd - jd).abs().as_f64() * 86400.0 < 1e-3, "{a:?}→{b:?}→{a:?} 差 {} s", (back.jd - jd).as_f64() * 86400.0);
                }
            }
        }
        // 2017 年后：UTC − UT1 = ΔT − 69.184 s；GPST − UTC = 18 s
        let utc = TimePoint::new(UTC, real_const(2460000.5));
        let ut1 = utc.to_scale(UT1);
        let tt = utc.to_scale(TT).jd;
        let want = (69.184 - delta_t(tt).seconds().as_f64()) / 86400.0;
        assert!(((ut1.jd - utc.jd).as_f64() - want).abs() * 86400.0 < 1e-3);
        let gps = utc.to_scale(GPST);
        assert!(((gps.jd - utc.jd).as_f64() * 86400.0 - 18.0).abs() < 1e-3);
    }

    #[test]
    fn tt_utc_roundtrip() {
        let t_tt = TimePoint::new(TimeScale::TT, J2000);
        let t_utc = t_tt.to_scale(TimeScale::UTC);
        let back = t_utc.to_scale(TimeScale::TT);
        assert!(t_tt.jd.is_near(back.jd, 1e-8));
    }
}

#[cfg(test)]
mod tests_time_point {
    use super::*;
    use crate::math::real::{real, real_const, RealOps};

    #[test]
    fn time_point_tt_and_tai_differ_by_tt_tai_offset_days() {
        let jd = J2000;
        let tt = TimePoint::new(TimeScale::TT, jd);
        let tai = tt.to_scale(TimeScale::TAI);
        assert_eq!(tai.scale, TimeScale::TAI);
        let expected_tai = jd - tt_tai_offset_days();
        assert!(tai.jd.is_near(expected_tai, 1e-12));
    }

    #[test]
    fn time_point_tt_to_tdb_then_back_to_tt() {
        let jd_tt = J2000;
        let tt = TimePoint::new(TimeScale::TT, jd_tt);
        let tdb = tt.to_scale(TimeScale::TDB);
        assert_eq!(tdb.scale, TimeScale::TDB);
        let back = tdb.to_scale(TimeScale::TT);
        assert!(back.jd.is_near(jd_tt, 1e-9));
    }

    #[test]
    fn time_point_plus_time_interval() {
        let tt = TimePoint::new(TimeScale::TT, J2000);
        let one_day = TimeInterval::from_days(real_const(1.0));
        let next = tt.plus(one_day);
        assert_eq!(next.scale, TimeScale::TT);
        assert!(next.jd.is_near(J2000 + real_const(1.0), 1e-12));
    }

    #[test]
    fn time_point_minus_same_scale_gives_time_interval() {
        let tt1 = TimePoint::new(TimeScale::TT, J2000);
        let tt2 = TimePoint::new(TimeScale::TT, J2000 + real_const(2.0));
        let d = tt2.minus(tt1);
        assert!(d.in_days().is_near(real(2.0), 1e-12));
    }

    #[test]
    fn time_point_minus_when_this_before_other_gives_negative_interval() {
        let tt1 = TimePoint::new(TimeScale::TT, J2000 + real_const(2.0));
        let tt2 = TimePoint::new(TimeScale::TT, J2000);
        let d = tt2.minus(tt1);
        assert!(d.in_days() < real(0), "应得到负时长");
        assert!(d.in_days().is_near(real(-2.0), 1e-12));
    }

    #[test]
    fn time_point_j2000_tt() {
        let j2k = j2000_tt();
        assert_eq!(j2k.scale, TimeScale::TT);
        assert!(j2k.jd.is_near(J2000, 1e-12));
    }

    #[test]
    fn time_interval_in_seconds_and_in_days() {
        let d = TimeInterval::from_seconds(real_const(86400.0));
        assert!(d.in_days().is_near(real(1.0), 1e-12));
        assert!(d.in_seconds().is_near(real(86400.0), 1e-9));
    }

    #[test]
    fn time_interval_allows_signed_duration() {
        let neg = TimeInterval::from_days(real_const(-1.0));
        assert!(neg.in_days() < real(0));
        assert!(neg.in_days().is_near(real(-1.0), 1e-12));
    }
}

#[cfg(test)]
mod delta_t_pairing_tests {
    use super::*;
    use crate::math::real::{real, RealOps};

    fn jd(y: f64) -> Real {
        real(2451545.0 + (y - 2000.0) * 365.25)
    }

    /// Espenak–Meeus 2006 各段在分界处连续（NASA 原式在分界处相差至多约 1 s）。1800—1860 段末项曾误写为 t⁸，
    /// 1859 年差达 1.5 天，此测试即为防这类抄写错误。
    #[test]
    fn espenak_meeus_segments_continuous() {
        for y in [-500.0, 500.0, 1600.0, 1700.0, 1800.0, 1860.0, 1900.0, 1920.0, 1941.0, 1961.0, 1986.0, 2005.0, 2050.0, 2150.0] {
            let a = espenak_meeus_2006(jd(y - 1e-6)).seconds().as_f64();
            let b = espenak_meeus_2006(jd(y + 1e-6)).seconds().as_f64();
            assert!((a - b).abs() < 1.5, "{y} 年分界：{a} vs {b}");
        }
        // NASA 表值（eclipse.gsfc.nasa.gov/SEhelp/deltat2004.html）：1840 年 5.7 s、1850 年 7.1 s
        assert!((espenak_meeus_2006(jd(1840.0)).seconds().as_f64() - 5.7).abs() < 0.5);
        assert!((espenak_meeus_2006(jd(1850.0)).seconds().as_f64() - 7.1).abs() < 0.5);
    }

    /// 时间尺度换算所用 ΔT = MS2021 + 缺省月历表 ELPMPP02(DE431) 相对 DE431 的黄经差修正（< 0.5 s）；1955 年以后即 MS2021。
    #[test]
    fn time_scale_delta_t_is_paired() {
        use super::super::delta_t::{lunar_longitude_offset, DeltaTModel, MorrisonStephenson2021};
        for y in [-700.0, -200.0, 1000.0] {
            let ms = MorrisonStephenson2021.estimate(jd(y)).value.seconds().as_f64();
            let off = lunar_longitude_offset::ELPMPP02_DE431_MINUS_DE431.delta_t_correction(jd(y)).seconds().as_f64();
            let got = delta_t(jd(y)).seconds().as_f64();
            assert!((got - (ms + off)).abs() < 1e-6, "{y}：{got} vs {}", ms + off);
            assert!(off.abs() < 0.5, "{y}：缺省月历表配套量 {off}");
        }
        for y in [2000.0, 2026.0] {
            assert_eq!(delta_t(jd(y)).seconds().as_f64(), MorrisonStephenson2021.estimate(jd(y)).value.seconds().as_f64());
        }
        // 2026 年实测 ΔT 约 69.1 s（TAI−UTC 37 s + 32.184 s + UT1−UTC），MS2021 在其 σ 量级之内
        assert!((delta_t(jd(2026.0)).seconds().as_f64() - 69.1).abs() < 2.0);
    }

    /// 1972 年以前 UTC 以 UT1 近似：TT − UTC = ΔT（而非 32.184 s）；往返一致。1972 年以后按闰秒表。
    #[test]
    fn utc_before_1972_is_ut1() {
        for y in [0.0, 1000.0, 1850.0, 1960.0] {
            let tt = TimePoint::new(TimeScale::TT, jd(y));
            let utc = tt.to_scale(TimeScale::UTC);
            let dt = (jd(y) - utc.jd).as_f64() * 86400.0;
            let want = delta_t(jd(y)).seconds().as_f64();
            assert!((dt - want).abs() < 0.01, "{y}：TT−UTC {dt} vs ΔT {want}");
            let back = utc.to_scale(TimeScale::TT).jd.as_f64();
            assert!((back - jd(y).as_f64()).abs() * 86400.0 < 0.05, "{y} 往返差 {} s", (back - jd(y).as_f64()) * 86400.0);
        }
        let tt = TimePoint::new(TimeScale::TT, jd(2020.0));
        let dt = (jd(2020.0) - tt.to_scale(TimeScale::UTC).jd).as_f64() * 86400.0;
        assert!((dt - 69.184).abs() < 0.01, "2020：{dt}");
    }
}

#[cfg(test)]
mod tests_scales_direct {
    use super::*;
    use crate::math::real::{real, RealOps};

    /// 闰秒表：1972 年以前 0，2000-01-01 为 32 s，2020 年 37 s；按 TAI 迭代查表与按 UTC 查表一致。
    #[test]
    fn leap_second_table_lookups() {
        assert_eq!(jd_to_mjd(real(2400000.5)).as_f64(), 0.0);
        assert!(((tt_tai_offset_days() * SECONDS_PER_DAY).as_f64() - 32.184).abs() < 1e-9);
        assert_eq!(tai_minus_utc_at_utc_jd(real(2440587.5)), 0, "1970");
        assert_eq!(tai_minus_utc_at_utc_jd(real(2451544.5)), 32, "2000");
        assert_eq!(tai_minus_utc_at_utc_jd(real(2458849.5)), 37, "2020");
        let tai = utc_to_tai_jd(real(2451544.5));
        assert_eq!(leap_seconds_at_tai(tai), 32);
    }

    /// UTC ↔ TAI 往返：1972 年后按闰秒表精确，1972 年前经 ΔT 以 UT1 近似（往返仍闭合）。
    #[test]
    fn utc_tai_roundtrip_both_eras() {
        for jd in [2451544.75, 2458849.5, 2430000.5, 2000000.5] {
            let back = tai_to_utc_jd(utc_to_tai_jd(real(jd)));
            assert!((back.as_f64() - jd).abs() * 86400.0 < 1e-3, "{jd}: {}", back.as_f64());
        }
    }

    /// Espenak–Meeus 2006：各段在段首（多项式自变量为零处）取原式常数项。
    #[test]
    fn espenak_meeus_segment_constants() {
        let at = |y: f64| espenak_meeus_2006(J2000 + real((y - 2000.0) * 365.25)).seconds().as_f64();
        for (y, want) in [
            (1600.001, 120.0),
            (1700.0, 8.83),
            (1800.0, 13.72),
            (1860.0, 7.62),
            (1900.0, -2.79),
            (1920.0, 21.20),
            (1950.0, 29.07),
            (1975.0, 45.45),
            (2000.0, 63.86),
            (1000.0, 1574.2),
            (0.0, 10583.6),
        ] {
            assert!((at(y) - want).abs() < 0.05, "{y}: {} ≠ {want}", at(y));
        }
        assert!((at(2050.0) - 93.001).abs() < 0.05, "2050: {}", at(2050.0));
        assert!((at(2100.0) - 202.74).abs() < 0.05, "2100: {}", at(2100.0));
        assert!((at(2200.0) - 442.08).abs() < 0.05, "2200: {}", at(2200.0));
        assert!((at(-600.0) - 18720.48).abs() < 0.1, "−600: {}", at(-600.0));
    }

    /// 历元互转、J2000 之儒略千年、十进制年；UT1→TT 与 ΔT 自洽；Stephenson–Morrison 2000 年约 69 s。
    #[test]
    fn epoch_millennia_and_ut1() {
        let ep: crate::quantity::epoch::Epoch = j2000_tt().into();
        let tp: TimePoint = ep.into();
        assert!((tp.to_scale(TimeScale::TT).jd - J2000).as_f64().abs() < 1e-12);
        assert!(time_point_to_t_julian_millennia(j2000_tt()).0.as_f64().abs() < 1e-9);
        assert!((jd_to_decimal_year(J2000).as_f64() - 2000.0).abs() < 1e-12);
        let ut1 = real(2451544.5);
        let tt = ut1_to_tt_jd(ut1);
        assert!(((tt - ut1) * SECONDS_PER_DAY - delta_t(tt).seconds()).as_f64().abs() < 1e-3, "儒略日 f64 分辨率约 4e-5 s");
        let sm = stephenson_morrison_delta_t_from_jd(J2000).seconds().as_f64();
        assert!((60.0..80.0).contains(&sm), "{sm}");
    }
}
