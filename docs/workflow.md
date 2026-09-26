# Analysis workflow

## Static force spectroscopy

1. Select Nanosurf NHF force-map files.
2. Extract approach/retract force-curve information.
3. Load the exported force-map data into the Young's modulus analysis GUI.
4. Apply baseline correction, clipping and optional downsampling.
5. Determine the contact point using the shared piecewise-contact routine.
6. Convert detector response to deflection and force using calibration parameters.
7. Calculate indentation relative to the contact point.
8. Apply the optional finite-thickness/bottom-effect correction using the
   sample thickness and tip radius.
9. Fit the corrected force-indentation relationship.
10. Generate Young's modulus and indentation maps.

## WaveMode NMA

1. Select the Nanosurf NHF WaveMode data.
2. Extract Free Wave and Deflection information.
3. Automatically pair corresponding files using the measurement identifiers in their filenames.
4. Reconstruct the force curves using the WaveMode processing parameters.
5. Apply baseline correction and contact-point detection.
6. Calculate indentation and fit the Hertz model.
7. Generate Young's modulus and indentation maps and export the results.
