import numpy as np
import matplotlib.pyplot as plt
from tkinter import Tk
from tkinter.filedialog import askopenfilenames, askopenfilename
from tkinter import messagebox
import re
import gwyfile
from scipy.optimize import curve_fit
import scipy.stats as stats
import os
from pathlib import Path
import sys
import tkinter as tk
import pandas as pd
# ==========================
# PARAMETER INPUT INTERFACE
# ==========================
def get_user_parameters():
# ---------- Tooltip class ----------
    class ToolTip:
        def __init__(self, widget, text):
            self.widget = widget
            self.text = text
            self.tip_window = None
            widget.bind("<Enter>", self.show_tip)
            widget.bind("<Leave>", self.hide_tip)

        def show_tip(self, event=None):
            if self.tip_window or not self.text:
                return
            
            x, y, _, _ = self.widget.bbox("insert")
            x += self.widget.winfo_rootx() + 25
            y += self.widget.winfo_rooty() + 20

            self.tip_window = tw = tk.Toplevel(self.widget)
            tw.wm_overrideredirect(True)
            tw.wm_geometry(f"+{x}+{y}")

            label = tk.Label(
                tw,
                text=self.text,
                justify="left",
                background="#F0E5E5",
                relief="solid",
                borderwidth=1,
                font=("Arial", 11)
            )
            label.pack(ipadx=6, ipady=4)

        def hide_tip(self, event=None):
            if self.tip_window:
                self.tip_window.destroy()
                self.tip_window = None

    # ---------- Main Window ----------
    root = tk.Tk()
    root.title("AFM Analysis Parameters")
    root.geometry("950x760")
    root.resizable(True, True)

    # === PARAMETERS (Definitions) ===
    parameters = [
        ("Spring Constant", "spring_constant", 0.0983, "N/m",
        "AFM cantilever spring constant used to convert deflection to force."),
        ("Deflection Sensitivity", "defl_sens", 52.92, "nm/V",
        "Photodetector sensitivity for converting voltage to displacement."),
        ("WMNMA Amplitude Correction", "WMNMA_AMP_Correction", 0.96

         , "",
        "Amplitude correction factor for WMNMA."),
        ("Time Delay Factor", "Time_delay_factor", 38, "us",
        "Time delay correction factor in seconds."),
        ("Tip Radius", "tip_radius", 2, "nm",
        "AFM tip radius used in Hertz model."),
        ("Downsample Factor", "downsample_factor", 5, "",
        "Factor to downsample curves for faster processing."),
        ("No. of pixels in X-axis", "x_pixels", 100, "",
         "Total no. of pixels in X-axis in the image/force map."),
        ("No. of pixels in Y-axis", "y_pixels", 100, "",
         "Total no. of pixels in Y-axis in the image/force map."),
        ("Baseline Start Fraction", "baseline_start_fraction", 0.05, "",
        "Start fraction of curve used for baseline flattening."),
        ("Baseline End Fraction", "baseline_end_fraction", 0.65, "",
        "End fraction of curve used for baseline flattening."),
        ("Clip Data Start", "clip_data_start", 100, "points",
        "Number of points removed from start of each curve."),
        ("Clip Data End", "clip_data_end", 10, "points",
        "Number of points removed from end of each curve."),
        ("Scan Size X", "scan_size_x", 1.0, "µm",
        "Scan width in X direction."),
        ("Scan Size Y", "scan_size_y", 1.0, "µm",
        "Scan width in Y direction."),
        ("Sampling Rate", "Sampling_rate", 1, "MHz",
        "Acquisition sampling rate."),
        ("Max Fits To Plot", "max_fits_to_plot", 6, "",
        "Maximum number of fitted curves to visualize."),
        ("Plot Interval", "plot_interval", 15, "",
        "Interval between plotted curves."),
        ("Max Curve Index To Plot", "max_curve_index_to_plot", 100, "",
        "Maximum curve index to plot."),
        ("Apply Bottom Effect", "use_bec", "1", "",
        "0 = No BEC, 1 = Apply Garcia/Podestà BEC"),
        ("Height Threshold", "height_threshold", "5.4", "nm",
        "Height separating DOPC and DPPC"),
        ("DOPC Thickness", "h_dopc", "5", "nm",
        "Thickness assigned to DOPC"),
        ("DPPC Thickness", "h_dppc", "5", "nm",
        "Thickness assigned to DPPC"),
    ]
    entries = {}
    
    # ---------- Layout (2 parameters per row) ----------
    for i, (label_text, var_name, default_value, unit, tooltip_text) in enumerate(parameters):
        row = i // 2
        col_block = i % 2
        base_col = col_block * 3
        # Label
        label = tk.Label(root, text=label_text, font=("Arial", 12))
        label.grid(row=row, column=base_col, sticky="w", padx=25, pady=12)
        ToolTip(label, tooltip_text)
        # Entry
        var = tk.StringVar(value=default_value)
        entry = tk.Entry(root, textvariable=var, width=14, font=("Arial", 12))
        entry.grid(row=row, column=base_col + 1, padx=10, pady=12)

        # Unit column
        unit_label = tk.Label(root, text=unit, font=("Arial", 12), fg="gray30")
        unit_label.grid(row=row, column=base_col + 2, sticky="w")

        entries[var_name] = var

    # ---------- Hertz Fitting Range Mode ----------
    hertz_row = (len(parameters) + 1) // 2 + 1
    mode_frame = tk.LabelFrame(root, text="Hertz Fitting Range Mode", font=("Arial", 14))
    mode_frame.grid(row=hertz_row, column=0, columnspan=6, pady=20, padx=20, sticky="ew")

    range_mode = tk.StringVar(value="fixed")

    # ---------- Noise-based option ----------
    tk.Radiobutton(
        mode_frame,
        text="Noise-based Min + Max Fraction",
        variable=range_mode,
        value="noise",
        font=("Arial", 12)
    ).grid(row=0, column=0, sticky="w", padx=20, pady=8)

    tk.Label(mode_frame, text="Noise multiplier (× baseline noise):").grid(row=1, column=0, sticky="w", padx=40)
    noise_multiplier_entry = tk.Entry(mode_frame, width=10)
    noise_multiplier_entry.insert(0, "2")  # default
    noise_multiplier_entry.grid(row=1, column=1, sticky="w", padx=10)

    tk.Label(mode_frame, text="Max force fraction (× max(force)) :").grid(row=2, column=0, sticky="w", padx=40)
    max_fraction_entry = tk.Entry(mode_frame, width=10)
    max_fraction_entry.insert(0, "1")  # default
    max_fraction_entry.grid(row=2, column=1, sticky="w", padx=10)

    # ---------- Fixed option ----------
    tk.Radiobutton(
        mode_frame,
        text="Fixed Min + Fixed Max",
        variable=range_mode,
        value="fixed",
        font=("Arial", 12)
    ).grid(row=3, column=0, sticky="w", padx=20, pady=8)

    tk.Label(mode_frame, text="Fixed Min (nN):").grid(row=4, column=0, sticky="w", padx=40)
    fixed_min_entry = tk.Entry(mode_frame, width=10)
    fixed_min_entry.insert(0, "0")
    fixed_min_entry.grid(row=4, column=1, sticky="w", padx=10)

    tk.Label(mode_frame, text="Fixed Max (nN):").grid(row=5, column=0, sticky="w", padx=40)
    fixed_max_entry = tk.Entry(mode_frame, width=10)
    fixed_max_entry.insert(0, "0.4")
    fixed_max_entry.grid(row=5, column=1, sticky="w", padx=10)


    # ---------- Run Button ----------
    def submit():
        root.quit()

    run_button = tk.Button(
        root,
        text="Run Analysis",
        font=("Arial", 12, "bold"),
        height=2,
        width=30,
        command=submit
    )
    run_button.grid(row=hertz_row , column=1, columnspan=6, pady=35)
    
    root.mainloop()
    values = {k: float(v.get()) for k, v in entries.items()}
    # ---------- Gather all values ----------
    values["fit_mode"] = range_mode.get()
    if range_mode.get() == "noise":
        values["noise_multiplier"] = float(noise_multiplier_entry.get())
        values["max_fraction"] = float(max_fraction_entry.get())
        values["fixed_min"] = None
        values["fixed_max"] = None
    else:  # fixed
        values["fixed_min"] = float(fixed_min_entry.get())
        values["fixed_max"] = float(fixed_max_entry.get())
        values["noise_multiplier"] = None
        values["max_fraction"] = None

    root.destroy()
    return values



