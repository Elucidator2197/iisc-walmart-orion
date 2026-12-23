"""The freeze (PLAN 7.7, AG8): read every winner file, check gate G6, fit A, B and A+B on all R1 rows of W05 to W39, write models/ with a sha256 manifest, and write
the freeze marker that unlocks W40 to W43. One file per step: winners (what to fit), g6 (the gate), training_rows, detector_fit, model_b, model_ab, model_a,
calibrate, manifest, command. Settings: configs/freeze.yaml."""
