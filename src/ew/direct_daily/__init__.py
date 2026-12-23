"""Daily scoring of the DIRECT architecture (direct_daily_v1, 29 Oct 2026): every PC every day, three label windows (1, 3 and 7 days), recent-change inputs.

    settings    days, windows, paths, sampling constants, log
    kernels     numba kernels: the window summaries of the frame (CORE 9, EVENTS 3, NEW 5) and the recent-change inputs for many (PC, day) pairs at once
    readings    the daily reading tables as arrays [PC, days, columns] for a chunk of PCs, the column plan (which inputs, from the frame_v3b record)
    eligible    scorable PC-days (7 or more days with readings in the 43 days before the alert day), labels of the three windows, the training rows
    features    the input matrix of (PC, day) pairs: summaries, recent-change inputs, PROFILE, HISTORY, PRESENCE, change counts, the Wi-Fi exception
    train       one XGBoost per issue and window, five out-of-fold folds by week, isotonic calibration
    score       every scorable PC every validation day, in chunks; only scores are kept
    alerts      the alert simulator (open 7 days, budget in new alerts per week) and the measures
    report      Tables 1 to 4 and the naming results
Test weeks W37-W41 and live weeks W42-W43 are never read or scored (no reading dated after 6 Sep 2026 is opened).
"""
