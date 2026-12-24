"""Reading and writing .pwx plate files.

PWX format (version 2)::

    #PWX 2
    # key: value            header metadata (plate_id, reader, format, gain, edge_risk, timepoints, linear_window, ...)
    @t=0                    optional block marker for kinetic reads (seconds)
    A<TAB>v1<TAB>v2 ...     one row per plate row, one value per column (raw detector counts)
"""
import glob
import os
import numpy as np
from .plate import Plate, ROWS


def read_plate(path, apply_gain=False, dtype=float):
    """Read a .pwx file.

    Parameters
    ----------
    path : str
    apply_gain : bool, default False
        Divide the raw counts by the header `gain` value.
    dtype : numpy dtype

    Returns
    -------
    Plate with data of shape [n_timepoints, rows, cols].
    """
    meta, blocks, cur, times = {}, [], None, []
    with open(path) as f:
        first = f.readline().strip()
        if not first.startswith("#PWX"):
            raise ValueError(f"{path}: not a PWX file")
        meta["pwx_version"] = first.split()[-1]
        for line in f:
            line = line.rstrip("\n")
            if not line.strip():
                continue
            if line.startswith("#"):
                k, _, v = line[1:].partition(":")
                meta[k.strip()] = v.strip()
            elif line.startswith("@t="):
                times.append(float(line[3:]))
                cur = []
                blocks.append(cur)
            else:
                if cur is None:
                    times.append(0.0)
                    cur = []
                    blocks.append(cur)
                parts = line.split("\t")
                cur.append([float(x) for x in parts[1:]])
    data = np.array(blocks, dtype=dtype)
    if apply_gain:
        data = data / float(meta.get("gain", 1.0))
        meta["gain_applied"] = "yes"
    p = Plate(data, meta, np.array(times))
    p.source = os.path.abspath(path)
    return p


def read_plates(pattern, **kw):
    """Read every .pwx file matching a glob pattern -> {plate_id: Plate}."""
    out = {}
    for f in sorted(glob.glob(pattern)):
        p = read_plate(f, **kw)
        out[p.plate_id] = p
    return out


def write_plate(plate, path, fmt="{:.0f}"):
    """Write a Plate back to .pwx (values written as they are in memory)."""
    with open(path, "w") as f:
        f.write(f"#PWX {plate.meta.get('pwx_version', '2')}\n")
        for k, v in plate.meta.items():
            if k != "pwx_version":
                f.write(f"# {k}: {v}\n")
        kinetic = len(plate.times) > 1
        for t, blk in zip(plate.times, plate.data):
            if kinetic:
                f.write(f"@t={int(t)}\n")
            for r, row in enumerate(blk):
                f.write(ROWS[r] + "\t" + "\t".join(fmt.format(v) for v in row) + "\n")
