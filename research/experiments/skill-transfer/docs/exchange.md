# Two peers, one disputed rule

[Experiment](../README.md) · [Architecture](../../../../docs/specifications/README.md)

Run from the experiment folder `research/experiments/skill-transfer/` with Python 3.10+. Use two computers or two database names on one computer. Start with fresh files. Choose trusted paths yourself. Keep the databases on their own machines. Only the two small packet files cross the boundary, and only if you copy them. All examples here are invented.

## 1. The author learns from examples

```sh
python -B graph.py --db .osg/a.sqlite learn examples/author.json
python -B graph.py --db .osg/a.sqlite preview 1
```

The run IDs 1, 2 and 3 here assume fresh databases. For every preview and export, use the ID printed for the intended local run, especially for a failure. Inspect the **entire** first line of the preview.

```json
{"format":"osg-text-1","ops":["ascii_digits","drop_spaces"],"verdict":"pass"}
```

The second line gives a digest for these bytes. It is public and proves no identity. If the content is safe to share, replace `REVIEWED_DIGEST` with the displayed value. The command creates a new local file and refuses to overwrite an existing one.

```sh
python -B graph.py --db .osg/a.sqlite export 1 skill.packet --approve REVIEWED_DIGEST
```

Send the unmodified file to a consenting peer by a channel you choose. The receiver places it in their experiment folder. A trailing newline is part of the format. Share files as bytes to preserve it.

## 2. The peer checks a fresh test and a boundary

Run these separately. The second command **should exit with status 1**, which means a local test failed and the failure was recorded. An invalid packet exits with status 2.

```sh
python -B graph.py --db .osg/b.sqlite replay skill.packet examples/peer.json
python -B graph.py --db .osg/b.sqlite replay skill.packet examples/boundary.json
python -B graph.py --db .osg/b.sqlite show
python -B graph.py --db .osg/b.sqlite preview 2
```

Look for both edges and the skill status `review`. To share the failure, inspect the second preview and use **its own** digest.

```sh
python -B graph.py --db .osg/b.sqlite export 2 feedback.packet --approve REVIEWED_DIGEST
```

Return only the feedback packet. The packet omits test inputs. Combined with prior knowledge, a verdict can still reveal information. For this exercise both already have a synthetic boundary fixture.

## 3. The author tests the objection

```sh
python -B graph.py --db .osg/a.sqlite replay feedback.packet examples/boundary.json
python -B graph.py --db .osg/a.sqlite show
python -B graph.py --db .osg/a.sqlite learn examples/boundary.json
python -B graph.py --db .osg/a.sqlite preview 3
```

The first command should again return 1. The last preview should show `ascii_digits` alone. The older recipe still has both outcomes. In your own experiment, use separate databases for distinct task contexts.

**Try changing the test.** Put a nonempty UTF-8 JSON array such as `[["A \u06f0\u0667","A 07"]]` in a local file under `.osg/`. Replay the original packet against it. An identical input may legitimately have different expected outputs in different communities. Describe the intended context before proposing a shared rule.

The reference CLI has no upload command, remote execution, automatic project discovery or authentication. A file’s operation choices, timing, filename and delivery channel may disclose information. Keep sensitive recipes local.
