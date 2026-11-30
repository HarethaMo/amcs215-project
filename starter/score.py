"""Grade answers and compute the metrics.

    python starter/score.py runs/mine/loop_test.jsonl --baseline baseline/loop_test.jsonl.gz

A sample is graded on its final answer only: the last \\boxed{...} after </think>. A sample that never closes its
thinking block (it ran out of tokens) has no answer and counts as wrong. Answers are compared with math-verify, so
e.g. \\frac{1}{2}, 0.5 and 1/2 match.

Standard errors are computed over problems: the k samples of a problem are averaged first.
"""
import argparse
import gzip
import json
import math
from collections import defaultdict
from statistics import mean, stdev

from math_verify import parse, verify


def read_jsonl(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt") as f:
        return [json.loads(line) for line in f if line.strip()]


def last_boxed(text):
    """Content of the last \\boxed{...} in `text` (with balanced braces), or None."""
    start = max(text.rfind("\\boxed"), text.rfind("\\fbox"))
    i = text.find("{", start)
    if start < 0 or i < 0:
        return None
    depth = 0
    for j in range(i, len(text)):
        depth += {"{": 1, "}": -1}.get(text[j], 0)
        if depth == 0:
            return text[i + 1 : j]
    return None


def grade(response, gold):
    """Return (predicted answer or None, correct)."""
    if "</think>" not in response:  # never finished thinking, so no answer
        return None, False
    pred = last_boxed(response.split("</think>", 1)[1])
    if pred is None:
        return None, False
    try:
        correct = bool(verify(parse(f"${gold}$"), parse(f"$\\boxed{{{pred}}}$")))
    except Exception:  # parsing timeouts or sympy errors
        correct = False
    return pred, correct or "".join(pred.split()) == "".join(gold.split())


def mean_se(values):
    values = list(values)
    return mean(values), stdev(values) / math.sqrt(len(values)) if len(values) > 1 else float("nan")


def accuracy_per_problem(records):
    groups = defaultdict(list)
    for r in records:
        groups[r["id"]].append(r["correct"])
    return {pid: mean(c) for pid, c in groups.items()}


def summary(records, baseline=None):
    acc = accuracy_per_problem(records)
    m, se = mean_se(acc.values())
    finished = [r for r in records if r["finish_reason"] != "length"]
    lines = [
        f"  problems    {len(acc)} ({len(records)} samples)",
        f"  accuracy    {100 * m:.1f}% ± {100 * se:.1f}",
        f"  unfinished  {100 * (1 - len(finished) / len(records)):.1f}% of samples ran out of tokens"
        + (f" (accuracy of the finished ones: {100 * mean(r['correct'] for r in finished):.1f}%)" if finished else ""),
        f"  tokens      {mean(r['num_tokens'] for r in records):.0f} generated per sample on average",
    ]
    if baseline is not None:
        base = accuracy_per_problem(baseline)
        common = [pid for pid in acc if pid in base]
        if not common:
            raise SystemExit("the run and the baseline have no problems in common (wrong baseline file?)")
        d, d_se = mean_se(acc[pid] - base[pid] for pid in common)
        lines.append(f"  vs baseline {100 * d:+.1f} ± {100 * d_se:.1f} accuracy points (paired over {len(common)} problems)")
    return "\n".join(lines)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("runs", nargs="+", help="generation files written by starter/generate.py")
    p.add_argument("--baseline", help="baseline generations for a paired comparison, e.g. baseline/math500.jsonl.gz")
    args = p.parse_args()
    baseline = read_jsonl(args.baseline) if args.baseline else None
    for path in args.runs:
        print(path)
        print(summary(read_jsonl(path), baseline))
