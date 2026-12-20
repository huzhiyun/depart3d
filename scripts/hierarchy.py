"""Keep locked structural labels separate from subordinate print detail."""
import numpy as np


def materialize(structure, detail, rules, colors, limit=4, *, diagnostic=False):
    """Map face arrays to strings. No mutation. Unknowns allowed only in diagnostics."""
    root, leaf = map(np.asarray, (structure, detail))
    if (root.ndim != 1 or not root.size or root.shape != leaf.shape or
            root.dtype.kind not in "iu" or leaf.dtype.kind not in "iu"):
        raise ValueError("expected parallel integer face arrays")
    if np.any((root < -1) | (root >= len(colors))) or (leaf < -1).any():
        raise ValueError("invalid label")
    if (root < 0).any() and not diagnostic:
        raise ValueError("unresolved structural labels")

    def pigment(value):
        if isinstance(value, bytes):
            value = value.decode("utf-8")
        if not isinstance(value, str) or not value.strip() or value.strip() != value or value == "?":
            raise ValueError("invalid color")
        return value

    result = np.full(root.shape, "?", object)
    assigned = root >= 0
    result[assigned] = np.asarray([pigment(color) for color in colors], object)[root[assigned]]
    for child in np.unique(leaf[leaf >= 0]):
        info = rules.get(int(child), rules.get(str(child)))
        if not info:
            raise ValueError("unknown detail")
        where = leaf == child
        if not assigned[where].all() or not np.all(root[where] == info["belongs_to"]):
            raise ValueError("detail crossed structural seam")
        if info.get("separate_pigment") is not None:
            if info.get("approved") is not True:
                raise ValueError("unapproved override")
            result[where] = pigment(info["separate_pigment"])
    if len(set(result[assigned])) > limit:
        raise ValueError("too many colors")
    return result.astype(str)


def assert_protected(before, after, mask):
    """Compare corresponding parent labels or palette tokens in protected zones."""
    a, b, fixed = map(np.asarray, (before, after, mask))
    if a.ndim != 1 or fixed.dtype.kind != "b" or fixed.shape != a.shape or b.shape != a.shape:
        raise ValueError("incompatible protected arrays")
    if not fixed.any() or not np.array_equal(a[fixed], b[fixed]):
        raise ValueError("empty or modified protected zone")
