
import numpy as np
import warnings
from gwyfile.objects import GwyContainer, GwyDataField
from matplotlib.colors import ListedColormap
import numpy as np

def hertz_model(delta, E, R, nu=0.5, h=None):

    F = (4/3) * E / (1 - nu**2) * np.sqrt(R) * delta**1.5

    # No Bottom Effect Correction
    if h is None:
        return F

    # Garcia / Podestà Bottom Effect Correction
    chi = np.sqrt(R * delta) / h

    bec = (
        1
        + 1.133 * chi
        + 1.497 * chi**2
        + 1.469 * chi**3
        + 0.755 * chi**4
    )

    return F * bec




def dmt_model(delta, E, R, adhesion, nu=0.5, h=None):
    return hertz_model(delta, E, R, nu, h) - adhesion






def save_to_gwy(data: np.ndarray, filename: str, title: str, unit: str = ""):

    # Create a container
    container = GwyContainer()
    
    # Add data field
    container['/0/data/title'] = title
    container['/0/data/unit'] = unit
    container['/0/data'] = GwyDataField(data)
    
    # Write to file
    container.tofile(filename)
    print(f"✅ Saved .gwy file: {filename}")



pos = np.array([0.0, 0.333333, 0.666667, 1.0])

rgb = np.array([
    [0.000000, 0.000000, 0.000000],
    [0.345098, 0.109804, 0.000000],
    [0.737255, 0.501961, 0.000000],
    [0.988235, 0.988235, 0.501961],
])

N = 4096
x = np.linspace(0, 1, N)
lut = np.empty((N, 3))

for i in range(3):
    lut[:, i] = np.interp(x, pos, rgb[:, i])

GWYDDION_GOLD = ListedColormap(lut, name="gwyddion_gold")



def find_piecewise_contact(
        z,
        force,
        min_seg_points=5,
        slope_ratio_min=2.0,
        continuity_penalty=None,
        enforce_continuity=True,
        require_positive_contact_slope=True,
        min_contact_slope=0.0,
        invert_z=False,
        search_z_min=None,
        verbose=False):
    warnings.filterwarnings('error', category=np.RankWarning)

    z = np.asarray(z)
    force = np.asarray(force)
    if invert_z:
        z = -z
    N = len(force)
    if N < 2 * min_seg_points:
        return None

    # auto noise estimation
    noise_level = np.std(force[:min_seg_points]) * 3 or 1e-12

    # auto-scale continuity penalty if None
    if continuity_penalty is None:
        f_std = np.std(force)
        if f_std < 1e-12: f_std = 1e-12
        continuity_penalty = (1.0 / f_std**2) * 1e4

    best = None
    best_score = np.inf

    if search_z_min is not None:
        valid_indices = np.where(z >= search_z_min)[0]
        if len(valid_indices) == 0:
            return None
        search_start = max(min_seg_points, valid_indices[0])
    else:
        search_start = min_seg_points

    for i in range(search_start, N - min_seg_points):
        x1, y1 = z[:i+1], force[:i+1]
        x2, y2 = z[i+1:], force[i+1:]

        if x1.size < 2 or x2.size < 2: continue

        try:
            b0, a0 = np.polyfit(x1, y1, 1)
            b1, a1 = np.polyfit(x2, y2, 1)
        except Exception:
            continue

        if np.abs(b1) < min_contact_slope:
            continue

        # robust Huber loss
        def robust_loss(r, delta=noise_level):
            absr = np.abs(r)
            return np.where(absr < delta, 0.5 * absr**2, delta*(absr - 0.5*delta))

        ssr = np.sum(robust_loss(y1 - (a0 + b0*x1))) + \
              np.sum(robust_loss(y2 - (a1 + b1*x2)))

        x_c = z[i]
        jump = (a0 + b0*x_c) - (a1 + b1*x_c)
        score = ssr + (continuity_penalty * jump**2 if enforce_continuity else 0)

        eps = 1e-12
        slope_ratio = np.abs(b1) / (np.abs(b0) + eps)

        if require_positive_contact_slope and b1 <= 0:
            continue
        if slope_ratio < slope_ratio_min:
            continue

        if score < best_score:
            best_score = score
            best = {
                'index': i,
                'a0': a0, 'b0': b0,
                'a1': a1, 'b1': b1,
                'ssr': ssr,
                'disc': jump,
                'score': score,
                'slope_ratio': slope_ratio,
                'noise_level': noise_level,
                'continuity_penalty': continuity_penalty
            }

    if best is None and slope_ratio_min > 0:
        if verbose:
            print("Relaxing slope_ratio_min → 0 and retrying.")

        return find_piecewise_contact(
            z,
            force,
            min_seg_points=min_seg_points,
            slope_ratio_min=0.0,
            continuity_penalty=continuity_penalty,
            enforce_continuity=enforce_continuity,
            require_positive_contact_slope=require_positive_contact_slope,
            min_contact_slope=min_contact_slope,
            invert_z=invert_z,
            search_z_min=search_z_min,
            verbose=verbose
        )
    return best
# ---------- End helper ----------

