"""Switchable improvements of the early-warning pipeline (contest improve_v2).

One module per improvement (i1_triage ... i7_fixed_measure), each registered under its id (I1 ... I7) and switched on or off in configs/improvements.yaml (all false by default);
`python -m ew.run --experiment improve_v2_base --improve I2=on,I5=on` overrides the file for one run. With every switch off the pipeline gives exactly the BASE scores, lists and ranker output
(`python -m ew.improve check`). The base pipeline code (ew.direct) is untouched except for the call points that read the switches (ew/run.py and the improve_v2_ dispatch in ew/direct/run.py).
"""
