import numpy as np
import matplotlib.pyplot as plt
from tkinter import Tk
from tkinter.filedialog import askopenfilename
import gwyfile
from scipy.optimize import curve_fit
import os
from pathlib import Path
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from mpl_toolkits.axes_grid1 import make_axes_locatable
import sys
from scipy import stats
import tkinter as tk
import pandas as pd
import os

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
    root.geometry("1120x700")
    root.resizable(True, True)

    # ---------- Parameter Definition ----------
    parameters = [
        ("Spring Constant", "spring_constant", "0.08662", "N/m",
         "Cantilever spring constant used to convert deflection to force."),
        ("Deflection Sensitivity", "defl_sens", "83.51", "nm/V",
         "Photodetector sensitivity for converting voltage to displacement."),
        ("Tip Radius", "tip_radius", "2", "nm",
         "AFM tip radius used in the Hertz model."),
        ("Downsampling Factor", "downsample_factor", "2", "",
         "Average every N points to reduce noise."),
        ("No. of pixels in X-axis", "x_pixels", "100", "",
         "Total no. of pixels in X-axis in the image/force map."),
        ("No. of pixels in Y-axis", "y_pixels", "100", "",
         "Total no. of pixels in Y-axis in the image/force map."),
        ("Clipping initial datapoints", "clip_data_start", "120", "points",
         "Number of points removed from start of curve."),
        ("Clipping last few points", "clip_data_end", "10", "points",
         "Number of points removed from end of curve."),
        ("Baseline Start Fraction", "baseline_start_fraction", "0.05", "X (total points)",
         "Start fraction of curve used for baseline flattening."),
        ("Baseline End Fraction", "baseline_end_fraction", "0.6", "X (total points)",
         "End fraction of curve used for baseline flattening."),
        ("Plot Interval", "plot_interval", "15", "",
         "Plot every Nth curve."),
        ("Max Curve Index To Plot", "max_curve_index_to_plot", "150", "",
         "Maximum curve index allowed for plotting."),
        ("Scan Size X", "scan_size_x", "1.0", "µm",
         "Scan width in X direction."),
        ("Scan Size Y", "scan_size_y", "1.0", "µm",
         "Scan width in Y direction."),
        ("Apply Bottom Effect", "use_bec", "1", "",
        "0 = Normal Hertz fit, 1 = Garcia/Podesta Bottom Effect Correction"),

        ("Height Threshold", "height_threshold", "500", "pN",
        "Pixels below this are DOPC"),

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
        label = tk.Label(root, text=label_text, font=("Arial", 14))
        label.grid(row=row, column=base_col, sticky="w", padx=25, pady=12)
        ToolTip(label, tooltip_text)

        # Entry
        var = tk.StringVar(value=default_value)
        entry = tk.Entry(root, textvariable=var, width=14, font=("Arial", 14))
        entry.grid(row=row, column=base_col + 1, padx=10, pady=12)

        # Unit column
        unit_label = tk.Label(root, text=unit, font=("Arial", 13), fg="gray30")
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
        font=("Arial", 13)
    ).grid(row=0, column=0, sticky="w", padx=20, pady=8)

    tk.Label(mode_frame, text="Noise multiplier (× baseline noise):").grid(row=1, column=0, sticky="w", padx=40)
    noise_multiplier_entry = tk.Entry(mode_frame, width=10)
    noise_multiplier_entry.insert(0, "2")  # default
    noise_multiplier_entry.grid(row=1, column=1, sticky="w", padx=10)

    tk.Label(mode_frame, text="Max force fraction (× max(force)) :").grid(row=2, column=0, sticky="w", padx=40)
    max_fraction_entry = tk.Entry(mode_frame, width=10)
    max_fraction_entry.insert(0, "5")  # default
    max_fraction_entry.grid(row=2, column=1, sticky="w", padx=10)

    # ---------- Fixed option ----------
    tk.Radiobutton(
        mode_frame,
        text="Fixed Min + Fixed Max",
        variable=range_mode,
        value="fixed",
        font=("Arial", 13)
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

    run_button = tk.Button(root,
        text="Run Analysis",
        font=("Arial", 15, "bold"),
        height=2,
        width=30,
        command=submit)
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


# Get parameters
params = get_user_parameters()

spring_constant       = params["spring_constant"]
defl_sens             = params["defl_sens"]
tip_radius            = params["tip_radius"]
use_bec = bool(int(params["use_bec"]))
height_threshold = params["height_threshold"]
h_dopc = params["h_dopc"]
h_dppc = params["h_dppc"]
downsample_factor  = params["downsample_factor"]
X_pixels              = int(params["x_pixels"])
Y_pixels              = int(params["y_pixels"])
hist_bin              = 50
plot_interval = int(params["plot_interval"])
max_curve_index_to_plot = int(params["max_curve_index_to_plot"])
scan_size_x           = params["scan_size_x"]
scan_size_y           = params["scan_size_y"]
baseline_start_fraction = params["baseline_start_fraction"]
baseline_end_fraction   = params["baseline_end_fraction"]
clip_data_start       = int(params["clip_data_start"])
clip_data_end         = int(params["clip_data_end"])


# ==========================
# REST OF YOUR CODE (UNCHANGED)
# ==========================


repo_src = Path(__file__).resolve().parents[1]
if str(repo_src) not in sys.path:
    sys.path.insert(0, str(repo_src))

from common.fitting_models import hertz_model, find_piecewise_contact, save_to_gwy




# === Step 1: Select Files ===
Tk().withdraw()

if use_bec:
    gwy_path = askopenfilename(title="Select the .gwy height image", filetypes=[("Gwyddion files", "*.gwy")])
    gwy_data = gwyfile.load(gwy_path)

    height_data = next(
        gwy_data[key].data
        for key in gwy_data
        if key.endswith('/data')
    )

    height_nm = height_data*1e9

else:

    height_nm = np.zeros((X_pixels, Y_pixels))

if use_bec:

    thickness_map = np.where(
        height_nm < height_threshold,
        h_dopc,
        h_dppc
    )

else:

    thickness_map = None


        
# plt.imshow(height_nm, origin="lower")
# plt.title("Height")

from tkinter.filedialog import askopenfilenames

force_map_paths = askopenfilenames(
    title="Select force map .txt files",
    filetypes=[("Text files", "*.txt")]
)

if not force_map_paths:
    print("No force map files selected.")
    sys.exit()


# === Step 2: Load Height Image ===
for force_map_path in force_map_paths:

    print("\n" + "=" * 70)
    print(f"PROCESSING: {os.path.basename(force_map_path)}")
    print("=" * 70)

    force_map_basename = os.path.splitext(
        os.path.basename(force_map_path)
    )[0]

    folder = os.path.dirname(force_map_path)

        # Everything that currently processes one file
        # goes inside this loop


    # --- Define output folder ---
    output_folder = os.path.join(folder, f"{force_map_basename}_results")
    os.makedirs(output_folder, exist_ok=True)

    # === Step 3: Load Force Map ===
    raw_force_data = np.genfromtxt(force_map_path, delimiter=",", filling_values=np.nan)
    n_points, n_cols = raw_force_data.shape
    n_curves = n_cols // 2

    example_indices = np.linspace(10,n_curves - 1,6,dtype=int )
    force_curves = [(raw_force_data[:, 2*i], raw_force_data[:, 2*i + 1]) for i in range(n_curves)]
    force_curves = np.array(force_curves, dtype=object)


    # === Step 4: Check Map Shape Consistency ===

    if use_bec:
        # Keep the height image you already loaded
        map_shape = height_nm.shape
    else:
        map_shape = (Y_pixels, X_pixels)
        height_nm = np.zeros(map_shape)

    assigned_h_map = np.full(map_shape, np.nan)
    youngs_modulus_map = np.zeros(map_shape)
    Indentation_map = np.zeros(map_shape)



    # ---------- Inside your main loop (replace threshold block) ----------
    for idx in range(n_curves):
        row, col = divmod(idx, map_shape[1])
        
        if row % 2 == 1:
            col = map_shape[1] - 1 - col

        if use_bec:
            local_h = thickness_map[map_shape[0] - 1 - row, col]
        else:
            local_h = None

        assigned_h_map[row, col] = local_h if local_h is not None else np.nan



        
        x_raw, d = force_curves[idx]
        x_raw = np.array(x_raw[:], dtype=np.float64)
        d = np.array(d[:], dtype=np.float64)

        # Clip data if needed
        x_raw = x_raw[clip_data_start:-clip_data_end]    
        d = d[clip_data_start:-clip_data_end]
        
        # Remove NaNs
        valid_mask = ~np.isnan(x_raw) & ~np.isnan(d)
        if not np.any(valid_mask):
            continue

        x_clean = x_raw[valid_mask]
        d_clean = d[valid_mask]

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


        # ============================================================
        # DOWNSAMPLING
        # ============================================================

        x_clean = downsample_average(x_clean, downsample_factor)

        # Raw detector signal (Volts)
        deflection_V = downsample_average(d_clean, downsample_factor)

        # Piezo displacement (nm)
        z_nm = x_clean[0] - x_clean

        print(f'Before processing: 'f'len(z_nm)={len(z_nm)}, 'f'len(deflection_V)={len(deflection_V)}')

        # Need enough points for a quadratic fit
        if len(z_nm) < 10:
            print(f"Skipping curve {idx}: only {len(z_nm)} points")
            youngs_modulus_map[row, col] = np.nan
            Indentation_map[row, col] = np.nan
            continue
        # ============================================================
        # BASELINE CORRECTION
        # ============================================================

        n_points = len(deflection_V)
        baseline_start_idx = int(n_points * baseline_start_fraction)

        baseline_end_idx = int(n_points * baseline_end_fraction)

        coeffs = np.polyfit(
            z_nm[baseline_start_idx:baseline_end_idx],
            deflection_V[baseline_start_idx:baseline_end_idx],
            2)

        baseline_V = np.polyval(coeffs, z_nm)
        # Baseline-corrected detector signal (V)
        deflection_corr_V = (deflection_V - baseline_V)
        # Convert detector signal to cantilever deflection (nm)
        deflection_nm = (deflection_corr_V * defl_sens)

        # Explicit force conversion
        force_N = (spring_constant *(deflection_nm * 1e-9))
        force_nN = force_N * 1e9
        print(f'len(z_nm)={len(z_nm)}, 'f'len(deflection_nm)={len(deflection_nm)}, 'f'len(force_nN)={len(force_nN)}')

        # ============================================================
        # CONTACT POINT DETECTION
        # ============================================================

        min_seg_points = 10
        slope_ratio_min = 5
        continuity_penalty = None
        enforce_continuity = True
        min_contact_slope = 1.5
        require_positive_contact_slope = True
        search_z_min = 20 



        result = find_piecewise_contact(z_nm,force_nN,
            min_seg_points=min_seg_points,
            slope_ratio_min=slope_ratio_min,
            continuity_penalty=continuity_penalty,
            enforce_continuity=enforce_continuity,
            require_positive_contact_slope=require_positive_contact_slope,
            min_contact_slope=min_contact_slope,
            search_z_min=search_z_min,
            verbose=False)

        if result is None:

            result = find_piecewise_contact(z_nm, force_nN,
                min_seg_points=10,
                slope_ratio_min=4,
                continuity_penalty=1e4,
                enforce_continuity=True,
                require_positive_contact_slope=True,
                min_contact_slope=0.05,
                search_z_min=search_z_min,
                verbose=False)

        if result is None:
            print(f"No contact point found for curve {idx}")
            continue

        contact_index = result['index']

        a0 = result['a0']
        b0 = result['b0']
        a1 = result['a1']
        b1 = result['b1']

        print(f"Curve {idx}: "f"CP index={contact_index}, "f"z={z_nm[contact_index]:.2f} nm")

        # ============================================================
        # INDENTATION CALCULATION
        # ============================================================
        z_contact_nm = z_nm[contact_index]
        deflection_contact_nm = deflection_nm[contact_index]

        # Indentation relative to CALCULATED contact point
        indentation_raw_nm = (
            (z_nm - z_contact_nm)
            -
            (deflection_nm - deflection_contact_nm)
        )

        # Do NOT clip negative values here.
        # The unknown CP offset will be determined during the Hertz fit.


        # ============================================================
        # FIT RANGE
        # ============================================================

        if params["fit_mode"] == "noise":

            fitting_range_min = (
                params["noise_multiplier"]
                *
                np.std(force_filtered_nN[:min_seg_points])
            )

            fitting_range_max = (
                params["max_fraction"]
                *
                np.max(force_filtered_nN)
            )

        else:

            fitting_range_min = params["fixed_min"]
            fitting_range_max = params["fixed_max"]


        # Force-based fitting range
        original_indices = np.arange(len(force_nN))
        
        # ============================================================
        # FILTER FINITE VALUES
        # ============================================================


        finite_mask = (
            np.isfinite(force_nN)
            &
            np.isfinite(indentation_raw_nm)
        )

        force_filtered_nN = force_nN[finite_mask]
        indentation_filtered_nm = indentation_raw_nm[finite_mask]
        indices_filtered = original_indices[finite_mask]

        fit_mask = (
            (indices_filtered >= contact_index)
            &
            (force_filtered_nN >= fitting_range_min)
            &
            (force_filtered_nN <= fitting_range_max)
        )

        # Raw indentation entering the fit
        indentation_fit_raw_nm = indentation_filtered_nm[fit_mask]

        # Force remains EXACTLY as measured
        f_fit_nN = force_filtered_nN[fit_mask]


        if len(indentation_fit_raw_nm) < 5:

            Indentation_map[row, col] = np.nan
            youngs_modulus_map[row, col] = np.nan
            continue


        # ============================================================
        # HERTZ FIT WITH UNKNOWN INDENTATION / CP OFFSET
        # ============================================================

        def hertz_with_cp_offset(indentation_raw, E, cp_offset):

            # Actual indentation
            indentation_adjusted = indentation_raw + cp_offset

            # Hertz model is only physically meaningful for
            # positive indentation.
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

            # Start with the calculated CP as the initial estimate.
            # Therefore initial horizontal correction = 0 nm.
            E_initial = 0.01       # same units expected by hertz_model
            cp_offset_initial = 0.0

            p0 = [
                E_initial,
                cp_offset_initial
            ]

            # --------------------------------------------------------
            # Bounds
            # --------------------------------------------------------

            # E > 0
            #
            # CP offset is allowed to move in either direction.
            #
            # Adjust these limits if you know approximately how
            # inaccurate your calculated CP can be.
            lower_bounds = [
                0.0,     # E
                -10.0    # CP offset (nm)
            ]

            upper_bounds = [
                1e9,     # E
                10.0     # CP offset (nm)
            ]

            # --------------------------------------------------------
            # TWO-PARAMETER FIT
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

            # Convert E to Pa, consistent with your existing code
            E_val = E_fit * 1e9

            youngs_modulus_map[row, col] = E_val

            # Actual CP position
            z_contact_actual_nm = (
                z_contact_nm - cp_offset_nm
            )

            print(
                f"Fit success at ({row}, {col}): "
                f"E = {E_val/1e6:.2f} MPa, "
                f"CP offset = {cp_offset_nm:.3f} nm, "
                f"calculated CP = {z_contact_nm:.3f} nm, "
                f"actual CP = {z_contact_actual_nm:.3f} nm"
            )


            # ========================================================
            # CALCULATE ADJUSTED INDENTATION
            # ========================================================

            indentation_adjusted_nm = (
                indentation_raw_nm + cp_offset_nm
            )


            # ========================================================
            # FITTED DATA
            # ========================================================

            z_fit_nm = (
                indentation_fit_raw_nm
                +
                cp_offset_nm
            )
            

            # Keep only physically meaningful positive indentation
            valid_hertz_fit = z_fit_nm > 0

            z_fit_nm = z_fit_nm[valid_hertz_fit]
            f_fit_nN = f_fit_nN[valid_hertz_fit]


            # Sort for plotting
            sort_idx = np.argsort(z_fit_nm)

            z_fit_sorted_nm = z_fit_nm[sort_idx]
            f_fit_sorted_nN = f_fit_nN[sort_idx]


            # Hertz model
            fit_force_model_sorted_nN = hertz_model(
                z_fit_sorted_nm,
                E_fit,
                tip_radius,
                h=local_h
            )


            # ========================================================
            # MAXIMUM ADJUSTED INDENTATION
            # ========================================================

            Indentation_map[row, col] = np.max(
                z_fit_sorted_nm
            )


            # ============================================================
            # ONLY PLOT SELECTED CURVES
            # ============================================================




            print("Example curves:", example_indices)
            if idx in example_indices:

                fig, axs = plt.subplots(2,2,figsize=(12, 6))
                axs = axs.flatten()

                # ========================================================
                # PANEL 1
                # ========================================================

                axs[0].plot(x_clean,deflection_V,'.',markersize=3,label='Raw Deflection (V)')
                axs[0].plot(x_clean,deflection_corr_V,'.',markersize=3,alpha=0.5,label='Corrected Deflection (V)')
                axs[0].set_title("Deflection Signal")
                axs[0].set_xlabel("Piezo Position (nm)")
                axs[0].set_ylabel("Deflection (V)")
                axs[0].legend(fontsize=8)

                # ========================================================
                # PANEL 2
                # ========================================================

                axs[1].plot(z_nm,force_nN,'.',markersize=3,alpha=0.5,label='Force')
                axs[1].plot(z_nm, baseline_V, '-', color='orange', lw=2, label='Fitted Baseline')
                axs[1].set_title("Baseline Corrected Force"  )
                axs[1].set_xlabel("Z Position (nm)")
                axs[1].set_ylabel("Force (nN)")
                axs[1].legend(fontsize=8)

                # ========================================================
                # PANEL 3
                # ========================================================

                axs[2].plot(indentation_raw_nm,force_nN,'.', markersize=3,label='Force')
                piecewise_fit_nN = np.empty_like(force_nN)
                piecewise_fit_nN[:contact_index+1] = ( a0 +b0 * z_nm[:contact_index+1])
                piecewise_fit_nN[contact_index+1:] = ( a1 +b1 * z_nm[contact_index+1:])
                axs[2].plot(indentation_raw_nm, piecewise_fit_nN,'-',linewidth=2, label='Piecewise Fit')
                #axs[2].axvline(contact_point_indent_nm,color='gray', linestyle='--',label='Contact Point' )
                axs[2].set_title("Contact Point Detection")
                axs[2].set_xlabel("Indentation (nm)")
                axs[2].set_ylabel("Force (nN)")
                axs[2].legend(fontsize=8)

                # ========================================================
                # PANEL 4
                # ========================================================
                # Adjusted indentation using fitted CP offset
                indentation_shifted_nm = (
                    indentation_raw_nm
                    +
                    cp_offset_nm
                )

                axs[3].plot(
                    indentation_shifted_nm,
                    force_nN,
                    '.',
                    markersize=3,
                    label='Force'
                )

                axs[3].plot(
                    z_fit_sorted_nm,
                    fit_force_model_sorted_nN,
                    '-',
                    linewidth=2,
                    color='red',
                    label='Hertz Fit'
                )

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
                    output_folder,
                    f"curve_{idx:04d}_example.png"
                )

                plt.savefig(plot_path, dpi=200)
                plt.close(fig)

                print(f"Saved example plot: {plot_path}")

                # ========================================================
                # EXPORT PANEL DATA
                # ========================================================

                export_folder = os.path.join(output_folder, "exported_plots")

                os.makedirs(
                    export_folder,
                    exist_ok=True
                )

                file_path = os.path.join(
                    export_folder,
                    f"curve_{idx:04d}.xlsx"
                )

                with pd.ExcelWriter(
                    file_path,
                    engine="openpyxl"
                ) as writer:

                    for panel_num, ax in enumerate(axs):

                        for line_num, line in enumerate(
                            ax.get_lines()
                        ):

                            df = pd.DataFrame({
                                "x": line.get_xdata(),
                                "y": line.get_ydata()
                            })

                            sheet_name = (
                                f"panel{panel_num+1}"
                                f"_line{line_num+1}"
                            )

                            df.to_excel(
                                writer,
                                sheet_name=sheet_name[:31],
                                index=False
                            )

                print(
                    f"Saved: {file_path}"
                )



        except Exception as e:

            print(
                f"Fit failed at ({row}, {col}): {e}"
            )

            youngs_modulus_map[row, col] = np.nan

            if len(z_fit_nm) == 0:

                print(
                    f"Empty fit region at "
                    f"({row},{col}) "
                    f"CP={contact_index}, "
                    f"range=[{fitting_range_min:.3f}, "
                    f"{fitting_range_max:.3f}] nN"
                )

                Indentation_map[row, col] = np.nan

                continue

    # --- Flatten arrays for processing ---
    height_flat = height_nm.flatten()
    modulus_flat = youngs_modulus_map.flatten()
    Indentation_flat = Indentation_map.flatten()
    # plt.figure(figsize=(12,4))

    # plt.subplot(131)
    # plt.imshow(height_nm, origin="lower")
    # plt.title("Height")

    # plt.subplot(132)
    # plt.imshow(assigned_h_map, origin="lower")
    # plt.title("Assigned h")

    # plt.subplot(133)
    # plt.imshow(Indentation_map, origin="lower")
    # plt.title("Maximum indentation")

    # plt.show()




    # --- Flatten arrays for processing ---
    height_flat = height_nm.flatten()
    modulus_flat = youngs_modulus_map.flatten()
    Indentation_flat = Indentation_map.flatten()

    mask_dopc = assigned_h_map == h_dopc
    mask_dppc = assigned_h_map == h_dppc

    print("Mean indentation (DOPC):", np.nanmean(Indentation_map[mask_dopc]))
    print("Mean indentation (DPPC):", np.nanmean(Indentation_map[mask_dppc]))



    # # --- Save Excel File with all data ---
    import pandas as pd

    df = pd.DataFrame({
        "Height (nm)": height_flat,
        "Young's Modulus (Pa)": modulus_flat,
        "Indentation (nm)": Indentation_flat
    })
    excel_path = os.path.join(output_folder, f"{force_map_basename}_data.xlsx")
    df.to_excel(excel_path, index=False)
    print(f"✅ Saved Excel file: {os.path.basename(excel_path)}")

    # --- Save Gwyddion ASCII Images ---
    out_YM = os.path.join(output_folder, f"{force_map_basename}_YM.gwy")
    out_CP = os.path.join(output_folder, f"{force_map_basename}_Indentation.gwy")

    save_to_gwy(youngs_modulus_map / 1e6, out_YM, title="Young's Modulus (MPa)", unit="MPa")
    save_to_gwy(Indentation_map, out_CP, title="Indentation (nm)", unit="nm")
    print("✅ Saved .gwy files for YM and CP")