params = get_user_parameters()

spring_constant       = params["spring_constant"]
defl_sens             = params["defl_sens"]
WMNMA_AMP_Correction  = params["WMNMA_AMP_Correction"]
Time_delay_factor     = params["Time_delay_factor"]
tip_radius            = params["tip_radius"]
use_bec = bool(int(params["use_bec"]))
height_threshold = params["height_threshold"]
h_dopc = params["h_dopc"]
h_dppc = params["h_dppc"]
X_pixels              = int(params["x_pixels"])
Y_pixels              = int(params["y_pixels"])
baseline_start_fraction = params["baseline_start_fraction"]
baseline_end_fraction   = params["baseline_end_fraction"]
max_fits_to_plot      = int(params["max_fits_to_plot"])
plot_interval         = int(params["plot_interval"])
max_curve_index_to_plot = int(params["max_curve_index_to_plot"])
clip_data_start       = int(params["clip_data_start"])
clip_data_end         = int(params["clip_data_end"])
scan_size_x           = params["scan_size_x"]
scan_size_y           = params["scan_size_y"]
Sampling_rate         = params["Sampling_rate"]
downsample_factor     = params["downsample_factor"]
hist_bin              = 50


# ==========================
# REST OF the CODE 
# ==========================


repo_src = Path(__file__).resolve().parents[1]
if str(repo_src) not in sys.path:
    sys.path.insert(0, str(repo_src))

