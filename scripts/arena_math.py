"""Shared mathematical profile of the Beystadium bowl (1 Blender unit = 1 cm).

Used by BOTH build_arena.py (mesh generation) and Gate 4 shot animation (exact surface contact).
"""
import math
from mathutils import Vector

DISH_CENTER_R = 14.8   # inner tornado battle floor radius (cm)
RIDGE_OUTER_R = 16.0   # tornado ridge outer radius (cm)
WALL_OUTER_R = 20.4    # upper wall before rim (cm)
RIM_OUTER_R = 23.2     # outer rim diameter ~46.4 cm


def stadium_z(r):
    """Exact height (cm) of the Beystadium inner dish surface at radial distance r (cm)."""
    if r <= DISH_CENTER_R:
        u = r / DISH_CENTER_R
        return 3.4 * (u ** 2.15)
    elif r <= RIDGE_OUTER_R:
        t = (r - DISH_CENTER_R) / (RIDGE_OUTER_R - DISH_CENTER_R)
        return 3.4 + 0.60 * (0.5 - 0.5 * math.cos(math.pi * t))
    elif r <= WALL_OUTER_R:
        t = (r - RIDGE_OUTER_R) / (WALL_OUTER_R - RIDGE_OUTER_R)
        return 4.0 + 3.00 * (t ** 1.35)
    else:
        return 7.00


def stadium_surface_normal(x, y):
    """Outward upward surface normal (unit Vector) of the bowl at (x, y)."""
    r = math.hypot(x, y)
    if r < 1e-4:
        return Vector((0.0, 0.0, 1.0))
    eps = 0.05
    dz_dr = (stadium_z(r + eps) - stadium_z(max(0.0, r - eps))) / (2.0 * eps)
    nx = -(x / r) * dz_dr
    ny = -(y / r) * dz_dr
    return Vector((nx, ny, 1.0)).normalized()
