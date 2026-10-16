"""Numerically compare two results JSON files (e.g. an archived file and a fresh re-run).

usage: python code/compare_json.py archived.json fresh.json [--tol 1e-9]
Exit status 1 if any numeric leaf differs by more than tol (relative) or any key set differs.
"""
import json, sys, math

def leaves(obj, prefix=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from leaves(v, f"{prefix}.{k}" if prefix else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from leaves(v, f"{prefix}[{i}]")
    else:
        yield prefix, obj

def main():
    a, b = sys.argv[1], sys.argv[2]
    tol = float(sys.argv[sys.argv.index("--tol") + 1]) if "--tol" in sys.argv else 1e-9
    A = dict(leaves(json.load(open(a)))); B = dict(leaves(json.load(open(b))))
    bad = 0
    for k in sorted(set(A) | set(B)):
        if k not in A or k not in B:
            print("KEY ONLY IN", "A" if k in A else "B", k); bad += 1; continue
        x, y = A[k], B[k]
        if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool):
            if (math.isnan(x) and math.isnan(y)):
                continue
            if abs(x - y) > tol * max(1.0, abs(x), abs(y)):
                print(f"DIFF {k}: {x} vs {y}"); bad += 1
        elif x != y:
            print(f"DIFF {k}: {x!r} vs {y!r}"); bad += 1
    print("compared", len(set(A) | set(B)), "leaves;", bad, "differences")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