from common.fitting_models import hertz_model, find_piecewise_contact, save_to_gwy


# === Batch file selection ===
# The actual measurement files are selected together below.
# ============================================================
# BATCH FILE SELECTION
# ============================================================
Tk().withdraw()

print("\nSelect ALL Fast In Deflection and WaveMode Free Wave .txt files.")
print("The program will pair them automatically using the P-number in the filename.\n")

selected_files = askopenfilenames(
    title="Select ALL Fast In Deflection + WaveMode Free Wave files",
    filetypes=[("Text files", "*.txt")]
)

if not selected_files:
    raise SystemExit("No measurement files selected.")


def get_pair_id(path):
    """Extract e.g. P1_1, P2_1, etc. from the filename."""
    name = os.path.basename(path)
    match = re.search(r'(P\d+_\d+)', name, flags=re.IGNORECASE)
    return match.group(1).upper() if match else None


def _normalized_filename(path):
    """Lowercase filename with punctuation/underscores treated as spaces."""
    name = os.path.basename(path).lower()
    return re.sub(r"[^a-z0-9]+", " ", name).strip()


def is_deflection_file(path):
    name = _normalized_filename(path)
    return "forward fast in deflection" in name


def is_freewave_file(path):
    name = _normalized_filename(path)
    return "wavemode free wave" in name


def build_file_pairs(files):
    pairs = {}
    unrecognized = []

    for path in files:
        pair_id = get_pair_id(path)
        if pair_id is None:
            unrecognized.append(path)
            continue

        if is_deflection_file(path):
            pairs.setdefault(pair_id, {})["deflection"] = path
        elif is_freewave_file(path):
            pairs.setdefault(pair_id, {})["freewave"] = path
        else:
            unrecognized.append(path)

    complete_pairs = []
    problems = []

    def pair_sort_key(pair_id):
        m = re.match(r'P(\d+)_(\d+)', pair_id)
        return (int(m.group(1)), int(m.group(2))) if m else (999999, 999999)

    for pair_id in sorted(pairs, key=pair_sort_key):
        entry = pairs[pair_id]
        if "deflection" not in entry:
            problems.append(f"{pair_id}: missing Fast In Deflection file")
        elif "freewave" not in entry:
            problems.append(f"{pair_id}: missing WaveMode Free Wave file")
        else:
            complete_pairs.append((pair_id, entry["deflection"], entry["freewave"]))

    if unrecognized:
        problems.append("Unrecognized filename(s):\n" + "\n".join(
            os.path.basename(p) for p in unrecognized
        ))

    return complete_pairs, problems


file_pairs, pairing_problems = build_file_pairs(selected_files)

if pairing_problems:
    print("\nPairing warnings:")
    for problem in pairing_problems:
        print("  -", problem)

if not file_pairs:
    raise SystemExit("No complete Deflection + Free Wave pairs were found.")

print("\nPairs found:")
for pair_id, deflection_path, freewave_path in file_pairs:
    print(f"  {pair_id}:\n      Deflection: {os.path.basename(deflection_path)}\n      Free Wave:  {os.path.basename(freewave_path)}")

# All selected measurements are expected to be in the same folder.
measurement_folder = os.path.dirname(file_pairs[0][1])

# Use the common experiment prefix, e.g. Neat_200Hz_60mins.
first_name = os.path.splitext(os.path.basename(file_pairs[0][1]))[0]
match_prefix = re.match(r'(.+?)_P\d+_\d+_.*$', first_name, flags=re.IGNORECASE)
experiment_prefix = match_prefix.group(1) if match_prefix else "Batch"

# Save individual force-map folders directly in the measurement folder.
# There is deliberately NO extra "*_results" parent folder.
batch_output_folder = measurement_folder

# One extra folder for the combined Excel file and the three
# representative example curves from each force map.
whole_data_output_folder = os.path.join(
    batch_output_folder,
    "Whole_Data_and_Examples"
)
os.makedirs(whole_data_output_folder, exist_ok=True)

# ------------------------------------------------------------
# Select ONE height map for all measurements
# ------------------------------------------------------------
if use_bec:
    gwy_path = askopenfilename(
        title="Select ONE .gwy height image (used for ALL selected measurements)",
        filetypes=[("Gwyddion files", "*.gwy")]
    )

    if not gwy_path:
        raise SystemExit("No height .gwy file selected.")

    gwy_data = gwyfile.load(gwy_path)

    height_data = next(
        gwy_data[key].data
        for key in gwy_data
        if key.endswith('/data')
    )

    height_nm = height_data * 1e9

