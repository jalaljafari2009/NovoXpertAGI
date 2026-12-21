# SPDX-License-Identifier: MIT
"""Designed, synthetic data. Different histories, visible examples, and private grader."""
import random
from itertools import permutations
from skills import OPS, execute, Record

# The workload has repeated subroutines by construction. Only the fixture builder sees this table.
MOTIFS = (
    ('collapse', 'casefold', 'dash_spaces'),
    ('digits_ascii', 'drop_groups', 'drop_space'),
    ('slash', 'single_slash', 'trim_slashes'),
    ('drop_punct', 'under_to_dash', 'uppercase'),
    ('normalize', 'casefold', 'strip_edges'),
    ('drop_punct', 'digits_ascii', 'collapse')
)
OBS = ("  /N_Ａ  (\u06f1\u06f2),[\u06f4]  // ", " StraßE_ 7\u066c\u0664\u06f5 " + chr(92) + "// ", "   Ｃ/ /[A] ＃  ")
VISIBLE = ("  /\u0622\u0628\u06cc_B  [\u06f5],\u0662//  ", " Eß /Ｆ  (\u06f1)\u066c\u06f5_ ", chr(92) + " /[FOO]///_\u0661  ", "   D  E // Ｃ \u066c\u06f3   ")
HIDDEN = ("", "ß", "\u06f2\u06f0\u06f2\u06f6", "/ /", "  ／X＿\u06cc  ", "[]/ ", chr(92) * 2 + "Q_\u06f1\u06f2  /", "  ９\u066c\u06f8\u06f2  ", " (A) H ",
        "L_T  \t  /", "  \u0660//\u06f9,\u06f5(\u067e) ", "ღa B_C ", "ＦＯＯ[\u0661]", "  ", "  // A B (X)___  ", ".\u0622/∎")
PUBLIC_CAL = (" Un/seen []  7", "　//A 1a_ Ｔ ", "\u06f5\u066c\u0666(9)  ", chr(92) + "/  B  \u06f3", "(str) A  B  /_", "İ // _ \u0662")


def history(site, mids):
    rows = []
    for i in mids:
        m = MOTIFS[i]
        extras = [op for op in sorted(OPS) if op not in m]
        for j, op in enumerate(extras[:3]):
            path = m + (op,) if j != 1 else (op,) + m
            local = tuple(site + '-LOCAL-' + str(i) + v for v in OBS)
            rows.append(Record(site + '/' + str(i) + '/' + str(j), path, local, execute(path, local)))
    return rows


def clients():
    # One recipient with its own history and six other simulated sites.
    n = len(MOTIFS)
    return {'site' + str(i): history('site' + str(i), [i, (i + 1) % n]) for i in range(n)}


def make_tasks():
    """All 30 ordered combinations. 30 out-of-family tasks and 6 impossible tasks."""
    familiar = [a + b for a, b in permutations(MOTIFS, 2)]
    rng = random.Random(37)
    controls = []
    while len(controls) < 30:
        p = tuple(rng.sample(sorted(OPS), rng.choice((3, 4, 5, 6))))
        if any(p[i:i + 3] in MOTIFS for i in range(len(p) - 2)):
            continue
        if p not in controls:
            controls.append(p)
    out = []
    for grp, corpus in [('compositions', familiar), ('other', controls)]:
        for j, prog in enumerate(corpus, 1):
            # An opaque project marker changes the strings, never the operator list.
            prefix = 'Key_%02d' % j
            visible = tuple(s.replace('B', prefix + 'B') for s in VISIBLE)
            hidden = tuple(s.replace('X', prefix + 'X') for s in HIDDEN)
            out.append((grp, str(j), prog, visible, execute(prog, visible), hidden, execute(prog, hidden)))
    for i in range(1, 7):
        out.append(('unsupported', str(i), None, VISIBLE, tuple(str(i) + x for x in VISIBLE),
                    HIDDEN, tuple(str(i) + x for x in HIDDEN)))
    return out
