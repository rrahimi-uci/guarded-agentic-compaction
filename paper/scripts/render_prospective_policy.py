"""Render the two manuscript tables from the calibrated decision and later outcomes."""

import argparse
from pathlib import Path

from pypi_provenance_pilot import read


def tables(directory):
    status = read(directory / "summary.json")["status"]
    frozen = read(directory / "freeze.json")
    lines = [
        r"\begin{center}\begin{tabular}{llrrrrl}",
        r"\toprule Project & Age & Calibration errors/$n$ & Upper (\%) & Later errors/$n$ & Later upper (\%) & Frozen action\\\midrule",
    ]
    for key, later in status["cells"].items():
        repo, age = key.split("@")
        cal = frozen[key]
        lines.append(
            f"{repo.split('/')[-1]} & {age} & {cal['k']}/{cal['n']} & {100 * cal['upper']:.2f} & "
            f"{later['k']}/{later['n']} & {100 * later['evaluation_upper_simultaneous']:.2f} & "
            + ("reuse" if cal["admit"] else "refresh")
            + r"\\"
        )
    lines.extend(
        [
            r"\bottomrule\end{tabular}\end{center}",
            r"\begin{center}\begin{tabular}{lrrrrr}",
            r"\toprule Policy & Reads avoided & Wrong statuses & Avoided (\%) & Wrong/incoming (\%) & Wrong/reused (\%)\\\midrule",
        ]
    )
    labels = {
        "fresh": "Always refresh",
        "stale": "Always reuse",
        "age7": r"Reuse at age $\geq 7$ days",
        "age30": "Reuse at age 30 days",
        "plugin": "Empirical risk",
        "bounded": "Confidence bound",
    }
    for key, label in labels.items():
        row = status["policies"][key]
        rates = ["---" if x is None else f"{100 * x:.2f}" for x in row["rates"]]
        lines.append(
            " & ".join([label, str(row["served"]), str(row["wrong"]), *rates]) + r"\\"
        )
    lines.append(r"\bottomrule\end{tabular}\end{center}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(tables(parser.parse_args().directory), end="")