else:
    height_nm = np.zeros((Y_pixels, X_pixels))

if use_bec:
    thickness_map = np.where(
        height_nm < height_threshold,
        h_dopc,
        h_dppc
    )
else:
    thickness_map = None


# Results from every pair are collected here and written ONCE at the end.
all_results = []


def process_one_pair(pair_id, freewave_path, deflection_path):
    """Run the existing analysis for one Free Wave + Deflection pair."""

    # Keep the original convention exactly: x_data = Free Wave, y_data = Deflection.
    x_path = freewave_path
    y_path = deflection_path
    force_map_basename = os.path.splitext(os.path.basename(y_path))[0]

    # Output folder name requested: force_map_basename + "_" + pair_id
    pair_output_name = f"{force_map_basename}_{pair_id}"
    pair_output_folder = os.path.join(batch_output_folder, pair_output_name)
    os.makedirs(pair_output_folder, exist_ok=True)

    print("\n" + "=" * 80)
    print(f"PROCESSING {pair_id}")
    print(f"Deflection : {os.path.basename(y_path)}")
    print(f"Free Wave  : {os.path.basename(x_path)}")
    print("=" * 80)

    x_data = np.loadtxt(x_path)
    n_points = len(x_data)
    y_data = np.loadtxt(y_path)

    Operational_freq = Sampling_rate*1e6 / n_points
    print(f"Operational frequency: {Operational_freq/1000:.2f} kHz")

    points_delay = int(Time_delay_factor * Sampling_rate)
    print(f"Time delay corresponds to {points_delay} points at the given sampling rate.")
    if y_data.ndim > 1:
        y_data = y_data.flatten()

    total_points = len(y_data)
    n_curves = total_points // n_points
    y_data_reshaped = y_data.reshape((n_curves, n_points)).astype(np.float64)

    approach_n_points = len(x_data) // 2
    x_data_approach = x_data[:approach_n_points] * 1e9

    interaction = (y_data_reshaped[:, :approach_n_points] * defl_sens - x_data_approach[np.newaxis, :] )

    if points_delay != 0:
        print(f"Applying time delay correction of {points_delay} points")

    x_data_approach = x_data[points_delay:approach_n_points+points_delay]*1e9* WMNMA_AMP_Correction

    x_data_repeated = np.tile(x_data_approach, (n_curves, 1))
    force_curves = [(x_data_repeated[i], interaction[i]) for i in range(n_curves)]
    force_curves = np.array(force_curves, dtype=object)


    if use_bec:
        map_shape = height_nm.shape
    else:
        map_shape = (Y_pixels, X_pixels)

    assigned_h_map = np.full(map_shape, np.nan)
    youngs_modulus_map = np.zeros(map_shape)
    Indentation_map = np.zeros(map_shape)


    # === MAIN LOOP  ===
    print("Interface-based parameter setup complete. Running full analysis...")

    # ---------- Main loop ----------
    # Select three representative curves, equivalent to linspace(0, end, 3).
    example_indices = np.linspace(
        0,
        n_curves - 1,
        min(3, n_curves),
        dtype=int
    )
    example_indices = set(example_indices.tolist())
    print(f"Example curves to save: {sorted(example_indices)}")

    for idx in range(n_curves):
        row, col = divmod(idx, map_shape[1])


        if use_bec:
            local_h = thickness_map[map_shape[0] - 1 - row, col]
        else:
            local_h = None

        assigned_h_map[row, col] = local_h if local_h is not None else np.nan

        x_raw, d = force_curves[idx]
        x_raw = np.array(x_raw, dtype=np.float64) 
        d = np.array(d, dtype=np.float64)

        valid_mask = ~np.isnan(x_raw) & ~np.isnan(d)
        if not np.any(valid_mask):
            continue
    
        x_clean = x_raw[valid_mask]
        d_clean = d[valid_mask]

        x_clean = x_clean[clip_data_start:-50]
        d_clean = d_clean[clip_data_start:-50]


        # #Downsample by factor of 5
        def downsample_average(arr, factor=3):
            factor = int(factor)
            if factor <= 1:
                return arr  # No downsampling

            n = len(arr) // factor
            if n == 0:
                return arr  # Not enough points to downsample

            trimmed = arr[:n*factor]  # Only full chunks
            return trimmed.reshape(n, factor).mean(axis=1)
    
        x_clean = downsample_average(x_clean, downsample_factor)
        d_clean = downsample_average(d_clean, downsample_factor)

        z = (x_clean[0] - x_clean)   # increasing indentation
        raw_force = d_clean * spring_constant    
        print(f'Before masking len(z)={len(z)}, len(d_clean)={len(d_clean)}, len(x_clean)={len(x_clean)}, len(raw_force) = {len(raw_force)}')

        mask = np.diff(z) > 0
        z = z[np.hstack(([True], mask))]
        raw_force = raw_force[np.hstack(([True], mask))]
        d_clean = d_clean[np.hstack(([True], mask))]
        x_clean = x_clean[np.hstack(([True], mask))]
        print(f'After masking len(z)={len(z)}, len(d_clean)={len(d_clean)}, len(x_clean)={len(x_clean)}, len(raw_force) = {len(raw_force)}')
        # --- Baseline correction ---
        n_points = len(raw_force)
        start_idx = int(n_points * 0)  # first 0% of data
        end_idx = int(n_points * 0.5)  # first 30% of data

        # Fit straight line (degree=1) to first 30% of the data
        coeffs = np.polyfit(z[start_idx:end_idx], raw_force[start_idx:end_idx], 1)
        baseline_line = np.polyval(coeffs, z)

        # Subtract baseline
        force = raw_force - baseline_line
        print(f'len(z)={len(z)}, len(force)={len(force)}, len(d_clean)={len(d_clean)}, len(x_clean)={len(x_clean)}, len(raw_force) = {len(raw_force)}, len(baseline_line)={len(baseline_line)}')

        # ---------- NEW: piecewise CP finder (replaces threshold method) ----------
        # Parameters you can tune:
        min_seg_points = 5               # increase for noisier curves / more robust estimate
        slope_ratio_min = 1.2             # require contact slope ~4x baseline slope
        continuity_penalty = None         # larger => enforces continuity at breakpoint
        enforce_continuity = True         # whether to penalize discontinuity
        min_contact_slope = 1.5             # minimum absolute slope for contact segment, 
        require_positive_contact_slope = True
        search_z_min = 20
    
        result = find_piecewise_contact(z, force,
                                       min_seg_points=min_seg_points,
                                       slope_ratio_min=slope_ratio_min,
                                       continuity_penalty=continuity_penalty,
                                       enforce_continuity=enforce_continuity,
                                       require_positive_contact_slope=require_positive_contact_slope,
                                       min_contact_slope=min_contact_slope,
                                       search_z_min=search_z_min,
                                       verbose=False)
        if result is None:
            # Fallback: retry with relaxed parameters
            result = find_piecewise_contact(z, force,
                min_seg_points=5,
                slope_ratio_min=1.0,
                continuity_penalty=1e4,
                enforce_continuity=True,
                require_positive_contact_slope=True,
                min_contact_slope=0.05,
                search_z_min=search_z_min,
                verbose=False)

        if result is None:
            print(f"No contact point found for curve {idx} using piecewise fit. Skipping.")
            continue

        contact_index = result['index']
        # contact fit parameters:
        a0, b0 = result['a0'], result['b0']
        a1, b1 = result['a1'], result['b1']
        print(f"Curve {idx}: piecewise CP at index {contact_index}, z={z[contact_index]:.2f} nm, disc={result['disc']:.3e}")

        # compute contact point coordinates (use values BEFORE we filter indentation/force)
        # --- Compute indentation ---
        z_contact = z[contact_index]
        d_contact = d_clean[contact_index]



        # ============================================================
        # CONTACT POINT / RAW INDENTATION
        # ============================================================

        z_contact = z[contact_index]

        # Deflection-equivalent displacement
        deflection_equiv = force / spring_constant
        # horizontal CP correction.
        indentation_raw = (
            (z - z_contact)
            -
            (deflection_equiv - deflection_equiv[contact_index])
        )

        # ============================================================
        # FILTER FINITE VALUES
        # ============================================================

        original_indices = np.arange(len(force))

        finite_mask = (
            np.isfinite(force)
            &
            np.isfinite(indentation_raw)
        )

        force_filtered = force[finite_mask]
        indentation_raw_filtered = indentation_raw[finite_mask]
        indices_filtered = original_indices[finite_mask]

        # ============================================================
        # FITTING FORCE RANGE
        # ============================================================

        if params["fit_mode"] == "noise":

            # Baseline/noise estimate from the beginning of the
            # baseline-corrected force curve
            noise_points = min(min_seg_points, len(force_filtered))

            fitting_range_min = (
                params["noise_multiplier"]
                *
                np.std(force_filtered[:noise_points])
            )

            fitting_range_max = (
                params["max_fraction"]
                *
                np.max(force_filtered)
            )

        else:

            fitting_range_min = params["fixed_min"]
            fitting_range_max = params["fixed_max"]

        print(
            f"Fitting range: "
            f"{fitting_range_min:.3f} nN to "
            f"{fitting_range_max:.3f} nN"
        )

        # ============================================================
        # SELECT HERTZ FIT REGION
        # ============================================================

        # IMPORTANT:
        # Use the ORIGINAL curve indices to identify points after CP.
        #
        # Do not use:
        #     np.arange(len(force_filtered)) >= contact_index
        #
        # because finite-value filtering can change the indexing.

        fit_mask = (
            (indices_filtered >= contact_index)
            &
            (force_filtered >= fitting_range_min)
            &
            (force_filtered <= fitting_range_max)
        )

        indentation_fit_raw_nm = (
            indentation_raw_filtered[fit_mask]
        )

        f_fit_nN = force_filtered[fit_mask]

        if len(indentation_fit_raw_nm) < 5:

            print(
                f"Insufficient Hertz fitting points at "
                f"({row},{col}): {len(indentation_fit_raw_nm)}"
            )

            Indentation_map[row, col] = np.nan
            youngs_modulus_map[row, col] = np.nan
            continue

        print(
            f"Hertz fit points: "
            f"{len(indentation_fit_raw_nm)}"
        )

        # ============================================================
        # SHIFTED HERTZ MODEL
        # ============================================================

        def hertz_with_cp_offset(indentation_raw, E, cp_offset):

            # Correct the horizontal position of the calculated CP
            indentation_adjusted = (
                indentation_raw + cp_offset
            )

            # Hertz model is only physically meaningful for
            # positive indentation
            indentation_adjusted = np.maximum(
                indentation_adjusted,
                0
            )

            return hertz_model(
                indentation_adjusted,
                E,
                tip_radius,
                h=local_h
            )

        try:

            # --------------------------------------------------------
            # Initial guess
            # --------------------------------------------------------

            E_initial = 0.01
            cp_offset_initial = 0.0

            p0 = [
                E_initial,
                cp_offset_initial
            ]

            # --------------------------------------------------------
            # Bounds
            # --------------------------------------------------------

            lower_bounds = [
                0.0,      # E
                -10.0     # CP offset [nm]
            ]

            upper_bounds = [
                1e9,      # E
                10.0      # CP offset [nm]
            ]

            # --------------------------------------------------------
            # TWO-PARAMETER HERTZ FIT
            # --------------------------------------------------------

            popt, pcov = curve_fit(
                hertz_with_cp_offset,
                indentation_fit_raw_nm,
                f_fit_nN,
                p0=p0,
                bounds=(
                    lower_bounds,
                    upper_bounds
                ),
                maxfev=20000
            )

            E_fit = popt[0]
            cp_offset_nm = popt[1]

            # Convert to Pa
            E_val = E_fit * 1e9

            youngs_modulus_map[row, col] = E_val

            # Actual contact position after the fitted shift
            z_contact_actual = (
                z_contact - cp_offset_nm
            )

            print(
                f"Fit success at ({row},{col}): "
                f"E = {E_val/1e6:.3f} MPa, "
                f"CP offset = {cp_offset_nm:.3f} nm, "
                f"calculated CP = {z_contact:.3f} nm, "
                f"actual CP = {z_contact_actual:.3f} nm"
            )

            # ========================================================
            # SHIFT ENTIRE INDENTATION CURVE
            # ========================================================

            indentation_shifted_nm = (
                indentation_raw
                +
                cp_offset_nm
            )

            # ========================================================
            # FITTED DATA FOR PLOTTING
            # ========================================================

            z_fit_nm = (
                indentation_fit_raw_nm
                +
                cp_offset_nm
            )

            f_fit_plot_nN = f_fit_nN.copy()

            # Only positive indentation is physically meaningful
            valid_hertz_fit = (
                z_fit_nm > 0
            )

            z_fit_nm = z_fit_nm[valid_hertz_fit]
            f_fit_plot_nN = f_fit_plot_nN[valid_hertz_fit]

            if len(z_fit_nm) < 5:

                print(
                    f"Insufficient positive-indentation "
                    f"Hertz points at ({row},{col})"
                )

                Indentation_map[row, col] = np.nan
                youngs_modulus_map[row, col] = np.nan
                continue

            # Sort for plotting
            sort_idx = np.argsort(z_fit_nm)

            z_fit_sorted_nm = z_fit_nm[sort_idx]
            f_fit_sorted_nN = f_fit_plot_nN[sort_idx]

            # Hertz prediction
            fit_force_model_sorted_nN = hertz_model(
                z_fit_sorted_nm,
                E_fit,
                tip_radius,
                h=local_h
            )

            # ========================================================
            # MAXIMUM ACTUAL INDENTATION
            # ========================================================

            Indentation_map[row, col] = np.max(
                z_fit_sorted_nm
            )

            print(
                f"Maximum indentation = "
                f"{Indentation_map[row,col]:.3f} nm"
            )

        
            if idx in example_indices:
                # Sort z_fit for smooth plotting
 
                # --- Three-panel figure ---
               # --- Three-panel figure replaced with 2x2 figure ---
                fig, axs = plt.subplots(2, 2, figsize=(10, 6))

                # Flatten axes array for convenience
                axs = axs.flatten()

                # 1. Raw deflection
                axs[0].plot(x_clean, d_clean, '.', markersize=3, label='Raw Deflection (V)')
                axs[0].set_title("Raw Deflection", fontsize=10)
                axs[0].set_xlabel("Position Z (nm)", fontsize=9)
                axs[0].set_ylabel("Deflection (V)", fontsize=9)
                legend = axs[0].legend(loc='upper center', fontsize=8)  # get the legend object

                # 2. Force after baseline correction
                axs[1].plot(z, force, '.', markersize=3, color='blue', alpha=0.5, label='Force')
                axs[1].plot(z, raw_force, '-', color='gray', lw=2, label='Raw Force (scaled)')
                axs[1].plot(z, baseline_line, '-', color='orange', lw=2, label='Fitted Baseline')
                # axs[1].plot(z, force_corrected, '.', color='green', label='Baseline-Subtracted Force')
                axs[1].set_title("Force after Baseline Correction", fontsize=10)
                axs[1].set_xlabel("Position Z (nm)", fontsize=9)
                axs[1].set_ylabel("Force (nN)", fontsize=9)
                axs[1].legend(fontsize=8)


                # 3. Indentation / Piecewise / Contact line (no Hertz)
                axs[2].plot(indentation_raw, force, '.', markersize=3, label='Baseline-Subtracted Force')

                # Piecewise linear fit
                piecewise_fit = np.empty_like(force)
                piecewise_fit[:contact_index+1] = a0 + b0 * z[:contact_index+1]
                piecewise_fit[contact_index+1:] = a1 + b1 * z[contact_index+1:]
                axs[2].plot(indentation_raw, piecewise_fit, '-', linewidth=2, label='Piecewise Fit')

                # Contact point line
                #axs[2].axvline(contact_point_indent, color='gray', linestyle='--', label='Contact Point')
                axs[2].set_title("Contact Point using Piecewise Fit", fontsize=10)
                axs[2].set_xlabel("Indentation (nm)", fontsize=9)
                axs[2].set_ylabel("Force (nN)", fontsize=9)
                axs[2].legend(fontsize=8)

                # 4. SHIFTED INDENTATION + HERTZ FIT
                # ========================================================

                axs[3].plot(
                    indentation_shifted_nm,
                    force,
                    '.',
                    markersize=3,
                    label='Baseline-Subtracted Force'
                )

                axs[3].plot(
                    z_fit_sorted_nm,
                    fit_force_model_sorted_nN,
                    '-',
                    color='red',
                    linewidth=2,
                    label='Hertz Fit'
                )

                # Actual fitted contact point
                axs[3].axvline(
                    0,
                    color='gray',
                    linestyle='--',
                    label='Actual Contact Point'
                )

                axs[3].set_title(
                    f"Hertz Fit\n"
                    f"E = {E_val/1e6:.2f} MPa\n"
                    f"CP offset = {cp_offset_nm:.2f} nm"
                )

                axs[3].set_xlabel(
                    "Adjusted Indentation (nm)"
                )

                axs[3].set_ylabel(
                    "Force (nN)"
                )

                axs[3].legend(fontsize=8)

                plt.tight_layout()


                plot_path = os.path.join(
                    whole_data_output_folder,
                    f"{force_map_basename}_{pair_id}_example_curve_{idx:04d}.png"
                )
                fig.savefig(plot_path, dpi=300, bbox_inches="tight")
                plt.close(fig)
                print("Saved example plot:", plot_path)


        except Exception as e:
            print(f"Fit failed at ({row}, {col}): {e}")
            youngs_modulus_map[row, col] = np.nan






    # ============================================================
    # SAVE RESULTS FOR THIS PAIR
    # ============================================================
    height_flat = height_nm.flatten()
    modulus_flat = youngs_modulus_map.flatten()
    indentation_flat = Indentation_map.flatten()
    assigned_h_flat = assigned_h_map.flatten()

    n_map_values = len(modulus_flat)
    rows, cols = np.indices(map_shape)

    pair_df = pd.DataFrame({
        "Pair": pair_id,
        "Source Deflection File": os.path.basename(y_path),
        "Source Free Wave File": os.path.basename(x_path),
        "Curve Index": np.arange(n_map_values),
        "Row": rows.flatten(),
        "Column": cols.flatten(),
        "Height (nm)": height_flat,
        "Assigned Thickness (nm)": assigned_h_flat,
        "Young's Modulus (Pa)": modulus_flat,
        "Young's Modulus (MPa)": modulus_flat / 1e6,
        "Indentation (nm)": indentation_flat
    })

    all_results.append(pair_df)

    # Pair-specific Excel output.
    excel_path = os.path.join(
        pair_output_folder,
        f"{force_map_basename}_{pair_id}_data.xlsx"
    )
    pair_df.to_excel(excel_path, index=False)
    print(f"Saved Excel: {excel_path}")

    # Save Gwyddion maps.
    out_YM = os.path.join(
        pair_output_folder,
        f"{force_map_basename}_{pair_id}_YM.gwy"
    )
    out_Indentation = os.path.join(
        pair_output_folder,
        f"{force_map_basename}_{pair_id}_Indentation.gwy"
    )

    save_to_gwy(
        youngs_modulus_map / 1e6,
        out_YM,
        title="Young's Modulus (MPa)",
        unit="MPa"
    )
    save_to_gwy(
        Indentation_map,
        out_Indentation,
        title="Indentation (nm)",
        unit="nm"
    )

    # Save the YM + indentation map image without opening a window.
    fig_map, ax_map = plt.subplots(1, 2, figsize=(10, 4))
    ax_map[0].set_title("Young's Modulus Map (MPa)")
    im0 = ax_map[0].imshow(youngs_modulus_map / 1e6, cmap='plasma', origin='lower')
    fig_map.colorbar(im0, ax=ax_map[0], label='MPa')
    ax_map[0].axis('off')

    ax_map[1].set_title("Indentation Map (nm)")
    im1 = ax_map[1].imshow(Indentation_map, cmap='plasma', origin='lower')
    fig_map.colorbar(im1, ax=ax_map[1], label='nm')
    ax_map[1].axis('off')
    fig_map.tight_layout()

    image_path = os.path.join(
        pair_output_folder,
        f"{force_map_basename}_{pair_id}_YM_Indentation_image.png"
    )
    fig_map.savefig(image_path, dpi=300, bbox_inches="tight")
    plt.close(fig_map)
    print(f"Saved map image: {image_path}")

    # Save the DOPC/DPPC indentation histogram without opening a window.
    if use_bec:
        mask_dopc = assigned_h_map == h_dopc
        mask_dppc = assigned_h_map == h_dppc

        print(
            f"Mean indentation (DOPC): "
            f"{np.nanmean(Indentation_map[mask_dopc]):.4f} nm"
        )
        print(
            f"Mean indentation (DPPC): "
            f"{np.nanmean(Indentation_map[mask_dppc]):.4f} nm"
        )

        fig_hist, ax_hist = plt.subplots(figsize=(10, 4))
        ax_hist.hist(
            Indentation_map[mask_dopc].ravel(),
            bins=40,
            alpha=0.6,
            label="DOPC"
        )
        ax_hist.hist(
            Indentation_map[mask_dppc].ravel(),
            bins=40,
            alpha=0.6,
            label="DPPC"
        )
        ax_hist.legend()
        ax_hist.set_xlabel("Indentation (nm)")
        ax_hist.set_ylabel("Count")
        ax_hist.set_title(f"{pair_id} Indentation Distribution")
        fig_hist.tight_layout()
        hist_path = os.path.join(
            pair_output_folder,
            f"{force_map_basename}_{pair_id}_Indentation_histogram.png"
        )
        fig_hist.savefig(hist_path, dpi=300, bbox_inches="tight")
        plt.close(fig_hist)
        print(f"Saved histogram: {hist_path}")

    return pair_df


