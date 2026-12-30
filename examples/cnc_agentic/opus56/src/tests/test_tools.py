"""Tool geometry and spindle direction must fit together: right-hand cutters, M3 clockwise seen from above."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import numpy as np, pytest
from cncsim.geom import Part
from cncsim.scene import fluted, spindle_angle

@pytest.mark.parametrize("n,helix", [(4, 38), (2, 30)])
def test_flutes_are_right_handed(n, helix):
    p = Part(); R = .005; fluted(p, R, 0, .02, n, helix); P = np.vstack(p.p)[:-2].reshape(-1, n * 10, 3); a = np.unwrap(np.arctan2(P[:, 0, 1], P[:, 0, 0])); d = np.diff(a)
    assert (d > 0).all()                                                                  # counterclockwise going up = right hand
    assert np.degrees(np.arctan(d * R / np.diff(P[:, 0, 2]))) == pytest.approx(helix, abs=.1)

def test_fluted_surface_points_outwards():
    p = Part(); fluted(p, .005, 0, .02); V = np.vstack(p.p); vol = sum(V[f[0]] @ np.cross(V[f[i]], V[f[i + 1]]) for f in p.f for i in range(1, len(f) - 1)) / 6; assert vol > 0

def test_m3_turns_clockwise_seen_from_above():
    a = np.unwrap(spindle_angle(np.full(50, 100.), .02), period=360); assert a[-1] - a[0] == pytest.approx(-49 * 100 * 6 * .02)
