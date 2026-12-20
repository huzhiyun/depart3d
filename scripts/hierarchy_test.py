import numpy as np
from hierarchy import assert_protected, materialize

def rejects(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("unexpected acceptance")

# Outer garment, separate lining, strap and raised metal clasp.
root = np.array([0, 0, 1, 1, 2, 2, 3])
detail = np.array([-1, 8, -1, -1, -1, 9, -1])
palette = ["#0999DA", "#162B48", "#855333", "#E9A72B"]
rules = {8: dict(belongs_to=0), 9: dict(belongs_to=2)}
protected = (root == 0) | (root == 1)
base = materialize(root, detail, rules, palette)
ref = np.array(palette)[root]
assert np.array_equal(base, ref)
assert_protected(ref, base, protected)
bad = {8: dict(belongs_to=0, separate_pigment=palette[1]), 9: rules[9]}
rejects(lambda: materialize(root, detail, bad, palette))
bad[8]["approved"] = True
changed = materialize(root, detail, bad, palette)
assert changed[1] == palette[1]
rejects(lambda: assert_protected(base, changed, protected))
bad[8]["separate_pigment"] = "#990000"
rejects(lambda: materialize(root, detail, bad, palette))
rejects(lambda: materialize(root, np.roll(detail, 1), rules, palette))
rejects(lambda: materialize(root, detail, {}, palette))
unknown = root.copy()
unknown[0] = -1
rejects(lambda: materialize(unknown, detail, rules, palette))
assert materialize(unknown, detail, rules, palette, diagnostic=True)[0] == "?"
assert np.array_equal(base, materialize(root, detail, rules, palette))
print("PASS inheritance, crossed seam, unknowns, authorized override, protected zone, 4-color limit, replay")
