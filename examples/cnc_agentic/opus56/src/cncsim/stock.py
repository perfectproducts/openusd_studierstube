"""Arbitrary workpieces: closed mesh (USD, OBJ, STL) -> signed distance field for the milling FMU (NVIDIA Warp)."""
import pathlib, struct
import numpy as np
import warp as wp

def load_mesh(path):
    """returns points [mm], triangles"""
    p = pathlib.Path(path); s = p.suffix.lower()
    if s in (".usd", ".usda", ".usdc", ".usdz"):
        from pxr import Usd, UsdGeom
        st = Usd.Stage.Open(str(p)); k = UsdGeom.GetStageMetersPerUnit(st) * 1000; xc = UsdGeom.XformCache(); V, T, n = [], [], 0
        for prim in st.Traverse():
            if not prim.IsA(UsdGeom.Mesh): continue
            g = UsdGeom.Mesh(prim); x = np.array(xc.GetLocalToWorldTransform(prim)); v = np.array(g.GetPointsAttr().Get(), float); v = (np.c_[v, np.ones(len(v))] @ x)[:, :3] * k
            c = np.array(g.GetFaceVertexCountsAttr().Get()); i = np.array(g.GetFaceVertexIndicesAttr().Get()); o = np.r_[0, np.cumsum(c)]
            T += [(i[a] + n, i[a + j] + n, i[a + j + 1] + n) for a, q in zip(o, c) for j in range(1, q - 1)]; V.append(v); n += len(v)
        if not V: raise ValueError(f"no mesh in {p}")
        return np.vstack(V), np.array(T, np.int32)
    if s == ".stl":
        b = p.read_bytes(); n = struct.unpack("<I", b[80:84])[0] if len(b) > 84 else -1
        if len(b) == 84 + 50 * n: v = np.frombuffer(b[84:], np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))["v"].reshape(-1, 3).astype(float)
        else: v = np.array([l.split()[1:4] for l in b.decode().splitlines() if l.strip().startswith("vertex")], float)
        return v, np.arange(len(v), dtype=np.int32).reshape(-1, 3)
    if s == ".obj":
        V, T = [], []
        for l in p.read_text().splitlines():
            w = l.split()
            if w[:1] == ["v"]: V.append([float(x) for x in w[1:4]])
            elif w[:1] == ["f"]: q = [int(x.split("/")[0]) - 1 for x in w[1:]]; T += [(q[0], q[j], q[j + 1]) for j in range(1, len(q) - 1)]
        return np.array(V), np.array(T, np.int32)
    raise ValueError(f"unsupported workpiece format {s}")

@wp.kernel
def _sdf(mesh: wp.uint64, o: wp.vec3, h: float, nx: int, ny: int, out: wp.array(dtype=float)):
    t = wp.tid(); p = o + h * wp.vec3(float(t % nx), float((t // nx) % ny), float(t // (nx * ny)))
    q = wp.mesh_query_point_sign_winding_number(mesh, p, 1.0e6)
    out[t] = q.sign * wp.length(p - wp.mesh_eval_position(mesh, q.face, q.u, q.v))

def mesh_to_sdf(path, out, voxel=0.4, offset=(0, 0, 0)):
    """writes the .sdf file; returns (min, max) bounds in mm"""
    wp.config.quiet = True; wp.init(); v, t = load_mesh(path); v = v + np.array(offset, float); lo, hi = v.min(0), v.max(0)
    n = np.ceil((hi - lo) / voxel).astype(int) + 6; o = lo - 2.37 * voxel
    if np.prod(n.astype(float)) > 4e8: raise ValueError("voxel size too small for this workpiece")
    m = wp.Mesh(points=wp.array(v.astype(np.float32), dtype=wp.vec3), indices=wp.array(t.ravel(), dtype=int), support_winding_number=True); a = wp.zeros(int(np.prod(n)), dtype=float)
    wp.launch(_sdf, dim=len(a), inputs=[m.id, wp.vec3(*o.astype(np.float32)), float(voxel), int(n[0]), int(n[1]), a]); d = a.numpy()
    with open(out, "wb") as f: f.write(b"SDF1" + struct.pack("<3i4f", *map(int, n), voxel, *o)); f.write(d.astype("<f4").tobytes())
    return lo, hi
