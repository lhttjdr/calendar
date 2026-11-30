# 实历朔日数据（历史朔日）与年号表

本文档说明的数据文件实际存放在 `vendor/calendar/chinese_calendar/`（原样提取自 ytliu0/ChineseCalendar，不重排/不改动），包含两类数据：

1. **朔日**：`vendor/calendar/chinese_calendar/实历朔日表.csv` / `.json` — 实历每月初一对应的儒略历/格里高利历日期。  
2. **年号**（单独成表）：`vendor/calendar/chinese_calendar/年号表.csv` / `.json` — 按农历年一行，政权·帝王·年号（属历法域第 3 层「派生层」，见下）。

**历法域四层结构**：朔日属第 2 层「聚合/实算层」，年号属第 3 层「派生层」，详见 [doc/calendar/calendar-layers.md](../../doc/calendar/calendar-layers.md)。上述朔日与年号对应**张表**（见下）。

## 张表来源与含义

（本仓库其余文档提到"据历还原"/"中原正朔"时均指向本节，不再重复展开）

《三千五百年历日天象》**并无一种名为「中原正朔」的历法**。该书采用**「据历还原」**：按各朝代实际颁行历法（太初历、四分历、景初历、元嘉历、大明历、授时历、大统历、时宪历等），用该历法的**推步公式**逐段推算历日，拼接成一条连续历日表；本仓库**张表**即指这条连续表（ytliu0/ChineseCalendar 的 `ChineseToGregorian()` 等），习惯上可称其对应「中原政权更替下的颁历序列」，年号表按年体现汉→魏→晋→…→清等政权。

**重要**：各朝代/政权历法不同（如三国魏蜀吴、南北朝多政权、宋辽金元、南明与清等），**有历史朔也不能唯一「算出」农历月**，必须明确是**哪一套历法**——张表只覆盖上述"中原政权更替下的颁历序列"这一条线，蜀历、吴历、北朝各历、南明历等**未包含**在内。**配合各朝代/政权的推步算法**（见 [doc/calendar/historical-calendar.md](../../doc/calendar/historical-calendar.md)、[doc/calendar/push-algorithms.md](../../doc/calendar/push-algorithms.md)）即可按政权计算：张表用本实历，其它政权用对应历术推步。上游库具体是如何支持"各朝代不同历法"的、以及三国魏蜀吴历法差异的详细说明，见下「各朝代历法差异」一节。

## 数据来源

