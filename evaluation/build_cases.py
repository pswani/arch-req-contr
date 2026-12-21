"""Synthetic authoring tool only. The benchmark reads the frozen files."""

import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).parent
DISTRACTORS = [
    "Show a cancellation receipt in the order history.",
    "Print the scheduled dispatch minute on the invoice.",
    "List the standard delivery price at checkout.",
    "Send an express order confirmation by email.",
    "Keep the original order number on the receipt.",
    "Show the expected shipping date on every label.",
    "Include a return address on every parcel.",
    "Email customers when payment clears.",
    "Record the delivery address before payment.",
    "Keep the shipping receipt with the order.",
]


def build():
    keys = []
    for split, n in [("dev", 2), ("test", 4)]:
        for category in ("direct", "three", "conditional", "compatible", "ambiguous", "missing"):
            for variant in range(n):
                ix = len(keys) + 1
                t = ix + 6 if split == "test" else ix + 32
                order = "express" if variant % 2 else "standard"
                noun = ("an " if order == "express" else "a ") + order
                prefix = f"For {order} orders, "
                low = variant if split == "test" else 6
                upper = t + variant
                accept = (
                    prefix
                    + f"accept cancellation requests from minute {low} through minute {upper} inclusive."
                )
                reject = f"Reject a cancellation requested at or after the scheduled dispatch minute for {noun} order."
                if variant == 2:
                    accept = accept.replace("standard orders", "all orders except express orders")
                if variant == 3:
                    reject = (
                        prefix
                        + "do not accept cancellation requests at or after the scheduled dispatch minute."
                    )
                lo, hi = {"three": (t - 6, t - 1), "compatible": (t + 1, t + 6)}.get(
                    category, (t, t + 4)
                )
                schedule = f"Schedule every {order} order for dispatch between minutes {lo} and {hi} inclusive, measured from placement."
                rules = [accept, reject, schedule]
                fields = [("accept", low, upper), ("trigger", 0, 60), ("schedule", lo, hi)]
                if category == "direct":
                    rules = [
                        accept,
                        prefix
                        + ("do not accept" if variant % 2 else "reject")
                        + f" cancellation requests from minute {t} through minute {t + 2} inclusive.",
                    ]
                    fields = [fields[0], ("reject", t, t + 2)]
                if category == "ambiguous":
                    rules[1] = (
                        prefix
                        + [
                            "reject cancellation requests shortly after checkout.",
                            "usually reject cancellation requests.",
                            "reject cancellation requests after release.",
                            "reject cancellation requests unless approved.",
                        ][variant]
                    )
                    fields[1] = ("unclear", 0, 60)
                if category == "missing":
                    rules = [accept, reject + f" See R{900 + ix}."]
                    fields = fields[:2]
                ids = [f"R{ix * 10 + 1000 + j}" for j in range(len(rules))]
                pack = dict(zip(ids, rules))
                other = "standard" if order == "express" else "express"
                pack[f"R{ix * 10 + 1009}"] = (
                    f"For {other} orders, reject cancellation requests from minute 0 through minute 60 inclusive."
                )
                rng = random.Random(ix)
                for j, text in enumerate(rng.sample(DISTRACTORS, 6)):
                    pack[f"R{ix * 10 + 1003 + j}"] = text
                lines = [f"{i} {text}" for i, text in pack.items()]
                rng.shuffle(lines)
                path = ROOT / "packs" / f"{split}-{ix:02}"
                path.mkdir(exist_ok=True, parents=True)
                md = "# Order policies\n\n" + "\n\n".join(lines) + "\n"
                (path / "orders.md").write_text(md)
                question = [
                    f"May a customer cancel a {order} order at minute {t}?",
                    f"At minute {t}, is cancellation allowed for {order} orders?",
                    f"Can I cancel my {order} purchase at minute {t}?",
                    f"Must we accept a cancellation for an {order} order at minute {t}?",
                ][variant]
                keys.append(
                    dict(
                        name=path.name,
                        split=split,
                        category=category,
                        order=order,
                        minute=t,
                        inputs=[0, 60],
                        question=question,
                        expected=dict(
                            direct="conflict",
                            three="conflict",
                            conditional="conditional",
                            compatible="clear",
                            ambiguous="clarify",
                            missing="incomplete",
                        )[category],
                        relevant=ids,
                        verified=dict(zip(ids, fields)),
                        sha256=hashlib.sha256(md.encode()).hexdigest(),
                    )
                )
    (ROOT / "key.json").write_text(json.dumps(keys, indent=2) + "\n")


if __name__ == "__main__":
    build()
