"""Compute SUS scores from complete, anonymous questionnaires only."""

import argparse
import csv
import json
from statistics import mean, stdev, median
from pathlib import Path

COLUMNS = [f"Q{i}" for i in range(1, 11)]


def score(answers):
    if len(answers) != 10 or any(type(x) != int or x not in range(1, 6) for x in answers):
        raise ValueError("Expected ten integer responses from 1 to 5")
    return 2.5 * sum(x - 1 if i % 2 == 0 else 5 - x for i, x in enumerate(answers))


def summarize(path):
    scores = []
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f)
        if next(rows, None) != COLUMNS:
            raise ValueError("Expected Q1 through Q10, in order")
        for line, row in enumerate(rows, 2):
            try:
                scores.append(score([int(x) for x in row]))
            except ValueError as e:
                raise ValueError(f"Invalid response on line {line}") from e
    return dict(
        n=len(scores),
        mean=mean(scores) if scores else None,
        median=median(scores) if scores else None,
        sd=stdev(scores) if len(scores) > 1 else None,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv")
    print(json.dumps(summarize(parser.parse_args().csv), indent=2))
