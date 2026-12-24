"""The Plate object."""
import numpy as np

ROWS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def well_index(well):
    """'B07' or 'B7' -> (row, col), zero-based."""
    well = well.strip().upper()
    return ROWS.index(well[0]), int(well[1:]) - 1


def well_name(r, c, pad=True):
    return f"{ROWS[r]}{c + 1:02d}" if pad else f"{ROWS[r]}{c + 1}"


class Plate:
    """Plate values, shape [n_timepoints, rows, cols]. Masked wells are NaN and are skipped by platewise functions.

    Attributes: data, meta, times (seconds), plate_id, n_rows, n_cols, blank_subtracted.
    """

    def __init__(self, data, meta, times):
        self.data = np.asarray(data, dtype=float)
        self.meta = dict(meta)
        self.times = np.asarray(times, dtype=float)
        self.blank_subtracted = False
        self.source = None

    def __repr__(self):
        return f"Plate({self.plate_id!r}, {self.n_rows}x{self.n_cols}, timepoints={len(self.times)}, masked={int(np.isnan(self.data[-1]).sum())})"

    @property
    def plate_id(self):
        return self.meta.get("plate_id", "?")

    @property
    def n_rows(self):
        return self.data.shape[1]

    @property
    def n_cols(self):
        return self.data.shape[2]

    @property
    def is_kinetic(self):
        return len(self.times) > 1

    def copy(self):
        p = Plate(self.data.copy(), self.meta, self.times.copy())
        p.blank_subtracted = self.blank_subtracted
        p.source = self.source
        return p

    def value(self, well, t=-1):
        r, c = well_index(well)
        return float(self.data[t, r, c])

    def values(self, wells, t=-1):
        v = np.array([self.data[t][well_index(w)] for w in wells], dtype=float)
        return v[~np.isnan(v)]

    def wells(self):
        return [well_name(r, c) for r in range(self.n_rows) for c in range(self.n_cols)]

    def to_frame(self, t=-1):
        import pandas as pd
        rows = [(well_name(r, c), self.data[t, r, c]) for r in range(self.n_rows) for c in range(self.n_cols)]
        return pd.DataFrame(rows, columns=["well", "value"])

    def mask_wells(self, wells):
        """Copy with the given wells set to NaN."""
        p = self.copy()
        for w in wells:
            r, c = well_index(w)
            p.data[:, r, c] = np.nan
        return p

    def mask_edges(self, ring=1):
        """Copy with the outer `ring` rows/columns on every side set to NaN."""
        p = self.copy()
        p.data[:, :ring, :] = np.nan
        p.data[:, -ring:, :] = np.nan
        p.data[:, :, :ring] = np.nan
        p.data[:, :, -ring:] = np.nan
        p.meta["edges_masked"] = str(ring)
        return p

    def subtract_blank(self, layout, how="mean"):
        """Copy with the BLANK-well background subtracted from every well, per timepoint.

        how : 'mean' (default), 'median' or 'min'."""
        f = {"mean": np.nanmean, "median": np.nanmedian, "min": np.nanmin}[how]
        p = self.copy()
        rc = [well_index(w) for w in layout.wells_of("BLANK")]
        for t in range(p.data.shape[0]):
            p.data[t] -= f([p.data[t, r, c] for r, c in rc])
        p.blank_subtracted = True
        p.meta["blank"] = how
        return p

    def quadrant(self, q, scheme="block"):
        """96-well sub-plate of a 384-well plate.

        scheme='block' (default): q1 = rows A-H cols 1-12, q2 = rows A-H cols 13-24, q3 = rows I-P cols 1-12, q4 = rows I-P cols 13-24.
        scheme='interleaved': q1 = odd rows/odd cols (A1, A3, C1...), q2 = odd rows/even cols, q3 = even rows/odd cols, q4 = even rows/even cols.
        """
        if self.n_rows != 16:
            raise ValueError("quadrant() needs a 384-well plate")
        if scheme == "block":
            r0 = 0 if q in (1, 2) else 8
            c0 = 0 if q in (1, 3) else 12
            d = self.data[:, r0:r0 + 8, c0:c0 + 12]
        elif scheme == "interleaved":
            r0 = 0 if q in (1, 2) else 1
            c0 = 0 if q in (1, 3) else 1
            d = self.data[:, r0::2, c0::2]
        else:
            raise ValueError(scheme)
        p = Plate(d.copy(), self.meta, self.times.copy())
        p.meta["quadrant"] = f"{q} ({scheme})"
        p.blank_subtracted = self.blank_subtracted
        return p

    def at(self, t_index):
        """Single-timepoint copy."""
        p = Plate(self.data[t_index:t_index + 1].copy(), self.meta, self.times[t_index:t_index + 1].copy())
        p.blank_subtracted = self.blank_subtracted
        return p
