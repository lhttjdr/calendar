"""当时文字表去偏检验之筛选：从 dangshi_wenzi_shuo.csv 剔除人工核读（及胡家草场《历》）之条，写到指定文件。

用法：python3 scripts/calendar_data/wenzi_bias_filter.py <情景> <原表> <逐月表> <输出>
情景：base 不剔；dropall 剔全部人工核读；dropok 只剔合推步的人工核读（留不合者，最不利）；dropok_hj 再剔胡家草场《历》。
须在独立工作树中用（输出会覆盖该树的当时文字表），其后重跑 dingshuo_zhangbiao_diffs、main_series_reckoning_eval（各两遍）、
tongwu_causes、rili_credibility。结果见 doc/calendar/tongwu-review.md。
"""
import csv,sys,io
sc,wz,mm,out=sys.argv[1:]
M={(r["年"],r["月"]):r for r in csv.DictReader(open(mm))}
L=open(wz).read().splitlines(True);o=[];hdr=None;drop=[0,0]
for l in L:
    if l.startswith("#"): o.append(l);continue
    r=next(csv.reader([l]))
    if hdr is None: hdr=r;o.append(l);continue
    d=dict(zip(hdr,r)); man="人工核读" in l; hj="胡家草场" in d["件"]
    if len(r)!=len(hdr): print("列数异",l[:60])
    m=M.get((d["年"],("闰" if d["闰"]=="1" else "")+d["月"])); ok=bool(m and m["推步朔"]==d["朔"])
    if man and (sc=="dropall" or (sc.startswith("dropok") and ok)): drop[0]+=1;continue
    if hj and sc=="dropok_hj": drop[1]+=1;continue
    o.append(l)
open(out,"w").write("".join(o));print(sc,"剔人工",drop[0],"胡",drop[1])