- 项目：[ytliu0/ChineseCalendar](https://github.com/ytliu0/ChineseCalendar)（公历与农历日期对照，722 BCE–2200 CE）
- 朔日：提取自 `src/calendarData.js` 的 `ChineseToGregorian()` 表；该书历表按各朝代颁行历法**据历还原**推步编制（见上「张表来源」）。
- 年号：来自同仓库 `src/eras.js` 的 `eraName`（繁体）/ `eraNameSim`（简体），当前仅 **default** 区域（按年对应汉/魏/晋/…/清等政权）。

**三国 220–280 年**：原站魏蜀吴历法不同，各有朔闰表；该段张表朔日与年号对应**魏**颁历（据历还原），蜀、吴历与年号未导出。整体张表按年对应中原各政权（汉、魏、晋、…）。详见下「各朝代历法差异」中「三国魏蜀吴历法差异」小节。

## 各朝代历法差异

是的，[ytliu0/ChineseCalendar](https://github.com/ytliu0/ChineseCalendar) **在不同朝代/政权下会用到多套历法**，但实现方式分为两类：**预存实历表** 与 **按历术推步计算**。

### 两种实现方式

**方式一：一张张表（实历考证）**
- **来源**：`calendarData.js` 的 `ChineseToGregorian()`；《三千五百年历日天象》按各朝颁历**据历还原**、推步编制历表。
- **覆盖**：约 -105 ～ 2200 年，**一套**朔闰序列（每月初一、闰月、年日数等）。
- **含义**：对每个时代取「一种」主流或正朔历（例如东汉至曹魏用中原颁历，明清用大统历/清历），**不区分同一时代并存的多个政权历法**。
- 本仓库的**实历朔日表**即仅从此表导出，故只有这一套。

**方式二：按政权/历术用不同算法（推步）**
- **来源**：`split.js`、`ancientCalendars.js` 等，根据 **region**（政权/视角）或 **历术名 (li)** 选不同参数或不同函数，**现场算**朔日。
- **含义**：同一公历年内，魏/蜀/吴、南朝/北朝、宋/辽/金/元、清/南明等可以**各用一套历**，朔日、闰月可能不同。
- 网页上通过「选择政权/历法」切换（如魏/蜀/吴、南北朝各朝、南明等），显示的就是不同历法的结果。

### 库中涉及的历法/政权（按时期）

| 时期 | 历法/政权 | 实现方式 | 说明 |
|------|-----------|----------|------|
| 春秋 722–481 BCE | 周历、鲁(春秋)历 | 推步 | `chunqiu_cmonth`, 古六历等 |
| 战国 480–222 BCE | 周、鲁、颛顼(秦) | 推步 | `guliuli_calendar_cmonth(li, y, jdc)` |
| 秦～汉初 -221～-104 | 颛顼历/秦与汉初历 | 实物（出土历谱 13 年）+ 推步（实用历，合朔改正由出土历日定） | `qinhan_shiwu_months.csv`；李忠林复原（上游 `HanZhuanXu`）作对照 |
| -105～2200 | **张表（各朝据历还原推步）** | **预存表** | `ChineseToGregorian()`，本仓库已导出；"据历还原"含义见上「张表来源与含义」 |
| 三国 220–280 | **魏** | 张表 | 同上；三国三方历法差异详见下「三国魏蜀吴历法差异」 |
| 三国 221–263 | **蜀** | 推步 | `cmonthDate_Shu`，**四分历** (Sifen) |
| 三国 222–280 | **吴** | 推步 | `cmonthDate_Wu`，**乾象历** (Qianxiang) 等 |
| 晋～隋 384–580 | 后秦、北凉、北魏/东魏/西魏/北齐/北周 | 推步 | 三纪、宣时、景初、玄始、正光、明克让、天和、大象、开皇等 |
| 宋辽金元 947–1367 | 宋 vs 辽金元 | 推步/表 | `cmonthDate_LiaoJinYuan` 等，历法差异 |
| 南明/明郑 1645–1683 | 南明 vs 清 | 推步/表 | `cmonthDate_southernMing`，大统历 vs 清历 |
| 1912 以后 | 现代农历 | 推步 | 按现行规则计算 |

（上表只列代表性时期，中间未写的年份一般用张表或同一逻辑。）

### 年号与历法的对应

`eras.js` 里按 **region** 切换同一年的年号，与上述历法对应，例如：

- `region='default'` → 张表年号（汉/魏/晋/宋/…/清 等中原颁历政权）
- `region='Shu'` → 蜀年号
- `region='Wu'` → 吴年号
- `region='LaterQin'`、`'NorthernLiang'`、`'WeiZhouSui'`、`'WeiQi'`、`'LiaoJinYuan'`、`'SouthernMing'` 等 → 各政权年号

所以：**同一公历/农历年，不同政权可以对应不同历法 + 不同年号**。

### 小结

- **是的，该库实现了各朝代/政权不同的历法**：一部分用**一张张表**（实历考证，本仓库已导出）；另一部分按**政权/历术**用**不同算法或参数**推步（蜀、吴、南北朝、辽金元、南明等）。
- 本仓库当前数据 = **张表 + default 年号**（张表 = 各朝颁历据历还原推步的连续表）；未导出蜀历、吴历、南北朝多政权历、南明历等。
- 若需某政权历的朔日或年号，需在原库中切到对应 **region**（及必要时 **li**）再计算或导出。

### 三国魏蜀吴历法差异

220–280 年（魏蜀吴时期）三国**历法不同**：朔日、闰月可能不一致，同一天在魏是初一在蜀可能是初二或三十。本节说明原站数据源如何体现这种差异，以及当前本仓库导出数据对应哪一套历——是上表"三国"三行的展开。

**在 ChineseCalendar 原项目中的体现**：原站「魏蜀吴朔闰表」页 ([table_period.html?period=weishuwu](https://ytliu0.github.io/ChineseCalendar/table_period.html?period=weishuwu)) 上，**分三张表**分别给出三种朔日：

| 政权 | 时间范围 | 朔日来源 | 历法 |
|------|----------|----------|------|
| **魏** | 220–265 | `ChineseToGregorian()` 张表（预存实历表） | 魏颁历（据历还原推步，见上「张表来源与含义」） |
| **蜀** | 221–263 | **推步计算** `cmonthDate_Shu()` | **四分历** (Sifen) |
| **吴** | 222–280 | **推步计算** `cmonthDate_Wu()` | 222 年前四分历，222 年起 **乾象历** (Qianxiang)，含 244、247 年两处人工修正 |

- 魏：朔日来自 `calendarData.js` 的**预存实历表**，与史书/历日考证一致。
- 蜀、吴：朔日**不来自**同一张表，而是 `split.js` 里用**历法参数 + 平朔/无中气规则**算出来的，因此同一农历年在三张表里朔日、闰月可能不同。
- 年号：`eras.js` 中按 `region`（`'default'` / `'Shu'` / `'Wu'`）分别列出魏、蜀、吴年号，与三套历法对应。

网页上通过「魏 / 蜀 / 吴」切换，显示的就是上述三套不同的朔闰表；另有「[魏蜀吴朔闰异同表](https://ytliu0.github.io/ChineseCalendar/ThreeKingdoms_calendars_simp.html)」对比三历差异。

**当前本仓库导出数据的含义**：实历朔日表与年号表仅从以下两处提取——朔日：`ChineseToGregorian()`（即**魏历/张表**）；年号：`eraName(..., 'default', ...)`（即**魏**年号）。因此：

- **朔日**：220–280 年对应的是**魏历**朔日，**不包含**蜀历、吴历的朔日。
- **年号**：为**魏**的年号（如「魏文帝黃初」「魏明帝景初」等），**不包含**蜀、吴的纪年（如「蜀後主建興」「吳大帝黃龍」等）。

若要得到蜀、吴的朔日或年号，需要在原仓库中按 `region='Shu'` / `region='Wu'` 使用相应逻辑（蜀/吴朔日用 `cmonthDate_Shu` / `cmonthDate_Wu` 计算，年号用 `eraName(..., 'Shu')` / `eraName(..., 'Wu')`）另行导出。

**小结（三国）**：

| 项目 | 魏 | 蜀 | 吴 |
|------|----|----|-----|
| 原站朔闰表 | 有（张表） | 有（四分历推步） | 有（乾象历推步） |
| 本仓库朔日数据 | ✅ 有（即当前 shuori） | ❌ 未导出 | ❌ 未导出 |
| 本仓库年号数据 | ✅ 有（即当前年号表） | ❌ 未导出 | ❌ 未导出 |

**三国历法不同**在原站是通过「魏 / 蜀 / 吴」三套朔闰表 + 三套年号（按 region）体现的；本仓库目前只导出了**魏历朔日 + 魏年号**，未单独导出蜀、吴历的朔日与年号。

## 时间范围

- **农历年**：约 -105（前106年）至 2200 年  
- **儒略历/格里高利历**：1582 年前为儒略历，1582 年及后为格里高利历；公元前年份以负数表示（如 -105 即 106 BCE）。

## 文件格式

### 朔日：`vendor/calendar/chinese_calendar/实历朔日表.csv` / `.json`

| 列名 | 含义 |
|------|------|
| gregorian_year | 儒略历/格里高利历年（负数=公元前） |
| gregorian_month | 月 (1–12) |
| gregorian_day | 日 |
| lunar_year | 农历年（按建寅岁首） |
| lunar_month | 农历月 (1–12)，**一律按建寅（夏正）编号** |
| is_leap | 是否闰月 (0=否, 1=是) |

每行一条**朔日**记录，表示该农历月（或闰月）的初一落在的儒略历/格里高利历日期。1582 年前为儒略历，之后为格里高利历。**不含年号**，年号见年号表 `vendor/calendar/chinese_calendar/年号表.csv`。

新莽、魏景初（建丑）与武周、唐肃宗末（建子）当时所用月名与本表的建寅月序不同，换算见下节 `month_label_reforms.csv`。

### 上游推步政权朔日与年号：`vendor/calendar/chinese_calendar/分政权朔日表.csv`、`分政权年号表.csv`

由 `scripts/calendar_data/extract_region_calendars_from_chinese_calendar.js` 运行上游 ytliu0/ChineseCalendar（commit `719e02ff`，
2026-10-16；GPL-3.0，只运行导出数据、不复制代码）的 `setup_region_calendar`、`eraName`/`eraNameSim` 导出，2026-10-27 取。
- `分政权朔日表.csv`：region（上游名：Shu、Wu、LaterQin、NorthernLiang、WeiZhouSui、WeiQi）, gregorian_year/month/day（民用历）,
  lunar_year, lunar_month, is_leap。含上游人工修正（430 年二月；吴 244 年十二月、247 年九月），照《三千五百年历日天象》附表 2、3，该书不注逐条依据（见 `doc/calendar/push-algorithms.md` 3.1）。
- `分政权年号表.csv`：region, lunar_year, era_trad, era_simp。
用途：与本项目推步结果（下节）逐月比对，见 `push_calendar::tests::push_matches_upstream_export_except_known_corrections`。

### 出土与石刻纪日：`data/calendar/出土纪日.csv`

买地券、石塔题记、墓志、砖铭等当时人所记的历日，是独立于各复原表的一手证据。`scripts/calendar_data/check_dated_inscriptions.py`
逐条对张表、本项目推步、上游推步核对（不合即非零退出）。

| 列名 | 含义 |
|------|------|
| regime | 政权 |
| table | 该政权应对照的历表：张表、或推步政权名 |
| text | 纪日原文 |
| lunar_year, month, is_leap, day | 岁、月、闰否、日序 |
| day_ganzhi, shuo_ganzhi | 日干支、朔干支（铭文未记朔者空） |
| object, source, checked | 器物、出处（转录来源）、核验状态（如「转录未核拓片」） |

### 推步政权朔日：`data/calendar/推步政权朔日表.csv`

（「推步」「实历」等术语与证据层级见 `doc/calendar/calendar-compendium.md`。）

张表以外、按推步得出的各政权逐月朔日：鲁（春秋历，张培瑜表 3-7，前 722–前 480）、秦（颛顼历，前 306–前 222，十月岁首，lunar_year 为纪年年，闰九月即后九月）、魏（夏历，前 276–前 243）、楚（颛顼历，前 322–前 316，包山楚简检验，月序为楚月序冬柰 = 1）、西夏（1120–1207，彭向前整理之 Инв.No.8085 等历书，见 `doc/calendar/xixia-calendar.md`），这几项月序为当时月名，见 `doc/calendar/zhanguo-calendars.md`；蜀（四分历 221–263）、吴（乾象历 222–280）、后秦（三纪历 384–416）、北凉（玄始历 398–439）、
北魏—西魏—北周—隋（景初、玄始、正光、天和、大象、开皇历 398–590；559–565 年明克让等周历术不传，以正光历代推，calendar 列作「明克让等周历（术不传，以正光历代推）」）、东魏—北齐（正光、兴和、天保历 534–577）、高昌（麴氏高昌 523–640：北魏正光历常数加两段历元平移，616 年以前 δ = −0.144 日、617 年起 +0.026 日，calendar 列作「高昌历（正光常数，历元 −0.144 日）」等；δ 由吐鲁番砖志反推，属按术推步 + 据实物定参，不是术文，`calendar::gaochang`，见 `doc/calendar/tulufan-jiri-checks.md`「高昌历推步」；2026-11-27 增）、金（重修大明历定朔、进朔 1137–1234，1182 年前杨级历以之代推）、辽（947–1087，调元历与贾俊大明历术不传，以宣明历定朔、进朔代推，calendar 列作「调元历（宣明气朔）」「大明历（贾俊，以宣明代推）」；1088 年后闰位从宋，不推）、南明（大统历 1645–1683）、民间通书（1914–1938）。
由 `rust/core/examples/export_regime_calendars.rs` 从 `calendar::push_calendar`（平朔、平气、无中气置闰，见
`doc/calendar/push-algorithms.md`；金为定朔、恒气置闰，`calendar::daming_li`，见 `doc/calendar/historical-calendar.md`「金大明历」；辽见 `doc/calendar/calendar-compendium.md`「辽」）
导出；本项目推算所得，不是上游原表。

| 列名 | 含义 |
|------|------|
| regime | 政权（如「北魏/西魏/北周/隋」「东魏/北齐」） |
| calendar | 该岁所用历术 |
| gregorian_year, gregorian_month, gregorian_day | 朔日（民用历：1582 年前儒略历） |
| lunar_year, lunar_month, is_leap | 该政权的岁、月（建寅）、闰否 |

本表是**纯按历术推步**（`push_calendar::regime_year_months_raw`），不应用史载例外表，供与史书、张表逐条判别时作「推步」一家。
同一程序另写 `data/calendar/推步政权史载修正表.csv`（列同上）：只收应用 `dingshuo_exceptions.csv` 中「政权：历名」各条之后与纯推步不同之岁，
列整岁各月（2026-11-24 共 9 岁：北魏/西魏/北周/隋 562、564、567、571、580，金 1162、1174、1178，辽 1030）。
`scripts/calendar_data/gaiyuan_date.py` 的 `regime_month_span` 以修正表整岁覆盖本表，即**当时实际行用的历日**，给史书记录定日期
（`zhi_star_records.py` 纪日与天象记录的 jdn、in_month，`record_date_shift.py`）；判别「推步」一家的脚本直接读本表。
两者分开以免循环：例外条多据本纪而定，本纪检验不能拿修正后的历日去比本纪。

### 当时历本转录：`data/calendar/会天历_1256.csv`

《宝祐四年会天历》（宛委别藏影印清钞本，书影 `doc/references/calendar/[阮元辑]大宋宝祐四年会天历（宛委别藏）.pdf`）各月一日、大小与气节日期加时；核验见 `scripts/calendar_data/check_huitian_1256.py`。

### 月序改制：`data/calendar/month_label_reforms.csv`

由 `scripts/calendar_data/build_month_label_reforms.py` 按史志规则从实历朔日表生成；只列当时月名与建寅月名不同的月份。
Rust 侧 `calendar::month_labels`，Python 侧 `scripts/calendar_data/gaiyuan_date.py` 的 `table_month`。规则与史料见
`doc/calendar/historical-calendar.md`「月序改制」。

| 列名 | 含义 |
|------|------|
| regime | 政权（新、魏、武周、唐） |
| period | 时期名，如「魏景初建丑」 |
| table_lunar_year, table_lunar_month, table_is_leap | 实历朔日表中的月（建寅） |
| label_year | 当时名义岁（天文纪年，按该政权岁首） |
| label_month | 当时月名：正月…十二月、腊月、一月、后十二月、建子月…建巳月 |
| label_is_leap | 是否闰月 |

### 年号单独表：`vendor/calendar/chinese_calendar/年号表.csv`（6 列基础 + 改元 2 列）

| 列名 | 含义 |
|------|------|
| lunar_year | 农历年 |
| has_gaiyuan | 是否改元年（1=该年多个年号，0=单一年号） |
| regime_simp | 政权（简体），如 汉、魏、五代、后梁、宋 |
| emperor_simp | 帝号/庙号（简体），如 武帝、后梁太祖、太祖（不含政权前缀） |
| emperor_name | 仅 `era_names_merged.csv`：君主本名，来自 `emperor_personal_names.csv`（整理表，帝号相同者按政权区分，帝号为空者按年号匹配）；帝号已带括号本名的行留空。合写的帝号用 `/` 分隔本名 |
| era_name_simp | 年号名（简体），如 元封、元凤、开平 |
| era_year_simp | 年数（简体），如 五年、元年、四年 |
| gaiyuan_prev_era_name_simp | 改元前年号名（仅改元年有值），如 始元 |
| gaiyuan_prev_era_year_simp | 改元前年数（仅改元年有值），如 七年 |

**无繁体、无合并字段**。改元年时主年号取当年新号（如 元凤元年），改元前列存旧号（如 始元七年）；展示格式：**政权 · 帝号 改元前年号年数/当年年号年数 月日**（如 汉 · 昭帝 始元七年/元凤元年 正月…）。非改元年仅用主年号。  
**说明**：各政权朔闰与历法由**推步**计算（见 [doc/calendar/push-algorithms.md](../../doc/calendar/push-algorithms.md)）；张表年号按年体现中原政权更替。从带 era_simp 的源表生成本表见 `scripts/calendar_data/refactor_era_names_csv.mjs`；裁成 6/8 列见 `scripts/calendar_data/era_names_to_base_csv.mjs`。**补全与校勘**见 [SOURCES_era_regime.md](SOURCES_era_regime.md)。历法名、治历者、岁实及成历之年与公元对照见 [历法通志_README.md](../../vendor/calendar/lifa_tongzhi/历法通志_README.md)（摘自朱文鑫《历法通志》）。

### 改元候选表：`vendor/calendar/chinese_calendar/改元候选表.csv` / `.json`

仅包含 `年号表.csv` 中 `has_gaiyuan=1` 的年份（一年内发生改元、存在多个年号），便于直接查"一年多号"的年份，列为：

| 列名 | 含义 |
|------|------|
| lunar_year | 农历年 |
| era_trad | 年号（繁体），改元前/改元后年号以 `/` 连接，如"(漢昭帝始元七年/元鳳元年)" |
| era_simp | 年号（简体），格式同上 |

**注意**：本表（以及 `年号表.csv`）仅包含**某农历年对应哪个/哪些年号**，**不包含改元发生的具体日期**——即无法从本数据得知"哪天"改元。若要精确到「哪天改元」，需另查：

1. **历日文献**：《三千五百年历日天象》（张培瑜等）等朔闰表 + 史书改元记载；历日简牍、大统历日汇编等原始历书。
2. **纪年/年号工具**：[中研院两千年中西历转换](http://sinocal.sinica.edu.tw/)（可查某日对应的年号）、[上海图书馆·中国历史纪年表](https://data.library.sh.cn/dynasty/main)、李崇智《中国历代年号考》、邓洪波《东亚历史年表》等。
3. **史书与考证**：改元多记载在正史本纪、实录中，具体日期需按儒略历/格里高利历与农历对照后逐条核对。

### JSON 文件

朔日、年号均为同结构对象数组，便于程序读取。

## 重新生成

需先克隆 ChineseCalendar 仓库，再执行：

```bash
# 克隆源仓库（若尚未克隆）
git clone https://github.com/ytliu0/ChineseCalendar.git /tmp/ChineseCalendar

# 指定数据文件路径并运行提取脚本
CALENDAR_DATA_PATH=/tmp/ChineseCalendar/src/calendarData.js node scripts/calendar_data/extract_shuori_from_chinese_calendar.js
```

也可将 ChineseCalendar 放在本项目旁目录 `ChineseCalendar/`，不设置环境变量直接运行上述 `node` 命令（脚本会默认查找 `../ChineseCalendar/src/calendarData.js`）。

## 相关代码实现

本仓库 Rust 核心库中解析、使用这两张表的**实历模块**与**年号模块**，其接口、设计原则与用法见
[doc/calendar/historical-calendar.md](../../doc/calendar/historical-calendar.md)，不在本文重复。


## 本纪纪日（`本纪纪日/<书>.csv`）

`scripts/calendar_data/qinhan_eval/zhi_star_records.py` 的纪日模式（`date_sections`，每卷指定政权）从本纪抽取带日干支的记事日期：
《三国志》（`sanguozhi`）、《晋书》（`jinshu_benji`）、《宋书》（`songshu_benji`）、《南齐书》（`nanqishu_benji`）、《梁书》（`liangshu_benji`）、
《陈书》（`chenshu_benji`）、《魏书》（`weishu_benji`）、《北齐书》（`beiqishu_benji`）、《周书》（`zhoushu_benji`）、《隋书》（`suishu_benji`）、
《旧唐书》（`jiutangshu_benji`）、《新唐书》（`xintangshu_benji`）、《旧五代史》（`jiuwudaishi_benji`）、《新五代史》（`xinwudaishi_benji`）、
《宋史》（`songshi_benji`）、《辽史》（`liaoshi_benji`）、《金史》（`jinshi_benji`）、《元史》（`yuanshi_benji`）、《明史》（`mingshi_benji`）。另有《北史》本纪（`beishi_benji`，卷一至十一，2026-11-22 加，按段分北魏、西魏、东魏、北齐、北周、隋，作北朝诸国本史之他书对照）。
列：regime、era、year_in_era、year（天文纪年）、month（所记月序，闰月前加「闰」）、month_name、leap、ganzhi、calendar（该政权所用历表）、
in_month（日干支在该历所记之月）、jdn、julian、position（原文明书「朔」者为「朔」）、buzi（1 = 其「朔」为点校本补字「干支〔朔〕」，原文无朔，
不作明书朔日；目前只《元史》有，73 条；text 中保留「〔朔〕」）、text。其余各书暂无此列，读者按缺列作 0。`<书>_閏月.csv` 记本纪「閏月」及其前所记之月
（leap_after）。用于 `scripts/calendar_data/discriminating_records.py` 以一手日期检验张表与各推步表（结论见 `doc/calendar/push-algorithms.md`
§3.3—3.6），及 `scripts/calendar_data/verify_benji_rili.py` 以明书朔日与閏月位置核验张表（见下）。本纪月份更替常不书，in_month = 0 者多为此，
非历表之误（在各表下同样不在月）；《旧唐书》本纪略书月份尤多。推步政权之年 calendar 为「推步:政权」，jdn、in_month 按当时行用之历
（推步主表叠加史载修正表，见上「推步政权朔日」）。《三国志》吴、蜀两书（`sanguozhi_wushu`、`sanguozhi_shushu`）及其閏月表
（`sanguozhi_wushu_閏月.csv`，2026-11-24 起）由 `scripts/calendar_data/sanguo_shiliuguo_jiri.py` 另抽；`sanguozhi` 只含魏纪（卷一至四）。

## 张表核验（`benji_shuo_check.csv`、`benji_leap_check.csv`、`benji_shuo_sky.csv`、`benji_shuo_baseline.csv`）

- `benji_shuo_check.csv`：本纪明书朔日逐条（书、朝代、政权、年、纪年、月、本纪朔、张表〔合或差几日〕、张表朔/本纪朔 JDN、类〔朔差一二日、
  差一月、其他〕、日食、本项目推步、上游推步、原文、旁证〔他书同月记日落在张表该月/本纪朔起 30 日内者〕、他书同记）。
- `benji_leap_check.csv`：本纪「閏月」位置与张表闰位（合、略书相容、矛盾）。
- `benji_shuo_sky.csv`：朔差一二日者的实际合朔（DE441，都城地方平时）与判定；`benji_shuo_baseline.csv`：相合者朔日与合朔日之差的分布
  （唐代朔在合朔次日者为进朔）。
- 由 `verify_benji_rili.py`、`scripts/phenomena/benji_shuo_sky.py` 生成，`benji_checks_to_md.py` 汇为
  `doc/calendar/benji-checks.md`；方法与结论见 `doc/calendar/historical-calendar.md`「以本纪核验历日」。
- `benji_qita_kaozheng_notes.csv`（人工）：「其他」类逐条判语（书、年、月、本纪朔、判、按语）；`benji_qita_kaozheng.csv`（生成）：
  合并机械所列可能之解（一字误、年月误、月内日、同书同月他条、合邻年）与判语，`scripts/calendar_data/benji_qita_kaozheng.py` 生成，
  并写 `doc/calendar/benji-qita-kaozheng.md`。


## 敦煌历日（`敦煌历日.csv`）

敦煌出土北魏太平真君十一年、十二年（450、451）历日逐月（月大小、朔干支、建除、历注节气），据邓文宽《敦煌天文历法文献辑校》（1996）
书页 101—103 录文转录（原卷敦煌研究院藏；451 年十至十二月原卷残缺，据苏、刘两钞本补）。实物历日，为当时行用之历的一手证据。
比对见 `scripts/calendar_data/check_dunhuang_calendar.py` 与 `doc/calendar/push-algorithms.md` §3.5。

## 敦煌历日比较表（`敦煌历日_比较表.csv`、`dunhuang_vs_main.csv`）

邓文宽《敦煌天文历法文献辑校》（1996）附录一「中原曆、敦煌具注曆日比較表」逐格转录：北魏 450—451 与唐元和三年（808）至宋淳化四年
（993）共 35 年、447 行（书页 701—735，PDF 页 = 书页 + 36）。列：文书、纪年、公元、行月序（中原曆月序）、中原大小、中原朔、敦煌月序
（与中原不同时）、敦煌大小、敦煌朔、二历相差、备注、书页；原书括号格（据残历条件推算）照录括号，「?」为月大小不明。中原曆一栏据陈垣
《廿史朔闰表》（复原），与张表逐格全合；敦煌曆一栏为出土历日（当地自造之历）。`scripts/calendar_data/check_dunhuang_comparison.py`
自校（月大小与相邻朔差全合）并写 `dunhuang_vs_main.csv`（敦煌有据之月与张表逐月日差），汇入 `doc/calendar/benji-checks.md` 第三节。

## 敦煌朔日表（`敦煌朔日表.csv`）

「敦煌」政权（吐蕃、归义军时期当地自造之历）有据之月，供 `rust/core/src/calendar/dunhuang.rs` 读入（wasm 内嵌），由
`scripts/calendar_data/build_dunhuang_shuori.py` 自 `敦煌历日_比较表.csv` 生成：敦煌曆一栏有朔之格 254 月（原件 144、原书括号推算 110）；
另并入《俄藏敦煌文獻》补录 `dunhuang_ezang.csv` 定年独立于朔之月 4 月并补 1 月大小（Дх.01454＋02418V，945 年八至十二月；据朔推定之件不收），共 258 月，
808—994 年；450、451 年北魏历日不入（属北魏推步政权）。出土历日是实物，属资料可靠性第 1 级；括号格是原书据该件残历条件推得。
无据之月怎样补（退回主序列历日 / 只认有据）在第 4 层 `lifa::DunhuangFallback`，规则、纪年与逐条检验见 `doc/calendar/dunhuang-calendar.md`。
`#` 起首为注释行。前 8 列与 `推步政权朔日表.csv` 同式：

| 列名 | 含义 |
|------|------|
| regime | 敦煌 |
| calendar | 吐蕃时期敦煌历 / 归义军时期敦煌历 |
| gregorian_year, gregorian_month, gregorian_day | 朔日（民用历：儒略历）。比较表只有干支，取同行中原曆朔（即张表）前后 3 日内同干支之日 |
| lunar_year, lunar_month, is_leap | 敦煌历自身的岁、月（建寅）、闰否（比较表「敦煌月序」有字者从之；926 年「上年閏十二月」行为敦煌 926 年正月） |
| 朔干支 | 原书敦煌朔 |
| 朔依据 | 原件 / 推算（原书括号格） |
| 月日数, 大小依据 | 30 / 29 / 空（原书「?」）；原件 / 推算 |
| 文书, 文书纪年, 文书岁, 书页 | 文书编号、原书定名（归义军各件多照原件历首，吐蕃各件为拟题）、该件历日本岁（「表列次年正月」行记前一岁）、比较表书页（俄藏补录记「俄敦册/页」）；一月见于两件者以「；」并列 |

检验产物：`dunhuang_shuori_check.csv`（比较表每格换算重现，`rust/core/examples/dunhuang_check.rs`）、`dunhuang_years.csv`（各岁纪年与闰月，同上）、
`dunhuang_fallback_check.csv`（原件之月与张表、实际合朔比较，`scripts/phenomena/dunhuang_fallback_check.py`）。

## 平气参数表 `pingqi_lifa.csv`

按当时行用历推算平气的参数（`rust/core/src/calendar/pingqi.rs` 以 `include_str!` 读入）。每部历一行：

| 列 | 含义 |
|---|---|
| id、历名 | 历的标识与名称 |
| 行用起、行用止 | 张表一线行用的公元年（天文纪年，含两端），各行不得重叠 |
| 日法 | 一日的分数 |
| 岁实分 | 岁实（以日法为一日的分数） |
| 基准岁、基准冬至大余、基准冬至小余 | 基准岁的天正冬至（在公历基准岁前一年 12 月）：大余为甲子起算的日序，小余为夜半后的分 |
| 地方时经度 | 推步所据都城的东经（度） |
| 出处 | 律历志卷次与原文要点 |
| 核对 | 核对状态与说明 |

只收已据正史律历志核定的历；依据与检验见 `doc/folk/ganzhi-calendar.md`「平气」。

## 定朔诸历推步的核对数据

| 文件 | 生成 | 内容 |
|---|---|---|
| `dingshuo_reference.csv` | `scripts/calendar_data/export_dingshuo_reference.py` | 唐至明定朔诸历复原（Python）的定朔：历、日法、上元日序 → JDN 之差、冬至岁、自天正经朔起第 m 月、定朔分（精确分数）。每历隔 3 岁取样，供 `rust/core/src/calendar/dingshuo.rs` 逐月核对 |
| `dingshuo_song_tables.csv` | 同上 | 宋诸历日躔（气序、朏朒积、符号、定初率、日差）与月离表（日序、朏朒积、损益率；分段日为初数、初率、末率），自维基文库底本解析并经校改，Rust 内嵌读入 |
| `dingshuo_exceptions.csv` | 手录（依据见 `tang_shuo_kaozheng.csv`、`wudai_shuo_kaozheng.csv`、`song_shuo_kaozheng.csv`） | 定朔诸历史载例外：历、年、月、闰、调整后朔日 JDN 与干支、调整（进 / 不进 / 退 / 置闰）、依据。`dingshuo.rs` 排月时应用并核对 JDN；「有交不进朔」「正月有交令食在晦」2026-11-18 起按各历步交会推得（见 `jiaohui_reference.csv`），本表只留规则推不出之史载月。2026-11-22 起另有「类别」列（他书 / 本纪），并收分政权之修正（历名「政权：历名」，由 `push_calendar::regime_year_months` 在推步结果上应用，改朔或置闰；纯推步见 `regime_year_months_raw`） |
| `jiaohui_reference.csv` | `scripts/calendar_data/jiaohui.py` | 唐宋诸历入交定与日食判定（Python）：历、冬至岁、自天正经朔起第 m 月、入交定分（精确分数）、蚀、阴历、食甚、定用（宣明、宋诸历）。每历隔 3 岁取样，供 `dingshuo.rs` 测试 `jiaohui_matches_python_reference` 逐月核对 |
| `jiaohui_eclipse_check.csv` | `rust/core/examples/jiaohui_eclipse_check.rs` | 史载日食（新旧唐书、新旧五代史、宋史，同日合并）逐条：所在历之定朔、日出、入交定、去交、阴阳历、入食限、昼、术蚀、食甚、排月朔 |
| `jiaohui_jinshuo_months.csv` | 同上 | 各历入食限而过进朔限、或在正月之月：定朔、日出入、去交、术蚀、食甚、排月朔与张表、本纪、史载日食对照 |
| `jiaohui_options_eval.csv` | `rust/core/examples/jiaohui_options_eval.rs` | 交会规则各选项（`JiaoOptions`）逐历与张表同日数、本纪合数 |
| `beichao_regime_kaozheng.csv` | `scripts/calendar_data/beichao_regime_kaozheng.py` | 北朝诸国分政权推步之史书逐条考证（2026-11-22）：`regime_benji_check.csv` 中北魏/西魏/北周/隋、东魏/北齐推步不合、只合推步、只合张表之条，附类别（叙事顺序判「略书次月」等）与考证，另列抽取校改、史载修正之条 |
| `beichao_shuo_kaozheng.csv` | 手录 | 北朝、隋本纪明书朔日推步不合之条与北周 559—565 年闰位逐条考证：历、年、月、闰、本纪朔、推步朔、张表朔、上游朔、证据出处、原文、结论（见 `doc/calendar/push-algorithms.md` §3.7） |
| `beichao_muzhi_shuo.csv` | 《新出魏晋南北朝墓志疏证》、《西安碑林博物馆新藏墓志汇编》上册、《长安新出墓志》、《洛阳新获墓志续编》扫描本 RapidOCR（2026-11-29、30） | 北朝（北魏、东魏、北齐、西魏、北周、后秦、后燕）与隋行开皇历而主序列仍为陈历之年（581—589）墓志所书月朔 68 条：件、政权、年号年、公元年、月、闰、朔、日序核对、原文、出处（PDF 页序）、注（岁次与年不合者注明）。主序列此时为南朝历，不入主序列检验；转录备分政权历检验 |
| `liaoshi_shuokao.csv` | 看图转录（2026-11-21） | 《辽史·历象志下·朔考》表：年、月、闰、朔、出处（儼、大任、宋、梁、唐、晉、漢、周、高麗）、推步朔（辽宣明 947—1087）、张表朔、合推步、合张表、注（表内異誤与本项目核读）；907—1003 年全录，1004 年起只录辽出处与異误之格 |
| `joseon_vs_qing_check.csv` | `scripts/calendar_data/joseon_qing_check.py` | 《朝鲜王朝实录》1654—1720 年直书朔日与清新法复原、张表逐月比较，附北京、汉阳平合朔时刻与日差（检验朝鲜不加里差） |
| `liaoshi_runkao.csv` | 看图转录（2026-11-21） | 《辽史·历象志中·閏考》表逐格：年、纪年、闰月、来源（儼、大任、宋、高麗、唐、晉、梁）、注（表内小注、「異」）、校勘（点校本校勘记与本项目核对） |
| `liao_shike_shuo.csv` | OCR 抽取 + 图像核读（2026-11-18） | 辽代刻石朔日（向南《辽代石刻文编》《辽代石刻文续编》录文）：书、书页（印刷页码）、年、纪年、月、石刻朔（「(推)」为由某日干支倒推）、辽推步朔（宣明，947—1087）、张表朔、合推步、合张表、核读（不合两表者看原页图像所下结论）、原文（OCR，未核读者或有误字） |
| `benji_shuo_errata.csv` | 手录（2026-11-21） | 本纪明书朔日已考为讹误者（书、年、月、本纪朔、改正、依据）；主序列逐历检验跳过，另计「已考讹不计」。存疑未定者不入 |
| `tongjian_mulu_807_821.csv` | 转录（2026-11-21） | 司马光《资治通鉴目录》（朔闰据刘羲叟《长历》）807—821 年朔闰栏，维基共享资源 SSID-12318604 卷22-24 PDF 看图转录，按「未列之月 = 上月 + 30 日」展开，逐月对照张表、正元推步（代推观象）与新旧唐书本纪明书朔；`scripts/calendar_data/tongjian_mulu_guanxiang.py` 生成 |
| `tongjian_mulu_shuo.csv` | 看图转录（2026-11-25，维基共享资源 SSID-12318597—12318606 扫描本，裁图 `scripts/calendar_data/tongjian_mulu_crop.py`） | 《资治通鉴目录》卷二至三十朔闰栏逐岁一行（汉初前 206—前 104 殷历、颛顼历两行，国列记「殷曆」「顓頊曆」，夏正月序；前 104—959 主序列连续；「读法」列分独立/参照，参照岁对照张表核读、不作独立证据；南北朝按目录所标国分行，「国」列）：年、岁次、卷、文件、PDF页、朔闰原文、校读（干支接不上者按前后月推定）、附注；807—821 沿用上表。`scripts/calendar_data/tongjian_mulu_check.py` 展开逐月并对张表、主序列推步与本纪，生成 `doc/calendar/tongjian-mulu-checks.md`。刘羲叟《长历》为宋人推排，只作对照 |
| `lirui_buxiu_constants.csv` | 转录（2026-11-21） | 清李锐《补修宋奉元术》《补修宋占天术》步气朔常数（积年、日法、岁周、朔实等）与原文，附自洽检验说明；《元史》卷五十三所列积年有讹 |
| `hanshu_qinhan_benji.csv` | 转录（2026-11-22） | 《汉书》本纪卷一至卷六（高帝至太初元年四月）「某月某干支」纪日 81 条（书朔、晦 18），维基文库底本；纪年年（建亥）换为夏正年月（十至十二月属上一夏正年，后九月记闰九月）；`scripts/calendar_data/qinhan_eval/hanshu_benji_records.py` 生成 |
| `xixia_song_shuorun.csv` | 转录（2026-11-22） | 彭向前《俄藏西夏历日文献整理研究》（2018）「西夏历与宋历朔闰对照表（1120—1207）」书页 469—514，1088 月：宋历与西夏历月序、大小、朔日、二历异同、文献；宋朔JDN 取张表，夏朔JDN 由干支差推得；「核」列注看图补录与书误。`scripts/calendar_data/xixia_songli_table.py`（OCR 后按坐标还原） |
| `baoshan_records.csv` | 转录（2026-11-22） | 包山楚简纪日：明书「月名 + 干支之日」者自维基文库录文抽出并依原书校改（脚本 FIX 表注页码），所䛠名单取 baoshan_suofu.csv；同岁同月同干支只留一条；岁名与《包山楚墓》系年（致胙之岁 sui_year 记 zhi，逐年扫描），系年不明之岁记 ?；`scripts/calendar_data/baoshan_check.py` 生成 |
| `shuihudi_records.csv`、`shuihudi_check.csv` | 转录（2026-11-25，《睡虎地秦墓竹简》文物出版社 1990，逐条对书页）；检验由 `scripts/calendar_data/shuihudi_check.py` 生成 | 睡虎地秦简《编年记》《语书》、《为吏之道》附魏律明书年月日（或朔、后九月）纪日 10 条；检验表为逐条 × 颛顼历与汉传六历（两种闰法），文档 `doc/calendar/shuihudi-checks.md` |
| `qin_phase_records.csv`、`qin_phase_check.csv` | 转录（2026-11-26）：《奏谳书》10 条逐字对书页、《序意》1 条、里耶 435 条（据东京外国语大学 AA 研《里耶秦簡（壹）索引稿》2021 曆日索引，4 牍对图版核）；检验由 `scripts/calendar_data/qin_phase_check.py` 生成 | 秦王政元年至始皇三十五年纪日，与睡虎地、岳麓《质日》、周家台合读，逐条求秦历平朔相位 δ（距颛顼历平朔，分）的约束窗口，按年按地求可行域与最少段数，文档 `doc/calendar/qin-phase-checks.md` |
| `baoshan_suofu.csv` | 转录（2026-11-22） | 包山楚简所䛠名单（简 162—196）纪日 170 条，据《包山楚简》（文物出版社 1991）释文书页 29—32 逐条转录：名单、月、干支、简；首简作「归胙」，属归胙之岁（维基文库录文误作「致」） |
| `baoshan_check.csv` | 检验（2026-11-22） | 包山纪日对汉传六历、颛顼历，按楚正月当夏正某月、系年平移各假设的合数；同上脚本 |
| `xincai_records.csv` | 转录（2026-11-22） | 新蔡葛陵楚简明书「岁名 + 月名 + 干支之日」纪日 31 条，据《新蔡葛陵楚墓》（大象出版社 2003）附录一释文书页 186—231 逐条转录：岁、月序、月、干支、简号、书页、注（岁名残补等）；`scripts/calendar_data/xincai_check.py` 检验 |
| `guliuli_months_350_300.csv` | 推步（2026-11-22） | 前 341—前 300 年汉传六历（年终闰、无中气闰）与颛顼历逐月朔，月序换为夏正编号；`rust/core/examples/guliuli_months_export.rs` 导出 |
| `qinhan_benji_check.csv` | 检验（2026-11-22） | 上表逐条对主序列推步（秦汉初实用历推步 `calendar::qinhan_shiyong`，同日起；此前为颛顼历推步 `calendar::zhuanxu`）与李忠林复原历（`calendar::qinhan_restore`）：该月朔、合否（书朔须恰为朔日，书晦须为末日，余者在月内）；「实物合」：该年有出土历谱整年时对实物之合否（0 者不计入推步、复原之比较）；`rust/core/examples/main_series_reckoning_eval.rs` 生成 |
| `qinhan_shiwu_months.csv` | 看图转录（2026-11-22） | 秦汉初出土历日逐月朔：来源（岳麓秦简《质日》、周家台秦简《历谱》、张家山汉简《历谱》、里耶秦简纪年文书、转引张培瑜表 3-19/3-20）、纪年、年（建亥年，天文纪年）、月、闰（後九月）、朔干支、大小、依据（书/推/补）、简号、书页、注（原文与歧异）；文件头注明各书版本与 PDF 页对应。成谱之年拼夏正整年作实物历日（`calendar::artifacts`），全部条目定 `calendar::qinhan_shiyong` 合朔改正并逐月检验（`rust/core/examples/qinhan_shiwu_check.rs` → `doc/calendar/qinhan-shiwu-checks.md`）；岳麓、周家台两种 2026-11-25 已对原书图版逐格复核（岳麓书页 177—185，周家台书页 93—104），年终月大小与次年十月朔不衔接者两处见注列 |
| `hujiacaochang_li_months.csv` | 岳冠林、张淑一《新出胡家草场墓地历日简与汉初历法》表 1（书页 85，2026-11-30 对图转录） | 荆州胡家草场汉墓竹简《历》（文帝后元元年预推百年历）已刊 12 年 151 月：简号、序数年、年（建亥年）、月、闰、朔干支、殷历朔与小余（该文复原，只作对照）、用途（证据 = 太初改历前 7 年，已转引入 `qinhan_shiwu_months.csv`、`dangshi_wenzi_shuo.csv`；预推 = 改历后 5 年，只约束 δ）。考辨见 `doc/calendar/qin-han-calendar-evaluation.md` |
| `lost_proxy_eval.csv`、`lost_proxy_detail.csv` | `rust/core/examples/lost_proxy_eval.rs` | 术不传之段（观象 807—821、奉元 1075—1093、占天 1103—1105、淳祐 1252、会天 1253—1270、本天 1277—1279）诸代推候选与张表：本纪明书朔、本纪閏月、本纪纪日在月、实物逐项汇总与不同之条 |
| `dunhuang_tuban_check.csv` | 人工读图（《法藏敦煌西域文献》图版） | 敦煌历日比较表伯希和诸件图版核对（2026-11-23）：文书、公元、法藏册、书页、图版所见、未见月、结论、备注；`scripts/calendar_data/dunhuang_tuban_check.py` 逐格生成 `doc/calendar/dunhuang-tuban-checks.md` |
| `dunhuang_tuban_check_stein.csv` | 人工读图（IDP 大英图书馆藏卷 IIIF 图像，data.idp.bl.uk） | 敦煌历日比较表斯坦因诸件图版核对（2026-11-25）：文书、公元、IDP 编号、IDP 记录号、图幅、图版所见、仅大小月、未见月、结论、备注；与伯希和表同由 `scripts/calendar_data/dunhuang_tuban_check.py` 逐格生成 `doc/calendar/dunhuang-tuban-checks.md` |
| `s0612_runyue.csv` | 人工录入（邓文宽 1996 下编第三三件书页 523—527 录文；原卷列据《英藏敦煌文献》第 2 卷书页 73 图版，2026-11-26） | 斯0612 历序「六十相屬宫宿法」919—978 年逐年閏月（2026-11-23）：岁、干支、年号、公历年、閏月（录文，空 = 未书閏）、书页、原卷（图版所见閏月，「无」= 不书閏，空 = 未逐岁看图）、原卷注；`cargo run --example s0612_runyue_check` 原卷优先、空则取录文，与张表、主序列比较，录文异读另列 |
| `zoumalou_jiri.csv` | 人工核对（候选由 `scripts/calendar_data/zoumalou_shuo_check.py candidates` 从 OCR 抽出） | 长沙走马楼吴简纪日（2026-11-22）：册、书页、简号、年号、年（公历）、月、闰、日、干支、朔干支、原文、核对、备注；`check` 读核对=1 之行与吴推步、魏历比较，生成 `doc/calendar/zoumalou-checks.md` |
| `zoumalou_months.csv` | `scripts/calendar_data/zoumalou_shuo_check.py check` | 走马楼吴简逐月（2026-11-27）：年、月、闰、吴推步朔、张表朔、简文朔（；分隔）、简（；分隔，与简文朔一一对应）、分类、注；`rust/core/examples/regime_benji_eval.rs` 读入作吴月 B 级证据，并入 `regime_benji_months.csv`（推步、张表朔须与该程序所推相同） |
| `regime_zhi_check.csv` | `rust/core/examples/regime_benji_eval.rs` | 分政权推步之天文志逐条检验（2026-11-27）：《魏书》《隋书》《金史》天文志凌犯与日月食纪日（`data/phenomena/<书>_star_records.csv`、`_solar_eclipses.csv`、`_lunar_eclipses.csv`），列同 `regime_benji_check.csv`，书名记 `<书>_zhi` |
| `gaochang_630.csv` | 人工录自邓文宽《吐鲁番新出〈高昌延寿七年（630）历日〉考》表一与正文 | 高昌延寿七年残历各月朔（2026-11-24）：年、月、闰、朔干支、依据（残历 / 墓表 / 推拟）、书页；`scripts/calendar_data/gaochang_630_check.py` 与张表、高昌历推步（`推步政权朔日表.csv` 之高昌）、玄始外推比较 |
| `tulufan_jiri.csv` | 人工录自《吐鲁番出土文书》图录本壹—叁册释文（OCR 漏检者逐件看图）与王素《吐鲁番出土高昌文献编年》注引墓表（2026-11-25） | 吐鲁番文书、墓表纪日 209 条（计入 196；2026-11-26 据《吐鲁番出土砖志集注》补录）：编号、政权、年号、年、公元、月、闰、日、干支、朔干支、岁干支、原文、文书名、册、页、文书编号、核对、计入、备注；册 = 王素者取自王素 1997 注。`scripts/calendar_data/tulufan_jiri_check.py` 对高昌历推步（`推步政权朔日表.csv` 之高昌，分类之「推步」一家；脚本以同参数重算并逐月比对）、玄始、北朝诸历外推与张表，并求历元差 δ 可行域与敏感性，生成 `doc/calendar/tulufan-jiri-checks.md` |
| `chutu_rili_shuo.csv` | 人工录自邓文宽《敦煌吐鲁番天文历法研究》诸篇 | 吐鲁番、黑城出土唐宋历日残件所示月朔（2026-11-24）：件、年、月、闰、朔干支、依据（原印 / 推得）、所据原文、定年所据、书页；`rust/core/examples/chutu_rili_check.rs` 比较 |
| `exceptions_raw_diffs.csv` | `scripts/calendar_data/exceptions_raw_diffs.py` 生成 | 史载例外表（进、不进、退）改正前推步与现行不同之月：历、年、月、现推步朔、改正前推步朔、张表朔、分类、证据等级；供 `rili_credibility.py`，例外表或排月规则改后须重跑 |
| `gaoli_xuanming_lou.csv` | 《高麗史》卷五十《曆志一》（维基文库录文，2026-11-30，未对图版） | 宣明历步晷漏：二十四定气屈申数、夜半漏刻分，录文与校值；核宣明进朔限用，见 `doc/calendar/calendar-compendium.md` 宣明「进朔」 |
| `main_series_month_strata.csv` | `scripts/calendar_data/month_strata.py` 生成 | 主序列逐月距界分层（2026-11-29）：历、年、月、推步朔JDN、依据（平朔 / 实际合朔 / —）、时刻（距推步朔日子夜之时）、距界、层（临界 / 远界 / 不分）；`rili_credibility.py` 据以分层估计 |
| `dangshi_wenzi_shuo.csv` | 浙大「中国历代墓志数据库」录文检索；既有考证表（`tang_shuo_kaozheng.csv`、`dingshuo_exceptions.csv`、`dingshuo_zhangbiao_notes.csv`）所引当时文字转录 | 当时文字（墓志、碑、塔铭、册文、题记，B 级）所书月朔（2026-11-28）：件、年、月、闰（建寅表月，武周周正已换算）、朔干支、出处、原文、日序核对、年号；只收年号年紧接日期之条。2026-11-29 补东汉碑刻九件（《隶释》《隶续》）、《全宋文》（检索版数据库 qsw.mdb 逐篇抽取，521 条，规则同全唐文）；《唐代墓志汇编》（周绍良主编，上海古籍 1992，扫描本整页 OCR，282 条）、《新出魏晋南北朝墓志疏证》（罗新、叶炜，中华书局 2005，扫描本 OCR，晋、南朝与隋灭陈后之志 28 条；隋灭陈前主序列为陈历，隋志不收）。《全唐文补遗》第 1—7 辑（吴钢主编，三秦出版社，扫描本 OCR，581 条，按辑分记；与唐志汇编、全唐文或有重出）。《全唐文新编》第五部五册（周绍良主编，吉林文史 2000，新增墓志集中之部，扫描本 OCR，230 条，按册分记），其中开元六年八月壬戌朔、开元九年八月丙子朔二条对图核实，证张表误；《唐研究》第 1—13 卷、《唐史论丛》第 1—19 辑所附墓志录文（OCR 与知网文字层，49 条）；《长安新出墓志》（西安市长安博物馆编，文物出版社 2011，扫描本 OCR，28 条，其中 18 条年号残损、自动抽取未得，人工核读补收；隋开皇九年一条移入 `beichao_muzhi_shuo.csv`）、《西安碑林博物馆新藏墓志汇编》（赵力光主编，线装书局 2007，三册扫描本 OCR，件名分册，103 条，其中 43 条年号残损、岁次写法特殊或「其年」承前，人工核读补收；所收不合两家之条已对录文图版；人工核读之条以朔合一家为定年条件之一，偏向相合）、《洛阳新获墓志续编》（乔栋、李献奇、史家珍编，科学出版社 2008，后附录文扫描本 OCR，57 条，其中 20 条人工核读补收；编者按语所引朔闰表不收）。`main_series_reckoning_eval` 读入：两家相同之月一件即为证，互异之月为硬据；B 级压过史书 |
| `shilu_huiyao_shuo.csv` | 维基文库《宋太宗實錄》残本、《宋史全文》（四库本）、《宋會要輯稿》；查古诗词网《續資治通鑑長編》《唐會要》录文 | 实录、会要等当朝或近时所修之书（C 级；《宋史全文》E 级）所书月首「某月某某朔」（2026-11-28）：年、月、闰、朔、书、卷、原句、备注、等级。长编按卷首起讫时间定年，转引他年、小注内、同月互异、朔距异常之条不收；唐会要按朔前最近年号年定年。`main_series_reckoning_eval`、`dingshuo_zhangbiao_diffs`、`tongwu_causes.py` 读入：互异之月为硬据（E 级须异源两条），相同之月一条即为证 |
| `yinwan_lipu.csv` | 人工录自《尹湾汉墓简牍》释文（书页 133—134、144—145） | 尹湾六号汉墓元延元年全年历谱、元延三年五月历谱、元延二年日记六单月（2026-11-24、11-25）：件、年、月、闰、大小、朔干支、书页；`scripts/calendar_data/hanjian_shuo_check.py lipu` 比较 |
| `hanjian_jiri.csv` | `scripts/calendar_data/hanjian_shuo_check.py candidates` 从 OCR 抽出，不合者对图人工核对 | 居延汉简、居延新简、敦煌汉简等（甘肃省卷）公文书「某年某月某干支朔」（2026-11-25，451 条，含肩水金关释文 49 条、悬泉汉简 92 条（书列「悬泉汉简」，册列「敦煌悬泉汉简释粹」「悬泉汉简研究」；横排 OCR 相邻两行拼接以接跨行日期；同简异本异读者另一本之行核对记「重出」，列出不计）；`candidates-text` 子命令从纯文本录文抽取；2026-11-29 补肩水金关（贰）至（伍）下册释文 OCR 229 条，不合者对图；长沙五一广场东汉简 45 条，据五一廣場東漢簡牘研究會譯注稿、《五一广场东汉简牍册书复原研究》与中西书局本（壹）（贰）（柒）（捌）扫描 OCR）：书、册、PDF页、集成编号（未填）、年号、年、闰、月、朔干支、原文（OCR 文本）、核对（OCR合 / 图）、图读、备注；`check` 子命令比较 |
| `liaojin_regime_kaozheng.csv` | `scripts/calendar_data/liaojin_regime_kaozheng.py`（人工考证写在脚本中；输入 `regime_benji_check.csv`、`推步政权朔日表.csv`、`liao_shuo_kaozheng.csv`） | 辽金分政权推步之史书检验逐条考证：书、政权、年、月（本纪纪日月列）、干支、位置、推步之历、推步月首、合推步、张表月首、合张表、类、处置（改月 / 不计 由 `rust/core/examples/regime_benji_eval.rs` 读入；已入例外表；存）、改作、判、原文；另记《金史》抽取改字 |
| `main_series_reckoning_eval.csv` | `rust/core/examples/main_series_reckoning_eval.rs` | 主序列逐历：月数、与张表同日之月、闰位不同之岁、本纪明书朔日条数、合推步、合张表、只合其一 |
| `main_series_reckoning_benji.csv` | 同上 | 推步与张表不同、或本纪只合其一之条 |
