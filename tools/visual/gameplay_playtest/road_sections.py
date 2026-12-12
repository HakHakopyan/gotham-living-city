"""Derive matching edge coordinates from the sampled street axis and cross-sections."""

import math


def edges(sections):
    if len(sections) < 2:
        raise ValueError("A street needs at least two cross-sections")
    near, far = [], []
    for i, (x, y, near_width, far_width) in enumerate(sections):
        if not all(map(math.isfinite, (x, y, near_width, far_width))) or min(near_width, far_width) <= 0:
            raise ValueError(f"Invalid road cross-section at index {i}")
        before = sections[max(i - 1, 0)]
        after = sections[min(i + 1, len(sections) - 1)]
        if i and (x, y) == tuple(before[:2]):
            raise ValueError(f"Consecutive sections share the same center at index {i}")
        dx, dy = after[0] - before[0], after[1] - before[1]
        span = math.hypot(dx, dy)
        if span == 0:
            raise ValueError(f"Undefined road heading at index {i}")
        nx, ny = -dy / span, dx / span
        near.append((x + near_width * nx, y + near_width * ny))
        far.append((x - far_width * nx, y - far_width * ny))
    return near, far
