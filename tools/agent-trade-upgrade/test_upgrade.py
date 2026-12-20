"""Unit and integration fixtures; never query live sources or use live accounts."""
import datetime as dt
import json, pathlib, tempfile, unittest, os
from decimal import Decimal as D
from unittest.mock import patch
import agent_trade_stage as st
import collect_intel as ci
import paper_ledger as pl

class Extraction(unittest.TestCase):
    def test_numeric_duplicate_not_conflict(self):
        s='H("2330","2026-12-18,10,12,9,11,10");\nH("2330","2026-12-18,10.0,12,9,11,10");'
        d,m,conf,bad=st.extract(s)
        self.assertEqual(m["ohlcv"]["duplicates"],1);self.assertEqual(m["ohlcv"]["unique_rows"],1);self.assertFalse(conf or bad)
    def test_conflict_with_last_write(self):
        s='S("2330","f","2026-12-18,1,2,-3");\nS("2330","f","2026-12-18,1,4,-3");'
        d,m,conf,bad=st.extract(s);self.assertEqual(len(conf),1);self.assertEqual(d["2330"]["f"]["2026-12-18"],[1,4,-3])
    def test_invalid_ohlc_and_partial_date(self):
        s='H("2330","2026-12-18,10,5,9,11,10;12-18,10,12,9,11,10");'
        _,_,_,bad=st.extract(s);self.assertEqual(len(bad),2)
    def test_unparsed_call_fails(self):
        with self.assertRaises(ValueError):st.extract("H('2330','not literal');")
    def test_wrong_blob_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"input.html";p.write_text("test")
            with self.assertRaises(ValueError):st.stage(p,pathlib.Path(d)/"out")
    def test_real_source_if_provided(self):
        p=os.getenv("AGENT_TRADE_AUDITED_HTML")
        if not p:self.skipTest("Set AGENT_TRADE_AUDITED_HTML to audited repo file")
        with tempfile.TemporaryDirectory() as d:
            out=pathlib.Path(d)/"preview";m=st.stage(pathlib.Path(p),out)
            self.assertEqual(m["symbol_count"],123);self.assertEqual(m["datasets"]["ohlcv"]["unique_rows"],25482)
            self.assertEqual(m["conflict_count"],1);self.assertFalse(m["publish_approved"])
            h=(out/"index.html").read_text()
            self.assertNotIn("S.a.tr.slice(-1500)",h);self.assertIn("S.a.tr.length>=1500",h);self.assertIn('src="intel.js"',h)
class Intelligence(unittest.TestCase):
    def item(self):return {"title":"test","url":"https://example.com/news?utm_source=test","published_at":None,"text":"hello"}
    def result(self,q,c):return {"query":q,"channel":c,"status":"ok","checked_at":ci.now(),"items":[ci.normalize(self.item(),c,q,"mock",ci.now())]}
    def test_canonical_dedup(self):
        m=ci.merge_results([self.result("a","web"),self.result("b","github")])
        self.assertEqual(len(m["items"]),1);self.assertEqual(len(m["items"][0]["evidence"]),2);self.assertEqual(m["state"],"complete")
    def test_partial_failure_keeps_previous_exact_pair(self):
        old=ci.merge_results([self.result("a","web"),self.result("b","github")])
        m=ci.merge_results([ci.failure("a","web","timeout",ci.now(),"test"),self.result("b","github")],old)
        self.assertEqual(m["state"],"partial");p=m["items"][0]["evidence"]
        self.assertEqual({(x["query"],x["channel"],x["stale"]) for x in p},{("a","web",True),("b","github",False)})
    def test_unsafe_urls_and_dates(self):
        self.assertIsNone(ci.safe_url("javascript:alert(1)"));self.assertIsNone(ci.safe_url("https://a:b@example.com"))
        self.assertIsNone(ci.utc_iso("2026-12-18T12:00"));self.assertEqual(ci.utc_iso("2026-12-18"),"2026-12-18")
        with self.assertRaises(ValueError):ci.query_checked("--help")
    def test_cli_action_envelope(self):
        with tempfile.TemporaryDirectory() as d:
            exe=pathlib.Path(d)/"fake-reach"
            exe.write_text('#!/usr/bin/env python3\nimport json,sys\nprint(json.dumps({"schema_version":"1","ok":True,"channel":sys.argv[1],"action":"search","backend":"mock","items":[{"title":"mock","url":"https://example.com/a","text":"fixture"}]}))\n')
            exe.chmod(0o755);r=ci.collect_one(str(exe),"台積電","web",3,5)
            self.assertEqual(r["status"],"ok");self.assertEqual(r["items"][0]["title"],"mock")
    def test_management_result_wrong_schema(self):
        with tempfile.TemporaryDirectory() as d:
            exe=pathlib.Path(d)/"fake-reach"
            exe.write_text('#!/usr/bin/env python3\nprint(\'{"schema_version":"1","ok":true,"result":[]}\')\n');exe.chmod(0o755)
            self.assertEqual(ci.collect_one(str(exe),"test","web",3,5)["error_code"],"schema_mismatch")
class Ledger(unittest.TestCase):
    def setUp(self):
        self.t=dt.datetime(2026,12,18,10,tzinfo=dt.timezone.utc);self.day=self.t.date()
        self.q=pl.Quote("TW:TEST",D("100"),"TWD",self.day,self.t,"fixture","snapshot")
        self.rule=pl.FeeRule(D(".001"),D(".003"),D("1"),"fixture")
    def test_no_future_quote(self):
        self.assertIsNone(pl.asof_quote([self.q],self.t-dt.timedelta(seconds=1)))
        self.assertEqual(pl.asof_quote([self.q],self.t),self.q)
    def test_stale_and_fx_rejected(self):
        with self.assertRaises(ValueError):pl.create_event("event0001","BUY",D("1"),self.q,self.t,self.day+dt.timedelta(days=1),self.rule)
        q=pl.Quote("US:TEST",D("100"),"USD",self.day,self.t,"fixture","snapshot")
        with self.assertRaises(ValueError):pl.create_event("event0002","BUY",D("1"),q,self.t,self.day,self.rule)
    def test_buy_sell_duplicate_and_no_short(self):
        buy=pl.create_event("event0001","BUY",D("10"),self.q,self.t,self.day,self.rule)
        sell=pl.create_event("event0002","SELL",D("5"),self.q,self.t,self.day,self.rule)
        b=pl.replay(D("2000"),[buy,buy,sell]);self.assertEqual(b.positions["TW:TEST"].quantity,D("5"));self.assertEqual(b.cash,D("1496.50"))
        excessive=pl.create_event("event0003","SELL",D("11"),self.q,self.t,self.day,self.rule)
        with self.assertRaises(ValueError):pl.replay(D("2000"),[buy,excessive])
if __name__=="__main__":unittest.main(verbosity=2)
