# SPDX-License-Identifier: MIT
"""The comparison of two checkers (T49). Both checkers here are ours, so nothing is said about anybody's rules."""
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/checkers/compare"))
import cases  # noqa: E402
import compare  # noqa: E402
import faulty  # noqa: E402
import ours  # noqa: E402
from families import Family  # noqa: E402
from run import ANSWERS, NOTHING, answers, run  # noqa: E402

PLAN = json.loads((compare.HERE / "plan.json").read_text(encoding="utf-8"))
SMALL = dict(PLAN, seed="test", families_per_kind=20, agreements_to_check=40)
CASES = cases.all_cases(SMALL)
FEW = CASES[::12]


def said_by(decide, chosen=CASES):
    out = {}
    for case in chosen:
        facts = ours.Facts(case["family"]["people"])
        out[case["id"]] = [ours.answer(facts, x, y, decide)[0] for x, y in case["family"]["questions"]]
    return out


OURS, NAMES, ENDS = said_by(ours.relation), ("ours", "faulty"), ({"ok": 60}, {"ok": 60})


def report(other, decisions=None):
    return compare.report(SMALL, CASES, NAMES, (OURS, other), ENDS, decisions or {}, "test")


def person(name, sex="female", parents=(), partners=()):
    return {"name": name, "sex": sex, "parents": parents if parents is None else list(parents), "partners": list(partners)}


class Ours(unittest.TestCase):
    def ask(self, people, x, y):
        return ours.answer(ours.Facts(people), x, y)[0]

    def test_a_family_worked_out_by_hand(self):
        people = [person("Gus", "male", (), ["Hana"]), person("Hana", "female", (), ["Gus"]),
                  person("Ben", "male", ["Gus", "Hana"], ["Cleo"]), person("Cleo", "female", (), ["Ben"]),
                  person("Dora", "female", ["Gus", "Hana"], ["Emil"]), person("Emil", "male", (), ["Dora"]),
                  person("Finn", "male", ["Ben", "Cleo"]), person("Ida", "female", ["Dora", "Emil"]),
                  person("Kim", "female", ["Ben", "Hana2"]), person("Hana2", "female")]
        for x, y, word in (("Gus", "Finn", "grandfather"), ("Finn", "Hana", "grandson"), ("Dora", "Finn", "aunt"),
                           ("Emil", "Finn", "uncle"), ("Finn", "Emil", "nephew"), ("Gus", "Cleo", "father-in-law"),
                           ("Cleo", "Gus", "daughter-in-law"), ("Kim", "Finn", "sister"), ("Cleo", "Kim", "other"),
                           ("Ida", "Finn", "other"), ("Emil", "Dora", "husband"), ("Ben", "Dora", "brother")):
            with self.subTest(x=x, y=y):
                self.assertEqual(self.ask(people, x, y), word)

    def test_missing_facts(self):
        self.assertEqual(self.ask([person("Ava", parents=None), person("Ben", "male", ())], "Ben", "Ava"), "unknown")
        self.assertEqual(self.ask([person("Ava", parents=()), person("Ben", "male", ())], "Ben", "Ava"), "other")
        self.assertEqual(self.ask([person("Ava", parents=["Ben"]), person("Ben", None, None)], "Ben", "Ava"), "unknown")
        half = [person("Dan", "male"), person("Ava", parents=["Dan"]), person("Eva", parents=["Dan"])]
        self.assertEqual(self.ask(half, "Ava", "Eva"), "sister")

    def test_forgetting_a_fact_never_gives_another_word(self):
        for n in range(16):
            rnd = random.Random(f"forget/{n}")
            people = cases.people_of(Family(f"forget/{n}", ("both_sides", "blended")[n % 2]), rnd)
            less = [dict(p) for p in people]
            cases.forget(less, rnd)
            full, less, names = ours.Facts(people), ours.Facts(less), [p["name"] for p in people]
            for x in names:
                for y in names:
                    if x != y:
                        self.assertIn(ours.answer(less, x, y)[0], (ours.answer(full, x, y)[0], "unknown"))


