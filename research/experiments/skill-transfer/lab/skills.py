# SPDX-License-Identifier: MIT
"""Symbolic transfer demo. No arbitrary programs, files or network in the skill protocol."""
from collections import defaultdict, deque
from dataclasses import dataclass
import json
import re
import unicodedata

_DIGITS = str.maketrans("\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669", "01234567890123456789")
OPS = {
    'casefold': str.casefold,
    'collapse': lambda x: ' '.join(x.split()),
    'dash_spaces': lambda x: x.replace(' ', '-'),
    'digits_ascii': lambda x: x.translate(_DIGITS),
    'drop_groups': lambda x: x.replace(',', '').replace('\u066c', ''),
    'drop_punct': lambda x: x.translate(str.maketrans('', '', '()[]')),
    'drop_space': lambda x: ''.join(x.split()),
    'normalize': lambda x: unicodedata.normalize("NFKC", x),
    'slash': lambda x: x.replace(chr(92), '/'),
    'single_slash': lambda x: re.sub('/+', '/', x),
    'strip_edges': str.strip,
    'trim_slashes': lambda x: x.strip('/'),
    'under_to_dash': lambda x: x.replace('_', '-'),
    'uppercase': str.upper
}
V = 'text.v1'
LICENSE = 'MIT'


def checked(program, n):
    if type(program) is not tuple or len(program) != n:
        raise ValueError("unexpected length")
    if any(type(op) is not str or op not in OPS for op in program):
        raise ValueError("unsupported operation")
    return program


def execute(program, inputs):
    values = tuple(inputs)
    for name in program:
        values = tuple(OPS[name](x) for x in values)
    return values


@dataclass(frozen=True)
class Record:
    local_label: str
    program: tuple
    observed: tuple
    expected: tuple


def mine(history):
    """Emit triples occurring in at least two distinct, locally verified solutions."""
    votes = defaultdict(set)
    for row in history:
        path = checked(row.program, len(row.program))
        if not row.observed or len(row.observed) != len(row.expected):
            continue
        if execute(path, row.observed) != row.expected:
            continue
        for i in range(len(path) - 2):
            votes[path[i:i + 3]].add(path)
    return tuple(sorted(path for path, trials in votes.items() if len(trials) >= 2))


def _encode(body):
    return json.dumps(body, ensure_ascii=True, separators=(',', ':'), sort_keys=True).encode('ascii')


def prepare(path):
    return _encode({'dsl': V, 'ops': list(checked(path, 3)), 'terms': LICENSE})


def release(path, approved=None):
    """An explicit match models the decision to publish a specific proposal."""
    body = prepare(path)
    if type(approved) is not bytes or approved != body:
        raise PermissionError('No matching consent')
    return body


def decode(packet):
    if type(packet) is not bytes or len(packet) > 256:
        raise ValueError('invalid size/type')
    obj = json.loads(packet)
    if type(obj) is not dict or type(obj.get('ops')) is not list:
        raise ValueError('invalid packet')
    path = checked(tuple(obj['ops']), 3)
    if packet != prepare(path):
        raise ValueError('noncanonical or unexpected data')
    return path


class Registry:
    """In-memory simulation. Site identities are fixtures, not authentication."""
    def __init__(self, sites):
        self.sites = frozenset(sites)
        self.support = defaultdict(set)
        self.revoked = set()

    def submit(self, site, packet):
        if site not in self.sites:
            raise PermissionError('unknown site')
        self.support[decode(packet)].add(site)

    def candidates(self):
        return tuple(sorted(k for k, sites in self.support.items()
                            if len(sites) >= 2 and k not in self.revoked))

    def revoke(self, path):
        self.revoked.add(path)


@dataclass(frozen=True)
class SearchResult:
    path: tuple | None
    work: int
    states: int


def search(inputs, targets, library=(), budget=600, depth=6):
    """BFS over example vectors. A macro costs its full atomic length.
    New macro paths are added as edges, without extending the depth cap.
    Depth-aware dominance keeps a shorter path if discovered later.
    """
    start, goal = tuple(inputs), tuple(targets)
    if not start or len(start) != len(goal):
        raise ValueError("paired examples required")
    if start == goal:
        return SearchResult((), 0, 1)
    edges = [(n,) for n in sorted(OPS)] + sorted({checked(p, 3) for p in library})
    seen = {start: 0}
    todo = deque([(start, ())])
    cost = 0
    while todo and cost < budget:
        vector, path = todo.popleft()
        if len(path) > seen[vector]:
            continue
        for block in edges:
            size = len(path) + len(block)
            if size > depth or cost + len(block) > budget:
                continue
            after = execute(block, vector)
            cost += len(block)
            if after == goal:
                return SearchResult(path + block, cost, len(seen) + 1)
            if size < seen.get(after, depth + 1):
                seen[after] = size
                if size < depth:
                    todo.append((after, path + block))
    return SearchResult(None, cost, len(seen))
