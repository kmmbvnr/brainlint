import json
from collections import Counter

from score451 import ARMS, CONTRACTS, HERE


def table(head, rows):
    print("| " + " | ".join(head.split("/")) + " |")
    print("|" + "---|" * (head.count("/") + 1))
    for row in rows:
        assert len(row) == head.count("/") + 1
        print("| " + " | ".join(map(str, row)) + " |")


def render(path):
    data = json.loads(path.read_text())
    print("""# Paired repair results

Each population has 24 positive opportunities and 48 control readings.
Both languages contribute half. Each route inherits the CLI detections
and cost when it replaces the edit. Source 1 adds verified evidence.
Good is confirmed useful. Upper includes disputed exact suggestions.
Conditional uses the number detected. Harm, unsupported facts and
needless questions count agreements on all outputs, including controls.
Unsettled fact and request counts include disagreements and uncertainty.
Controls show target detections on supplied and informed cases.
Seconds sum elapsed worker time and include inherited detection.""")
    for rule in ("LOD002", "LOD003"):
        print("\n##", rule)
        for lang in ("both", "en", "ru"):
            print(f"\n### {lang}\n")
            rows = []
            for a in (*ARMS, *CONTRACTS):
                for source in range(2 if a in CONTRACTS else 1):
                    all_, g, clear, known = [
                        Counter(data[f"{rule}|{a}|{source}|{lang}|{x}"])
                        for x in ("all", "gap", "clear", "known")
                    ]
                    rows.append(
                        [
                            a,
                            source,
                            f"{g['credit']}/{g['n']}",
                            g["upper"],
                            f"{g['credit']}/{g['den']}" if g["den"] else "—",
                            clear["hit"],
                            known["hit"],
                            all_["actions"],
                            all_["keep"],
                            all_["harm"],
                            all_["minority"],
                            all_["invention"],
                            all_["disputed_fact"],
                            all_["needless"],
                            all_["disputed_request"],
                            all_["pending"],
                            round(all_["cost"], 5),
                            round(all_["seconds"], 1),
                        ]
                    )
            table(
                "Route/Source/Good/Upper/Conditional/Clear/Known/Actions/Keep/Harm/Minority harm/"
                "Fact/Fact ?/Request/Request ?/Pending/USD/Seconds",
                rows,
            )
        rows = []
        for s in (0, 1):
            for level in ("credit", "upper"):
                r = data[f"{rule}|paired|{s}|{level}"]
                rows.append(
                    [
                        s,
                        level,
                        *[round(100 * r[key], 1) for key in ("mean", "lo", "hi")],
                        r["wins"],
                        r["ties"],
                        r["losses"],
                        r["sign_p"],
                    ]
                )
        print("\n### Ask minus write in percentage points\n")
        table("Source/Scenario/Mean/Low/High/Wins/Ties/Losses/Sign p", rows)


if __name__ == "__main__":
    render(HERE / "raw/metrics.json")