class Cases(unittest.TestCase):
    def test_the_same_seed_gives_the_same_files_and_the_format_is_right(self):
        self.assertEqual(json.dumps(cases.all_cases(dict(SMALL, families_per_kind=3))),
                         json.dumps(cases.all_cases(dict(SMALL, families_per_kind=3))))
        unknown = 0
        for case in CASES:
            people = {p["name"]: p for p in case["family"]["people"]}
            self.assertEqual(set(case["family"]), {"people", "questions"})
            self.assertEqual(len(case["family"]["questions"]), len(case["links"]))
            self.assertEqual(len({tuple(q) for q in case["family"]["questions"]}), len(case["links"]))
            for p in people.values():
                self.assertEqual(list(p), ["name", "sex", "parents", "partners"])
                self.assertLessEqual({*(p["parents"] or ()), *(p["partners"] or ())}, set(people) - {p["name"]})
                gap = None in p.values() or len(p["parents"]) == 1
                unknown += gap
                self.assertFalse(gap and case["kind"] != "unknown_facts")
        self.assertGreater(unknown, 100)

    def test_every_word_is_asked_for(self):
        self.assertEqual({w for row in OURS.values() for w in row}, ANSWERS)


class Comparison(unittest.TestCase):
    def test_every_deliberate_mistake_is_found_with_its_relation(self):
        for name in sorted(faulty.FAULTS):
            with self.subTest(fault=name):
                other = said_by(faulty.with_faults([name]))
                changed = {}
                for case in CASES:
                    for question, a, b in zip(case["family"]["questions"], OURS[case["id"]], other[case["id"]]):
                        if a != b:
                            changed.setdefault((a, b), []).append(case["id"] + "/" + "-".join(question))
                self.assertTrue(changed)
                found, counted = report(other), {}
                for kind in found["kinds_of_disagreement"]:
                    counted[kind["one"], kind["two"]] = counted.get((kind["one"], kind["two"]), 0) + kind["questions"]
                    self.assertIn(kind["example"], changed[kind["one"], kind["two"]])
                self.assertEqual(counted, {pair: len(ids) for pair, ids in changed.items()})
                text = compare.as_text(found)
                for a, b in changed:
                    self.assertIn(f"| {a} | {b} |", text)

    def test_nothing_is_judged_without_a_person(self):
        found = report(said_by(faulty.with_faults(["aunt_is_niece"])))
        self.assertIsNone(found["after_decisions"]["share_of_errors_made_together"])
        self.assertEqual(sum(v for k, v in found["after_decisions"]["differences"].items() if k != "open"), 0)

    def decided(self, other, wrong, agreed):
        """A decision for everything. ``agreed`` decides about one agreed answer."""
        found = report(other)
        by = {"by": "Mina", "reason": "checked by hand"}
        return {**{k["about"]: dict(by, about=k["about"], wrong=wrong) for k in found["kinds_of_disagreement"]},
                **{a["about"]: dict(by, about=a["about"], wrong=agreed(a["answer"])) for a in found["agreements_to_check"]}}

    def test_errors_made_together_are_counted_after_the_decisions(self):
        other = said_by(faulty.with_faults(["aunt_is_niece"]))
        differences = sum(k["questions"] for k in report(other)["kinds_of_disagreement"])
        fathers = sum(row.count("father") for row in OURS.values())
        after = report(other, self.decided(other, "two", lambda word: "both" if word == "father" else "nobody"))["after_decisions"]
        self.assertEqual((after["errors_one"], after["errors_two"], after["errors_together"]),
                         (fathers, fathers + differences, fathers))
        self.assertEqual(after["share_of_errors_made_together"], round(fathers / (fathers + differences), 3))
        self.assertLess(after["share_if_unrelated"], after["share_of_errors_made_together"])
        after = report(other, self.decided(other, "definition", lambda word: "nobody"))["after_decisions"]
        self.assertEqual((after["errors_one"], after["errors_two"]), (0, 0))
        self.assertEqual(after["differences"]["definition"], differences)

    def test_a_wrong_guess_against_unknown_is_an_error(self):
        other = said_by(faulty.with_faults(["guesses"]))
        after = report(other, self.decided(other, "two", lambda word: "nobody"))["after_decisions"]
        guessed = sum(a != b for i, row in OURS.items() for a, b in zip(row, other[i]))
        self.assertGreater(guessed, 200)
        self.assertEqual((after["errors_one"], after["errors_two"]), (0, guessed))

    def test_decisions_need_a_name_a_reason_and_a_question(self):
        good = {"about": "x", "wrong": "one", "by": "Mina", "reason": "seen"}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "decisions.json"
            for bad in ([dict(good, reason=" ")], [dict(good, by=None)], [dict(good, wrong="maybe")], [good, good]):
                path.write_text(json.dumps(bad), encoding="utf-8")
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    compare.read_decisions(path)
        with self.assertRaises(ValueError):
            report(OURS, {"x": good})
        agreed = report(OURS)["agreements_to_check"][0]["about"]
        with self.assertRaises(ValueError):
            report(OURS, {agreed: dict(good, about=agreed)})


