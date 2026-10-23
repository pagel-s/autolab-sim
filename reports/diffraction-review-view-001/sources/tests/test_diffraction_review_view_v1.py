"""Actual-source vectors, honest claims and offline source-label containment."""
import copy
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import unittest

from labenv.diffraction_evidence_import_v1 import DEFAULT_SOURCE, EvidenceAdmissionError, SPECIMENS, verified_input
from labenv.diffraction_review_view_v1 import build_review, render_review, source_plot_vectors


class Scripts(HTMLParser):
    def __init__(self):
        super().__init__(); self.scripts=[]; self.current=None
    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self.current={"attrs":dict(attrs),"text":""}; self.scripts.append(self.current)
    def handle_endtag(self, tag):
        if tag == "script": self.current=None
    def handle_data(self, data):
        if self.current is not None: self.current["text"]+=data


class DiffractionReviewViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.review=build_review(DEFAULT_SOURCE)

    def test_every_actual_source_curve_retained_without_refitting(self):
        for sid,b in self.review["evidence"]["specimens"].items():
            for fit,curve in zip(b["reported_AIF_and_minimum_Rwp_fits"],self.review["source_plot_curves"][sid]):
                data=verified_input(DEFAULT_SOURCE,fit["artifact_name"])
                # Independently reopen the literal, not the production vector decoder.
                tail=data.decode().split("Plotly.newPlot(")[-1].lstrip(); d=json.JSONDecoder(); _,end=d.raw_decode(tail)
                traces,_=d.raw_decode(tail[end:].lstrip()[1:].lstrip())
                for name in ("Observed","Calculated"):
                    original=next(t for t in traces if t.get("name")==name)
                    self.assertEqual(curve["vectors"][name],{key:original[key] for key in ("x","y")})
                    self.assertEqual(len(original["y"]),8301)
                self.assertEqual(curve["source_sha256"],hashlib.sha256(data).hexdigest())
                self.assertFalse(curve["new_fit_performed"])

    def test_raw_counts_and_disagreements_are_not_replaced_by_curves(self):
        for sid,b in self.review["evidence"]["specimens"].items():
            raw=b["raw_pattern"]["counts"]
            for c in self.review["source_plot_curves"][sid]:
                self.assertEqual([v-r for v,r in zip(c["vectors"]["Observed"]["y"],raw)],[1]*8301)
            self.assertIsNone(b["source_assessment_contract"]["phase_truth"])
            self.assertIsNone(b["all_reported_selected_scan_cases"][1]["verification"])
        self.assertEqual(self.review["actual_model_decisions"],[])
        self.assertFalse(self.review["phase_benchmark_implemented"])

    def test_untrusted_labels_cannot_break_out_or_trigger_template_replacement(self):
        value=copy.deepcopy(self.review)
        value["adversarial_label"]='</script><script>alert(1)</script>@@JS@@<img src=x onerror=alert(2)>'
        html=render_review(value); parser=Scripts(); parser.feed(html)
        self.assertEqual(len(parser.scripts),2)
        self.assertEqual(json.loads(parser.scripts[0]["text"]),value)
        self.assertTrue(all("src" not in s["attrs"] for s in parser.scripts))
        self.assertNotIn('<img src=x',html)
        self.assertIn("default-src 'none'",html)

    def test_reject_nonfinite_boolean_duplicate_and_changed_calculated_grid(self):
        sid="PG_0734"; stem=SPECIMENS[sid]["stem"]
        source=verified_input(DEFAULT_SOURCE,SPECIMENS[sid]["html"][0]).decode()
        tail=source[source.rfind("Plotly.newPlot(")+len("Plotly.newPlot("):].lstrip();d=json.JSONDecoder()
        ident,end=d.raw_decode(tail);tail=tail[end:].lstrip()[1:].lstrip();traces,end=d.raw_decode(tail)
        layout,_=d.raw_decode(tail[end:].lstrip()[1:].lstrip())
        for mutation in ("duplicate","boolean","nan","grid"):
            bad=copy.deepcopy(traces);calc=next(t for t in bad if t.get("name")=="Calculated")
            if mutation=="duplicate":bad.append(copy.deepcopy(calc))
            elif mutation=="boolean":calc["y"][0]=True
            elif mutation=="nan":calc["y"][0]=float("nan")
            else:calc["x"][0]+=.00001
            text='Plotly.newPlot('+json.dumps(ident)+','+json.dumps(bad)+','+json.dumps(layout)+')'
            with self.subTest(mutation=mutation),self.assertRaises(EvidenceAdmissionError):
                source_plot_vectors(text.encode(),stem)


if __name__ == "__main__":unittest.main()