# ============================================================
# RUN ALL PAIRS
# ============================================================
successful_pairs = []
failed_pairs = []

for pair_id, deflection_path, freewave_path in file_pairs:
    try:
        # Original convention: x_path = Free Wave; y_path = Fast In Deflection.
        process_one_pair(pair_id, freewave_path, deflection_path)
        successful_pairs.append(pair_id)
    except Exception as e:
        failed_pairs.append((pair_id, str(e)))
        print(f"\n!!! {pair_id} FAILED: {e}\n")


# ============================================================
# SAVE ONE COMBINED EXCEL FILE AT THE END
# ============================================================
# The combined Excel file is stored together with the representative
# example curves in Whole_Data_and_Examples.
if all_results:
    combined_df = pd.concat(all_results, ignore_index=True)
    combined_path = os.path.join(
        whole_data_output_folder,
        "ALL_RESULTS.xlsx"
    )
    combined_df.to_excel(combined_path, index=False)
    print("\n" + "=" * 80)
    print("BATCH ANALYSIS COMPLETE")
    print(f"Successful pairs: {len(successful_pairs)} / {len(file_pairs)}")
    print(f"Combined results: {combined_path}")
    print(f"Output folder:    {batch_output_folder}")
    if failed_pairs:
        print("Failed pairs:")
        for pair_id, error in failed_pairs:
            print(f"  {pair_id}: {error}")
    print("=" * 80)
else:
    print("No pair completed successfully; no combined results were written.")
