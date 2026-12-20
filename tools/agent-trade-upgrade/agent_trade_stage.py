"""Read-only legacy extraction and review build. Never updates a GitHub repository."""
from __future__ import annotations
import argparse, collections, datetime as dt, hashlib, json, math, pathlib, re, shutil, sys

EXPECTED_BLOB = "1d33742a5875f57d41ed2b1a94daa4d7655296ca"
VERSION = "1.0.0"
HERE = pathlib.Path(__file__).resolve().parent
PAT = re.compile(r'^([HS])\(("(?:[^"\\]|\\.)*"),("(?:[^"\\]|\\.)*")(?:,("(?:[^"\\]|\\.)*"))?\);?\s*$', re.M)
CODE = re.compile(r"^[0-9A-Za-z]{2,12}$")
WIDTH = {"ohlcv": 5, "f": 3, "m": 2, "rv": 1, "eps": 1}
FIELDS = {"ohlcv":["open","high","low","close","volume"],
          "f":["foreign_net","trust_net","dealer_net"],
          "m":["margin_balance","short_balance"],"rv":["revenue"],"eps":["eps"]}
UNIT = {"ohlcv":"TWD/share; legacy volume in lots per README; verify source",
        "f":"legacy lots; verify original source","m":"legacy lots; verify original source",
        "rv":"TWD 100 million per README","eps":"TWD/share (quarterly)"}
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def blob_sha(raw): return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
def json_write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+".tmp")
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    tmp.replace(path)
def date_key(key,kind):
    if kind=="rv":
        if re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])",key):return key
    elif kind=="eps":
        if re.fullmatch(r"\d{4}Q[1-4]",key):return key
    elif re.fullmatch(r"\d{4}-\d{2}-\d{2}",key):
        try:return dt.date.fromisoformat(key).isoformat()
        except ValueError:pass
    raise ValueError("Ambiguous or invalid date: "+key)
def number(x):
    if x=="":return None
    v=float(x)
    if not math.isfinite(v):raise ValueError("non-finite number")
    return v
def validate(kind,vs):
    if len(vs)!=WIDTH[kind]:raise ValueError("incorrect field count")
    if kind=="ohlcv":
        if any(x is None for x in vs):raise ValueError("missing OHLCV")
        o,h,l,c,v=vs
        if not (0<l<=min(o,c)<=max(o,c)<=h and v>=0):raise ValueError("invalid OHLCV")
    return vs
def extract(html):
    """Parse literals, not eval. Preserve legacy last-write values, flag conflicts."""
    data={}; stats=collections.defaultdict(collections.Counter)
    conflicts=[]; rejected=[]
    matches=list(PAT.finditer(html))
    expected=len(re.findall(r"^[HS]\(",html,re.M))
    if len(matches)!=expected:raise ValueError(f"Unparsed source calls: {expected-len(matches)}")
    for m in matches:
        match_type,a,b,c=m.groups()
        try:
            symbol=json.loads(a)
            kind="ohlcv" if match_type=="H" else json.loads(b)
            payload=json.loads(b if match_type=="H" else c)
            if not CODE.fullmatch(symbol) or kind not in WIDTH:
                raise ValueError("unexpected symbol/series")
        except (ValueError,TypeError) as e:
            raise ValueError("Cannot parse call at line "+str(html.count("\n",0,m.start())+1)) from e
        group=data.setdefault(symbol,{}).setdefault(kind,{})
        stats[kind]["calls"]+=1
        for row in payload.split(";"):
            if not row:continue
            stats[kind]["raw"]+=1
            key,*v=row.split(",")
            try: key=date_key(key,kind); vals=validate(kind,[number(x) for x in v])
            except (ValueError,TypeError) as e:
                rejected.append({"symbol":symbol,"kind":kind,"row":row,"reason":str(e)})
                continue
            if key in group:
                stats[kind]["duplicates"]+=1
                if vals!=group[key]:
                    stats[kind]["conflicts"]+=1
                    conflicts.append({"symbol":symbol,"kind":kind,"period":key,
                                      "old_values":group[key],"new_values":vals,
                                      "policy":"legacy last-write retained for parity; review required"})
            group[key]=vals
    summaries={}
    for kind in WIDTH:
        present=[d[kind] for d in data.values() if d.get(kind)]
        counts=collections.Counter(max(d) for d in present)
        summaries[kind]={**stats[kind],"symbols":len(present),
                         "unique_rows":sum(map(len,present)),"latest_period_counts":dict(sorted(counts.items())),
                         "fields":FIELDS[kind],"unit":UNIT[kind]}
    return data,summaries,conflicts,rejected
