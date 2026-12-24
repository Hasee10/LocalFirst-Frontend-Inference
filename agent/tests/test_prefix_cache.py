"""Shared-opening (prefix) cache for hybrid models: prime once, continue in raw chat markup.
HTTP is stubbed — no inference. The live equivalence check (byte-identical output vs the runtime's own
chat formatting) is recorded in evidence/perf/prefix_cache.md."""
from __future__ import annotations
import glob, json, os, shutil, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from localforge import client as cl  # noqa: E402
from localforge.client import OllamaClient, ReplayClient  # noqa: E402

SYS = "You are an art director writing ONE section."
OPEN = "BRAND: ACME\nTAGLINE: Local.\nBRIEF:\n" + ("A long shared brief line.\n" * 12) + "\n"
RESP = {"response": "{}", "done": True, "done_reason": "stop", "prompt_eval_count": 50,
        "prompt_eval_duration": 1_000_000_000, "eval_count": 3, "eval_duration": 600_000_000}


class _Base(unittest.TestCase):
    model = "qwen3.5:4b-q4_K_M"

    def setUp(self):
        self.ev = tempfile.mkdtemp(prefix="forge_ev_")
        self.sent = []
        self.c = self.make()

    def make(self, **kw):
        c = OllamaClient("http://127.0.0.1:11435", self.model, self.ev, **kw)
        c._post = lambda path, body: (self.sent.append(json.loads(json.dumps(body))), dict(RESP))[1]
        return c

    def tearDown(self):
        shutil.rmtree(self.ev, ignore_errors=True)

    def gen(self, suffix, tag, prefix=OPEN, system=SYS, c=None):
        return (c or self.c).generate(prefix + suffix, system=system, fmt={"type": "object"}, think=False,
                                      num_predict=40, tag=tag, cache_prefix=prefix)


class TestPrimeAndContinue(_Base):
    def test_first_call_primes_then_continues_raw(self):
        self.gen("SECTION: hero", "section_hero")
        self.assertEqual(len(self.sent), 2)
        prime, call = self.sent
        self.assertTrue(prime["raw"])
        self.assertEqual(prime["prompt"], cl._chatml_head(SYS, OPEN))
        self.assertEqual(prime["options"]["num_predict"], 1)
        self.assertFalse(prime["stream"])
        self.assertTrue(call["raw"])
        self.assertEqual(call["prompt"], cl._chatml_full(SYS, OPEN + "SECTION: hero"))
        self.assertTrue(call["prompt"].startswith(prime["prompt"]))     # continues exactly from the prime
        self.assertNotIn("system", call)
        self.assertNotIn("think", call)
        self.assertEqual(call["format"], {"type": "object"})

    def test_second_call_with_same_opening_does_not_prime_again(self):
        self.gen("SECTION: hero", "section_hero")
        self.gen("SECTION: cta", "section_cta")
        self.assertEqual(len(self.sent), 3)                             # one prime + two calls
        self.assertTrue(self.sent[2]["raw"])

    def test_prime_is_recorded_and_counted(self):
        self.gen("SECTION: hero", "section_hero")
        self.assertEqual(self.c._n, 2)
        recs = [json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob(os.path.join(self.ev, "infer_*.json")))]
        self.assertEqual([r["tag"] for r in recs], ["section_hero_prime", "section_hero"])
        self.assertEqual(recs[0]["kind"], "cache_prime")
        self.assertEqual(recs[1]["cache"], {"raw": True, "prefix_chars": len(OPEN)})
        self.assertEqual(recs[1]["request"]["logical_system"], SYS)

    def test_new_opening_reprimes(self):
        self.gen("DATASET: a", "data_a")
        other = "APPLICATION: ACME\n" + ("requirement line\n" * 20) + "\n"
        self.gen("SCREEN: x", "view_x", prefix=other, system="VIEW SYSTEM")
        tags = [b.get("options", {}).get("num_predict") for b in self.sent]
        self.assertEqual(tags, [1, 40, 1, 40])

    def test_ordinary_call_in_between_invalidates(self):
        self.gen("SECTION: hero", "section_hero")
        self.c.generate("plain", system=SYS, fmt=None, tag="plain")      # no cache_prefix
        self.assertNotIn("raw", self.sent[-1])
        self.gen("SECTION: cta", "section_cta")
        self.assertEqual(self.sent[-2]["options"]["num_predict"], 1)     # re-primed


class TestGuards(_Base):
    def test_short_or_mismatched_prefix_uses_normal_call(self):
        self.c.generate("short prompt", system=SYS, tag="t", cache_prefix="short")
        self.c.generate("different start " + OPEN, system=SYS, tag="t2", cache_prefix=OPEN)
        self.assertEqual(len(self.sent), 2)
        self.assertTrue(all("raw" not in b and b["system"] == SYS for b in self.sent))

    def test_think_or_images_disable_raw(self):
        self.c.generate(OPEN + "x", system=SYS, think=True, tag="t", cache_prefix=OPEN)
        self.c.generate(OPEN + "x", system=SYS, images=["aGk="], tag="t2", cache_prefix=OPEN)
        self.assertTrue(all("raw" not in b for b in self.sent))

    def test_env_switch_disables(self):
        with mock.patch.dict(os.environ, {"LF_PREFIX_CACHE": "0"}):
            c = self.make()
        self.gen("SECTION: hero", "s", c=c)
        self.assertEqual(len(self.sent), 1)
        self.assertNotIn("raw", self.sent[0])

    def test_budget_never_spent_on_a_prime_it_cannot_afford(self):
        c = self.make(max_calls=1)
        self.gen("SECTION: hero", "s", c=c)                              # only 1 call left -> no prime
        self.assertEqual(len(self.sent), 1)
        self.assertNotIn("raw", self.sent[0])


class TestOtherModels(_Base):
    model = "llama3.1:8b"

    def test_unverified_model_family_is_untouched(self):
        self.gen("SECTION: hero", "s")
        self.assertEqual(len(self.sent), 1)
        self.assertNotIn("raw", self.sent[0])
        self.assertEqual(self.sent[0]["system"], SYS)


class TestReplaySkipsPrimes(_Base):
    def test_replay_ignores_prime_records(self):
        self.gen("SECTION: hero", "section_hero")
        self.gen("SECTION: cta", "section_cta")
        out = tempfile.mkdtemp(prefix="forge_rp_")
        try:
            rc = ReplayClient(self.ev, out)
            self.assertEqual([r["tag"] for r in rc.records], ["section_hero", "section_cta"])
            self.assertEqual(rc.generate("x", tag="section_hero")["text"], "{}")
        finally:
            shutil.rmtree(out, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
