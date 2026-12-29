"""One reading per story with one frozen reader, its own evidence for every link, and S from the same forward. Opens no label. python -B read19.py FOLDER READER_SEED
Resumes after an interruption: finished lines are kept. Every positive score of an anchor and slot is written with its best source and target, KINTYPE that S can be rebuilt; the full score table rebuilds A."""
from common19 import *
import os
import fg
from trace_reader import capture as evidence
HOME = "<local>{}/checkpoint.pt"


def engine(seed):
    """fg.engine() with the checkpoint of the named seed. Same library, two threads."""
    os.environ["ERGT_HOME"] = fg.CONFIG["ergt_home"]
    sys.path.insert(0, str(fg.ENGINE / "src"))
    import torch
    torch.set_num_threads(2)
    from ergt.nt3 import experience, kinship
    from ergt.nt3.reader import NT3Reader
    return torch, experience, kinship, NT3Reader.from_checkpoint(HOME.format(seed))


def main(folder, seed):
    torch, X, _, reader = E = engine(seed)
    from ergt.nt3 import model as M
    X._traced_reader_forward = X._patched(M.AnchorReader.forward, ((X.READER_PATCHES[0][0], X.READER_PATCHES[0][0] +
        ", {'pointer': pointer, 'person': person, 'where': where, 'flat': flat, 'best': best, 'relation': relation, 'edge': edge}"),), vars(M), "brain012_reader")
    last, point = {}, X._point

    def pointed(*a):
        last["out"] = point(*a)
        return last["out"]
    X._point = pointed
    folder, slots = Path(folder), reader.model.reader.slots
    began, INF, path = time.time(), float("inf"), folder / f"panel-{seed}.jsonl"
    items, done = load(folder / "items.json"), []
    if path.exists():
        for l in open(path, encoding="utf-8"):
            if l.endswith("\n"):
                done.append(l)
        path.write_text("".join(done), encoding="utf-8", newline="\n")
        if [json.loads(l)["id"] for l in done] != [i["id"] for i in items[:len(done)]]:
            raise SystemExit("The finished lines belong to another panel")
    off = lambda n: ~torch.eye(n, dtype=torch.bool)
    with open(path, "a", encoding="utf-8", newline="\n") as h:
        for item in items[len(done):]:
            t0 = time.time()
            if sorted(item["people"]) != sorted(item["genders"]):
                raise SystemExit("People and genders differ")
            item = dict(item, genders={x: item["genders"][x] for x in item["people"]})
            r = fg.Reading(item, *E)
            n, o, b = len(r.names), r.cap.out, r.cap.batch
            logits = o["pair_logits"][0][:n, :n]
            row = dict(id=item["id"], same_bits=X._same_bits(o["pair_logits"], last["out"]["pair_logits"]))
            edges = row["edges"] = sorted((a, b_, w) for a, w, b_ in r.base["rel"])
            best = logits.argmax(-1)
            row["decode_agrees"] = sorted((a, c, K.WORDS[int(best[a, c]) - 1]) for a in range(n) for c in range(n) if a != c and best[a, c]) == edges
            # The forward of the reader after `person`, unchanged, once with every end pair and once with the best end pair of each anchor and slot only.
            person, rel = o["person"][0], o["relation"][0]
            src, tgt = person[..., 0].permute(0, 2, 1), person[..., 1].permute(0, 2, 1)
            pair = (src[:, :, :, None] + tgt[:, :, None, :]).masked_fill(torch.eye(src.shape[-1], dtype=torch.bool), -INF)
            flat = pair.flatten(2)
            top, at = flat.max(2)
            tied = (flat == top[..., None]).sum(2)
            valid = b.valid[0]
            full = (rel[:, :, None, None, :] + pair[..., None]).masked_fill(~valid[:, None, None, None, None], -INF).flatten(0, 1).max(0).values
            row["rebuilt_error"] = float((torch.cat((torch.zeros_like(full[..., :1]), full.clamp_min(-1.0e4)), -1)[:n, :n] - logits)[off(n)].abs().max())
            # argmax takes the first of equal maxima, as in 01.8; ties are counted
            at = flat.argmax(2)
            one = torch.full_like(flat, -INF).scatter(2, at[..., None], top[..., None]).view_as(pair)
            sharp = (rel[:, :, None, None, :] + one[..., None]).masked_fill(~valid[:, None, None, None, None], -INF).flatten(0, 1).max(0).values
            sharp = torch.cat((torch.zeros_like(sharp[..., :1]), sharp.clamp_min(-1.0e4)), -1)[:n, :n]
            c = sharp.argmax(-1)
            row["sharp"] = sorted((a, d, K.WORDS[int(c[a, d]) - 1]) for a in range(n) for d in range(n) if a != d and c[a, d])
            wide, claims = pair.shape[-1], []
            score = (rel + top[..., None]).masked_fill(~valid[:, None, None], -INF)
            for t, s, w in (score > 0).nonzero().tolist():
                claims.append([t, s, int(at[t, s]) // wide, int(at[t, s]) % wide, K.WORDS[w], float(score[t, s, w]), int(tied[t, s])])
            row["claims"] = claims
            row["margins"], row["evidence"] = [], []
            for a, d, w in edges:
                k = K.WORD_INDEX[w]
                u = logits[a, d].clone()
                mine = float(u[k]); u[k] = -INF
                row["margins"].append(mine - float(u.max()))
                z = evidence(b=0, source=a, target=d, word_index=k - 1, slots=slots, flat=o["flat"], where=o["where"], best=o["best"], relation=o["relation"], person=o["person"], pointer=o["pointer"],
                             mentions=b.mention_entities, positions=b.mention_positions, edge=o["edge"])
                row["evidence"].append(dict(anchor=z["anchor"], slot=z["slot"], ties=len(z["tied_positions"]), score=z["score"]))
            row["scores"] = [[[round(x, 4) for x in line] for line in rows_] for rows_ in logits[:, :, 1:].tolist()]
            row["seconds"] = round(time.time() - t0, 3)
            h.write(json.dumps(row) + "\n")
            h.flush()
    R = rows(path)
    print(path.name, "stories", len(R), "resumed after", len(done), "seconds", round(time.time() - began, 1), "same bits", all(x["same_bits"] for x in R), "decoded alike", all(x["decode_agrees"] for x in R), "largest rebuild error", max(x["rebuilt_error"] for x in R))


if __name__ == "__main__":
    main(*sys.argv[1:])