def replace_once(s,old,new):
    if s.count(old)!=1:raise ValueError("Review anchor moved; refusing automatic patch: "+old[:80])
    return s.replace(old,new,1)
def stage(source,out,allow_other_blob=False):
    raw=source.read_bytes(); sha=blob_sha(raw)
    if not allow_other_blob and sha!=EXPECTED_BLOB:
        raise ValueError("Input is not audited revision; review changed source first. Got "+sha)
    if out.exists():raise ValueError("Output exists. Choose a new staging directory.")
    html=raw.decode("utf-8")
    data,summary,conflicts,rejected=extract(html)
    if not data or not summary["ohlcv"]["symbols"]:raise ValueError("no valid market data")
    if rejected:raise ValueError(f"{len(rejected)} invalid rows; stop and review (no preview generated)")
    # Fix known retirement-of-history bug without rewriting private account format.
    old='    S.a.tr.push({t:Date.now(),d:today(),pd:I.pd,k:I.k,s:TK.s,q:p.q,p:r.p,fx:r.fx,fee:r.fee,tax:r.tax,amt:r.tot});S.fresh=false;\n    if(S.a.tr.length>1500)S.a.tr=S.a.tr.slice(-1500);'
    new='    if(S.a.tr.length>=1500){er.textContent="已達 1,500 筆保護上限；請先匯出完整帳本並遷移，不會刪除歷史。";return}\n    S.a.tr.push({t:Date.now(),d:today(),pd:I.pd,k:I.k,s:TK.s,q:p.q,p:r.p,fx:r.fx,fee:r.fee,tax:r.tax,amt:r.tot});S.fresh=false;'
    html=replace_once(html,old,new)
    # Save failure must be visible instead of silently swallowed. No cloud writes added.
    old='function saveLocal(){try{localStorage.setItem("simAcct",JSON.stringify(S.a))}catch(e){}}'
    new='function saveLocal(){try{localStorage.setItem("simAcct",JSON.stringify(S.a))}catch(e){S.msg="本機儲存失敗：交易紀錄尚未保存，請立即匯出備份。"; if(window.AgentTradeStorageError)window.AgentTradeStorageError();}}'
    html=replace_once(html,old,new)
    html=replace_once(html,"</head>",'<link rel="stylesheet" href="intel.css">\n</head>')
    html=replace_once(html,"</body>",'<script defer src="intel.js"></script>\n</body>')
    out.mkdir(parents=True)
    (out/"index.html").write_text(html,encoding="utf-8")
    for name in ["intel.js","intel.css"]:shutil.copyfile(HERE/name,out/name)
    for symbol,d in sorted(data.items()):
        json_write(out/"data"/"series"/(symbol+".json"),{"schema_version":VERSION,"symbol":symbol,
            "provenance":{"type":"legacy_snapshot","git_blob":sha,"source_row_evidence":"legacy dataset only; original provider per-row not available"},
            "series":{kind:{"fields":FIELDS[kind],"unit":UNIT[kind],"rows":[[k,*v] for k,v in sorted(rows.items())]}
                      for kind,rows in sorted(d.items())}})
    manifest={"schema_version":VERSION,"generated_at":now(),"source_blob":sha,
              "source_bytes":len(raw),"source_lines":len(raw.decode().splitlines()),
              "datasets":summary,"symbol_count":len(data),"conflict_count":len(conflicts),
              "rejected_rows":len(rejected),"publish_approved":False,
              "stage_status":"review_required" if conflicts else "staged_not_approved",
              "limitations":["Legacy snapshot; not live data","Per-row original source and release timestamp unknown","Only H/S extracted; original D/GM/HEAT/FUND/STK2/F86/NEWS remain embedded","Calendar gap and corporate-action checks pending"]}
    json_write(out/"data"/"manifest.json",manifest)
    json_write(out/"data"/"conflicts.json",conflicts)
    json_write(out/"data"/"intel.json",{"schema_version":VERSION,"state":"not_collected","generated_at":None,"queries":[],"sources":[],"items":[]})
    return manifest
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=pathlib.Path);p.add_argument("output",type=pathlib.Path)
    p.add_argument("--allow-other-reviewed-blob",action="store_true",help="Only after manual source review")
    args=p.parse_args()
    try:
        result=stage(args.source,args.output,args.allow_other_reviewed_blob)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except Exception as e: print("Stage stopped:",e,file=sys.stderr);return 1
    return 0
if __name__=="__main__":raise SystemExit(main())
