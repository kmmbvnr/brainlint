# Task-operation binding controls

Original English and Russian passages, authored for #229 with Codex GPT-6 on 2026-12-04 and released under CC0-1.0. Each family varies the earlier support, named owner or requested field. Each includes a direct instruction, a matched paraphrase and a task that leaves two fields available. The novice can carry out elementary actions but has no local conventions. The expert knows the stated local conventions. Neither reader can infer an arbitrary choice between two blank fields.

The input file fixes article text, goals, task-line positions, vocabulary and both reader profiles. The private key fixes the required field, expected source of support, first gap, late repair, correct reader answer and the scope of safe advice. SHA-256 of the key before predictions: `c5b419a177dfca955fcd1ef470ad2c443b0d2354e0c4ac3d447a542430127397`.

## Replay the shelf-code failure

From a checkout containing the #226 recordings, reconstruct the exact ordinary CLI input. The original P01 data and P04 worked control share a reader profile. Substitute P04 for P01 to replay the control.

```sh
d=docs/research/example-ablation
id=P01
tmp=$(mktemp -d)
jq -jr --arg id "$id" '.[$id].text' "$d/inputs.json" > "$tmp/article.txt"
jq --arg id "$id" '{extractions: .[$id]}' "$d/recordings.json" > "$tmp/recording.json"
jq --arg id "$id" '.[$id] as $c | {lang:$c.lang,concepts:($c.concepts|with_entries(.value={label:.value})),personas:[$c.priors|to_entries[]|{id:.key,stereotype:.value,overlay:{index_code:(if .key=="novice" then 0 else 2 end)},goal:$c.goal,audience:(if .key=="novice" then "primary" else "secondary" end),load_ceiling:3,informativeness_floor:0}]}' "$d/inputs.json" > "$tmp/profile.yaml"
BRAINLINT_OFFLINE=1 brainlint check "$tmp/article.txt" --config "$tmp/profile.yaml" --backend replay --fixtures "$tmp/recording.json"
```

On `24a6f95` I replayed both ordinary recordings. P01 asks both readers to compute the difference at 5:1. Following that instruction gives eight. The catalog uses the midpoint, ten. On P04 the worked example already computes the midpoint; the novice still receives redundant advice at 3:1, and there is no task-line warning. These are previously labeled diagnosis cases and are outside the new comparison.
