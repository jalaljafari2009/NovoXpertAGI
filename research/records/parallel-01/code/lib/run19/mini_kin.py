"""A small independent solver for the replay: cheapest typed derivation by label setting. Standard library only. Written separately from the native one."""
import heapq


def make(words, word_of):
    """words: {word: (type, sex)}; word_of: {(type, sex): word}. Gives solve(edges, head, tail, table)."""
    def solve(edges, head, tail, table):
        best, out, into, heap = {}, {}, {}, []
        for a, b, w in edges:
            if a != b:
                heapq.heappush(heap, (1, a, b, w))
        while heap:
            c, a, b, w = heapq.heappop(heap)
            if (a, b, w) in best:
                continue
            best[a, b, w] = c
            out.setdefault(a, []).append((b, w, c))
            into.setdefault(b, []).append((a, w, c))
            for x, v, d in out.get(b, ()):                       # this item first, then a finished one
                t = table.get((words[w][0], words[v][0]))
                if t is not None and x != a and (a, x, word_of[t, words[v][1]]) not in best:
                    heapq.heappush(heap, (c + d, a, x, word_of[t, words[v][1]]))
            for x, v, d in into.get(a, ()):                      # a finished item first, then this one
                t = table.get((words[v][0], words[w][0]))
                if t is not None and x != b and (x, b, word_of[t, words[w][1]]) not in best:
                    heapq.heappush(heap, (c + d, x, b, word_of[t, words[w][1]]))
        found = {w: c for (a, b, w), c in best.items() if (a, b) == (head, tail)}
        if not found:
            return dict(answer=None, status="no_path", cost=None)
        low = min(found.values())
        first = sorted(w for w, c in found.items() if c == low)
        return dict(answer=first[0], status="answered", cost=low) if len(first) == 1 else dict(answer=None, status="tie", cost=low)
    return solve
