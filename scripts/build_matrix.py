"""Build data/matrix.csv from the front matter of all vendors/*.md files.

Columns: vendor, scope_basis, labels, last_verified, then every capability key in template order.
Capability values: yes | partial | partial_diy | no | not_stated.
"""
import csv
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "template" / "vendor.md"
VALUES = {"yes", "partial", "partial_diy", "no", "not_stated"}


def front_matter(path):
    text = path.read_text(encoding="utf-8")
    _, block, _ = text.split("---", 2)
    return yaml.safe_load(block)


def value(v):
    # YAML reads bare yes/no as booleans
    if isinstance(v, bool):
        return "yes" if v else "no"
    return v


def labels(meta):
    lab = meta.get("labels") or {}
    return "; ".join(f"{k}: {', '.join(v)}" for k, v in lab.items() if v)


def main():
    keys = list(front_matter(TEMPLATE)["capabilities"])
    rows, errors = [], []
    for path in sorted((ROOT / "vendors").glob("*.md")):
        meta = front_matter(path)
        caps = meta.get("capabilities", {})
        for k in caps:
            if k not in keys:
                errors.append(f"{path.name}: unknown capability {k}")
        vals = [value(caps.get(k, "not_stated")) for k in keys]
        errors += [f"{path.name}: {k} = {v}" for k, v in zip(keys, vals) if v not in VALUES]
        rows.append([meta["vendor"], meta.get("scope_basis"), labels(meta), meta.get("last_verified")] + vals)
    if errors:
        raise SystemExit("\n".join(errors))

    out = ROOT / "data" / "matrix.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["vendor", "scope_basis", "labels", "last_verified"] + keys)
        writer.writerows(rows)
    print(f"{len(rows)} vendors -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
