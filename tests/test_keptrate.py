import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from keptrate.briefs import load_briefs
from keptrate.generate import MockGenerator, run_generation, cache_key
from keptrate.scoring import MockJudge, MockOCR, StubOCR, parse_yes_no, score_image
from keptrate.metrics import brief_metrics, confusion_and_kappa, summarize, wilson
from keptrate.labeling import export_gallery, failure_gallery_md, judge_audit

class TestBriefs(unittest.TestCase):
    def test_12_briefs_families_specs(self):
        b = load_briefs(); self.assertEqual(len(b), 12)
        fams = {x["family"] for x in b}
        self.assertTrue({"poster_menu","product_main","product_secondary","social","brand_series","icon_set"} <= fams)
        for x in b:
            self.assertIn("spec", x); self.assertTrue(x["gates"])
            for g in x["gates"]: self.assertTrue(g["basis"])
    def test_main_vs_secondary_opposite_gates(self):
        b = {x["id"]: x for x in load_briefs()}
        self.assertEqual(b["product-main-bottle"]["exact_text"], [])
        self.assertTrue(any(g["type"]=="absence" for g in b["product-main-bottle"]["gates"]))
        self.assertTrue(any(g["type"]=="ocr_exact" for g in b["product-secondary-bottle"]["gates"]))

class TestGenerate(unittest.TestCase):
    def test_mock_cache_resume(self):
        briefs = load_briefs()[:2]
        with tempfile.TemporaryDirectory() as d:
            r1 = run_generation(briefs, MockGenerator(), d, seeds=range(1001,1005))
            r2 = run_generation(briefs, MockGenerator(), d, seeds=range(1001,1005))
            self.assertEqual(len(r1), 8); self.assertTrue(all(r["cached"] for r in r2))
            self.assertTrue(Path(r1[0]["image"]).exists())
    def test_cache_key_changes_with_seed(self):
        b = load_briefs()[0]
        self.assertNotEqual(cache_key(b,"mock",1), cache_key(b,"mock",2))

class TestScoring(unittest.TestCase):
    def test_ocr_exact_and_absence(self):
        b = [x for x in load_briefs() if x["id"]=="poster-coffee"][0]
        ocr = MockOCR({"x.png": "MORNING ROAST Oat Latte $5.50 Sat Dec 20"})
        r = score_image(b, "x.png", 1001, ocr, MockJudge())
        self.assertTrue(r["kept"], r["gates"])
        r2 = score_image(b, "x.png", 1004, StubOCR(), MockJudge())  # seed%4==0 judge fails
        self.assertFalse(r2["kept"])
    def test_parse_yes_no(self):
        self.assertTrue(parse_yes_no("Yes")); self.assertFalse(parse_yes_no("no."))
        self.assertIsNone(parse_yes_no("maybe"))

class TestMetrics(unittest.TestCase):
    def test_brief_metrics(self):
        rs = [{"brief_id":"b","kept":k} for k in [False,True,True,False]]
        m = brief_metrics(rs, [10,10,10,10])
        self.assertEqual(m["keep_rate"],0.5); self.assertTrue(m["pass_at_k"])
        self.assertFalse(m["pass_pow_k"]); self.assertEqual(m["attempts_to_first_keep"],2)
        self.assertEqual(m["generations_per_usable"],2.0); self.assertEqual(m["seconds_per_usable"],20.0)
    def test_zero_keep(self):
        m = brief_metrics([{"brief_id":"b","kept":False}]*8,[5]*8)
        self.assertIsNone(m["generations_per_usable"]); self.assertIn("no usable",m["note"])
    def test_wilson_and_kappa(self):
        lo,hi = wilson(0.5,96); self.assertTrue(0.39<lo<0.5<hi<0.61)
        c = confusion_and_kappa([(True,True),(True,False),(False,False),(False,True)])
        self.assertEqual(c["false_keep"],1); self.assertAlmostEqual(c["kappa"],0.0)

class TestLabeling(unittest.TestCase):
    def test_gallery_audit_failure(self):
        briefs = load_briefs()[:1]; by={b["id"]:b for b in briefs}
        with tempfile.TemporaryDirectory() as d:
            recs = run_generation(briefs, MockGenerator(), d, seeds=range(1001,1009))
            scored=[score_image(briefs[0],r["image"],r["seed"],StubOCR(),MockJudge()) for r in recs]
            out=Path(d)/"label.html"; export_gallery(scored,by,out)
            self.assertIn("human labeling",out.read_text())
            labels=[{"brief_id":r["brief_id"],"seed":r["seed"],
                     "gates":{g["gate_id"]:g["passed"] for g in r["gates"]},"kept":r["kept"]} for r in scored]
            audit=judge_audit(scored,labels)
            self.assertEqual(audit["overall"]["kappa"],1.0); self.assertTrue(audit["per_gate"])
            self.assertIn("failure gallery",failure_gallery_md(scored,by))
            s=summarize(scored); self.assertEqual(s["n_images"],8)

if __name__=="__main__": unittest.main()
