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

    def judged(self, other, right, people=("Mina", "Omid")):
        """Every case of the sheet, decided by each person. ``right`` gives the right answers for one of our answers."""
        rows = compare.rows_of(CASES, OURS, other)
        ours_said = {**{n: m[0]["one"] for n, m in compare.disagreements(rows).items()},
                     **{n: r["one"] for n, r in compare.sample(rows, SMALL).items()}}
        return {c["about"]: [dict(c, right=right(ours_said[c["about"]], by), by=by, reason="by hand") for by in people]
                for c in compare.sheet(rows, SMALL)}

    def test_nothing_is_judged_without_two_people(self):
        other = said_by(faulty.with_faults(["aunt_is_niece"]))
        for people in ((), ("Mina",)):
            after = report(other, self.judged(other, lambda word, by: [word], people) if people else {})["after_decisions"]
            self.assertIsNone(after["errors"])
            self.assertEqual((sum(after["differences"].values()), after["checked"]["nobody"]), (after["differences"]["open"], 0))

    def test_the_sheet_tells_no_answer_and_not_whether_they_agreed(self):
        other = said_by(faulty.with_faults(["aunt_is_niece"]))
        rows = compare.rows_of(CASES, OURS, other)
        lines = compare.sheet(rows, SMALL)
        kinds = sum(compare.differ(m[0]) for m in compare.disagreements(rows).values())
        self.assertEqual(len(lines), kinds + 40)
        self.assertEqual({tuple(x) for x in lines}, {("about", "family", "question", "link", "right", "by", "reason")})
        self.assertEqual({(tuple(x["right"]), x["by"], x["reason"]) for x in lines}, {((), "", "")})
        self.assertEqual([x["about"] for x in lines], sorted(x["about"] for x in lines))

    def test_errors_made_together_are_counted_after_the_decisions(self):
        other = said_by(faulty.with_faults(["aunt_is_niece"]))
        rows = compare.rows_of(CASES, OURS, other)
        differences, agreed = sum(map(compare.differ, rows)), sum(map(compare.same, rows))
        found = sum(r["one"] == "other" for r in compare.sample(rows, SMALL).values())
        self.assertGreater(found, 0)
        got = report(other, self.judged(other, lambda word, by: ["father" if word == "other" else word]))
        after, together = got["after_decisions"], found / 40 * agreed
        self.assertEqual(after["checked"]["both"], found)
        self.assertEqual((after["errors"]["one"], after["errors"]["two"], after["errors"]["together"]),
                         (round(together, 1), round(differences + together, 1), round(together, 1)))
        self.assertEqual(after["errors"]["share_together"], round(together / (together + differences), 3))
        self.assertGreater(after["errors"]["share_together_at_most"], after["errors"]["share_together"])
        self.assertIn(f"| {after['errors']['together']} | {after['errors']['share_together']:.1%} |", compare.as_text(got))
        self.assertIn("Decided by Mina, Omid.", compare.as_text(got))

    def test_no_shared_error_found_is_reported_with_its_limit(self):
        other = said_by(faulty.with_faults(["aunt_is_niece"]))
        got = report(other, self.judged(other, lambda word, by: [word]))
        after = got["after_decisions"]["errors"]
        self.assertEqual((after["one"], after["together"], after["share_together"]), (0, 0, 0))
        self.assertAlmostEqual(after["agreements_wrong_at_most"], 3 / 40, delta=.004)
        self.assertGreater(after["together_at_most"], 0)
        self.assertIn("No shared error was found in 40 checked agreements. That does not mean that there is none", compare.as_text(got))
        for k, n, limit in ((0, 200, .0149), (0, 100, .0295), (1, 100, .0466), (5, 200, .0518), (3, 3, 1)):
            self.assertAlmostEqual(compare.upper_limit(k, n), limit, places=3)

    def test_two_words_that_can_both_be_right_are_no_error(self):
        other = said_by(faulty.with_faults(["full_siblings_only"]))
        after = report(other, self.judged(other, lambda word, by: [word, "other"]))["after_decisions"]
        self.assertGreater(after["differences"]["nobody"], 0)
        self.assertEqual((after["errors"]["one"], after["errors"]["two"], after["errors"]["share_together"]), (0, 0, None))

    def test_two_people_who_differ_leave_the_case_disputed_until_it_is_settled(self):
        other = said_by(faulty.with_faults(["aunt_is_niece"]))
        given = self.judged(other, lambda word, by: [word] if by == "Mina" else ["other"])
        after = report(other, given)["after_decisions"]
        self.assertGreater(after["differences"]["disputed"], 0)
        self.assertIsNone(after["errors"])
        for about, two in given.items():
            two.append(dict(two[0], by="Sara", settles=True))
        self.assertIsNotNone(report(other, given)["after_decisions"]["errors"])

    def test_a_wrong_guess_against_unknown_is_an_error(self):
        other = said_by(faulty.with_faults(["guesses"]))
        after = report(other, self.judged(other, lambda word, by: [word]))["after_decisions"]
        guessed = sum(a != b for i, row in OURS.items() for a, b in zip(row, other[i]))
        self.assertGreater(guessed, 200)
        self.assertEqual((after["errors"]["one"], after["errors"]["two"]), (0, guessed))

    def test_decisions_need_a_name_a_reason_and_a_case(self):
        good = {"about": "x", "right": ["aunt"], "by": "Mina", "reason": "seen"}
        with tempfile.TemporaryDirectory() as folder:
            one, two = Path(folder) / "one.json", Path(folder) / "two.json"
            two.write_text(json.dumps([dict(good, by="Omid"), {"about": "y", "right": [], "by": "", "reason": ""}]), encoding="utf-8")
            for bad in ([dict(good, reason=" ")], [dict(good, by=None)], [dict(good, right=[])], [dict(good, right=["cousin"])],
                        [good, dict(good, by="mina ")], [good, dict(good, by="Sara")]):
                one.write_text(json.dumps(bad), encoding="utf-8")
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    compare.read_decisions([one, two])
            one.write_text(json.dumps([good]), encoding="utf-8")
            both = compare.read_decisions([one, two])
        self.assertEqual([d["by"] for d in both["x"]], ["Mina", "Omid"])
        with self.assertRaises(ValueError):
            report(OURS, both)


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
                seen.append([(out / f).read_bytes() for f in ("report.json", "report.md", "sheet.json")])
            self.assertEqual(seen[0], seen[1])


if __name__ == "__main__":
    unittest.main()
