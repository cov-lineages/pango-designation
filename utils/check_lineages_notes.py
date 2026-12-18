"""
Check the lineages designated in lineages.csv against the lineages described in lineage_notes.txt.
If they match, exit with code 0.  If there are discrepancies, exit with code 1.
"""

import csv
from collections import Counter
import subprocess
import sys


# These lineages don't have directly observed sequences and are defined as the putative
# common ancestor of their sublineages.  Therefore, there are no sequences for them in lineages.csv,
# so it's OK that they are in lineage_notes.txt but not in lineages.csv.
lineages_ignore_not_in_csv = set(["B.1.1.529", "B.1.640", "BA.3.2"])


def load_lineages(lineages_file):
    lineages = Counter()
    with open(lineages_file, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            lineage = row['lineage'].strip()
            if lineage:
                lineages[lineage] += 1
    return lineages


def load_notes(notes_file):
    notes = set()
    with open(notes_file, 'r') as f:
        reader = csv.DictReader(f, delimiter='\t')
        for row in reader:
            lineage = row['Lineage'].strip()
            # Ignore withdrawn lineages (those starting with '*')
            if lineage and not lineage.startswith('*'):
                notes.add(lineage)
    return notes


def warn_on_shrink(lineages_file, counts):
    # Pre-commit hides unstaged edits. Compare the proposed file with HEAD.
    if subprocess.run(["git", "rev-parse", "--verify", "--quiet", "HEAD"],
                      stdout=subprocess.DEVNULL).returncode:
        return
    diff = subprocess.check_output(
        ["git", "diff", "--no-color", "--no-ext-diff", "--no-textconv",
         "--no-renames", "-U0", "HEAD", "--", lineages_file], text=True)
    delta = Counter()
    for line in diff.splitlines():
        if line.startswith(("+", "-")) and "," in line:
            lineage = line.rsplit(",", 1)[1].strip()
            delta[lineage] += 1 if line[0] == "+" else -1
    for lineage, change in sorted(delta.items()):
        after = counts[lineage]
        if change < 0 and 0 < after < 10:
            print(f"WARNING {lineage} dropped from {after - change} to {after} direct assignments. "
                  "Review whether more representative sequences are available.")


def check_lineages_notes(lineages_file, notes_file):
    counts = load_lineages(lineages_file)
    if "--warn-on-shrink" in sys.argv:
        warn_on_shrink(lineages_file, counts)
    csv = set(counts)
    notes = load_notes(notes_file) - lineages_ignore_not_in_csv

    if csv == notes:
        sys.exit(0)
    else:
        csv_not_notes = csv - notes
        notes_not_csv = notes - csv
        if csv_not_notes:
            print("\nError: Lineages in lineages.csv but not in lineage_notes.txt:")
            for lineage in sorted(csv_not_notes):
                print(f"  {lineage}")
        if notes_not_csv:
            print("\nError: Lineages in lineage_notes.txt but not in lineages.csv:")
            for lineage in sorted(notes_not_csv):
                print(f"  {lineage}")
        sys.exit(1)


if __name__ == "__main__":
    check_lineages_notes("lineages.csv", "lineage_notes.txt")