class Running(unittest.TestCase):
    def go(self, *faults, plan=SMALL, chosen=FEW):
        script = compare.HERE / ("faulty.py" if faults else "ours.py")
        return run([sys.executable, "-B", str(script), *(x for f in faults for x in ("--fault", f))], chosen, plan)

    def test_a_process_gives_the_same_answers(self):
        said, ends = self.go()
        self.assertEqual(said, {c["id"]: OURS[c["id"]] for c in FEW})
        self.assertEqual((ends["ok"], ends["unreadable_lines"]), (len(FEW), 0))

    def test_a_broken_checker_gives_no_answers_and_stops_nothing(self):
        quick, silent = dict(SMALL, seconds_per_family=1), {c["id"]: [NOTHING] * len(c["links"]) for c in CASES}
        started = time.monotonic()
        for fault, how in (("crashes", "crashed"), ("rubbish", "ok"), ("floods", "flooded")):
            with self.subTest(fault=fault):
                said, ends = self.go(fault, plan=dict(SMALL, bytes_per_family=200000))
                self.assertEqual((said, ends[how]), ({c["id"]: silent[c["id"]] for c in FEW}, len(FEW)))
        self.assertEqual(self.go("rubbish")[1]["unreadable_lines"], 6 * len(FEW))
        said, ends = self.go("hangs", plan=quick, chosen=CASES)        # After four in a row the rest is left out.
        self.assertEqual((said, ends["hung"], ends["not_run"]), (silent, 4, len(CASES) - 4))
        said, ends = run(["no-such-program-here"], FEW, SMALL)
        self.assertEqual(ends["not_started"] + ends["not_run"], len(FEW))
        self.assertLess(time.monotonic() - started, 60)

    def test_a_checker_that_leaves_a_child_behind(self):
        code = "import subprocess, sys; subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(20)'])"
        started = time.monotonic()
        said, _ = run([sys.executable, "-c", code], FEW[:1], SMALL)
        self.assertEqual(said, {FEW[0]["id"]: [NOTHING] * len(FEW[0]["links"])})
        self.assertLess(time.monotonic() - started, 15)

    def test_lines(self):
        asked = [["A", "B"], ["B", "A"], ["A", "C"]]
        def line(q, a):
            return json.dumps({"question": q, "answer": a}).encode()
        data = b"\n".join([line(["A", "B"], "aunt"), line(["A", "B"], "aunt"), line(["B", "A"], "aunt"), line(["B", "A"], "uncle"),
                           line(["A", "C"], "cousin"), line(["A", ["C"]], "aunt"), b"\xff", b""])
        self.assertEqual(answers(data, asked), (["aunt", NOTHING, NOTHING], 3))

    def test_the_command_gives_the_same_report_byte_for_byte(self):
        small = dict(PLAN, families_per_kind=2, agreements_to_check=10)
        with tempfile.TemporaryDirectory() as folder:
            script = ("import sys, json; sys.path.insert(0, sys.argv[1]); import compare; from pathlib import Path; "
                      "compare.HERE = Path(sys.argv[2]); sys.argv = ['x', *sys.argv[3:]]; compare.main()")
            for name in ("plan.json", "ours.py", "faulty.py"):
                text = json.dumps(small) if name == "plan.json" else (compare.HERE / name).read_text(encoding="utf-8")
                (Path(folder) / name).write_text(text, encoding="utf-8")
            seen = []
            for n in "12":
                out = Path(folder) / n
                subprocess.run([sys.executable, "-B", "-c", script, str(compare.HERE), folder, "run", "--one", "ours={python} -B {here}/ours.py",
                                "--two", "faulty={python} -B {here}/faulty.py --fault aunt_is_niece --fault rubbish",
                                "--out", str(out)], check=True, capture_output=True)
                seen.append([(out / f).read_bytes() for f in ("report.json", "report.md")])
            self.assertEqual(seen[0], seen[1])


if __name__ == "__main__":
    unittest.main()
