# Methodology

## Hertz model

For a spherical indenter, the shared implementation uses

`F = (4/3) E/(1-nu^2) sqrt(R) delta^(3/2)`

where `F` is force, `E` is Young's modulus, `R` is tip radius, `nu` is Poisson's ratio and `delta` is indentation.

The implementation can also include a finite-thickness correction using the sample thickness parameter supplied to the fitting function.

## Contact-point determination

The shared `find_piecewise_contact()` routine compares candidate breakpoints in the force curve using separate linear fits before and after each candidate. It incorporates noise estimation, a continuity penalty and optional positive-contact-slope/slope-ratio constraints. If the constrained search does not find a candidate, the routine retries with a relaxed slope-ratio condition.

## Interpretation

Young's modulus maps should be interpreted together with the force curves, indentation range, calibration parameters and sample geometry. In particular, apparent modulus can be affected by finite sample thickness, substrate effects, tip geometry, adhesion, viscoelasticity and contact-point uncertainty.
