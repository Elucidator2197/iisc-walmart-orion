# compare_v1: comparison tables (validation W32-W36; settings chosen on the training weeks W22-W31 only)

Intervals: 95%, 1,000 resamples of PCs. Alerts: the frame-world fleet list (weights restore the fleet rate), not the whole-fleet simulation. Validation numbers of every setting are "not used for choosing".

## Final setup
```
{
 "knowledge graph": {
  "fixtype": {
   "best": "LTR",
   "right_label_top3_tickets": 407.0,
   "hours": 13576.79611111111,
   "PR_minus_B3": [
    -2.0,
    -20.0,
    16.0
   ],
   "LTR_minus_B3": [
    20.0,
    3.0,
    38.0
   ],
   "LTR_minus_PR": [
    22.0,
    7.0,
    38.0
   ],
   "graph_beats_B3": false
  },
  "team": {
   "best": "LTR",
   "right_label_top3_tickets": 679.0,
   "hours": 22309.994722222225,
   "PR_minus_B3": [
    -4.0,
    -22.0,
    13.025
   ],
   "LTR_minus_B3": [
    23.0,
    7.0,
    40.0
   ],
   "LTR_minus_PR": [
    27.0,
    16.0,
    40.0
   ],
   "graph_beats_B3": false
  }
 },
 "detectors": "Robust z-score",
 "classifiers, direct": "Logistic regression (saga)",
 "classifiers, mixed fusion": "Logistic regression (saga)"
}
```

## Part 1: knowledge graph

### Cross-validation on the training weeks, every setting
| algorithm | target | setting_index | setting | fold1 | fold2 | fold3 | fold4 | fold5 | cv_top3_tickets | cv_tickets_with_a_label | chosen | seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B1 | fixtype | 0 | {} | 239 | 264 | 195 | 199 | 177 | 1,074 | 3,606 | 1 | 0.535 |
| B1 | team | 0 | {} | 378 | 603 | 389 | 370 | 354 | 2,094 | 4,617 | 1 | 0.659 |
| B2 | fixtype | 0 | {'min_tickets': 5} | 348 | 350 | 340 | 316 | 342 | 1,696 | 3,606 | 1 | 0.189 |
| B2 | fixtype | 1 | {'min_tickets': 10} | 346 | 355 | 338 | 315 | 338 | 1,692 | 3,606 | 0 | 0.166 |
| B2 | fixtype | 2 | {'min_tickets': 20} | 335 | 344 | 329 | 306 | 333 | 1,647 | 3,606 | 0 | 0.158 |
| B2 | team | 0 | {'min_tickets': 5} | 517 | 818 | 568 | 586 | 588 | 3,077 | 4,617 | 1 | 0.194 |
| B2 | team | 1 | {'min_tickets': 10} | 517 | 806 | 563 | 583 | 591 | 3,060 | 4,617 | 0 | 0.168 |
| B2 | team | 2 | {'min_tickets': 20} | 515 | 785 | 544 | 568 | 584 | 2,996 | 4,617 | 0 | 0.165 |
| B3 | fixtype | 0 | {'lookback_days': 90} | 348 | 356 | 343 | 316 | 346 | 1,709 | 3,606 | 0 | 0.169 |
| B3 | fixtype | 1 | {'lookback_days': None} | 349 | 356 | 346 | 317 | 346 | 1,714 | 3,606 | 1 | 0.172 |
| B3 | team | 0 | {'lookback_days': 90} | 522 | 816 | 576 | 590 | 597 | 3,101 | 4,617 | 0 | 0.166 |
| B3 | team | 1 | {'lookback_days': None} | 524 | 819 | 577 | 594 | 599 | 3,113 | 4,617 | 1 | 0.168 |
| PR | fixtype | 0 | {'alpha': 0.5, 'half_life': 90, 'w_hist': 5, 'w_model': 3} | 338 | 370 | 342 | 299 | 347 | 1,696 | 3,606 | 1 | 62.0 |
| PR | fixtype | 1 | {'alpha': 0.3, 'half_life': 90, 'w_hist': 3, 'w_model': 3} | 336 | 374 | 339 | 300 | 303 | 1,652 | 3,606 | 0 | 45.9 |
| PR | fixtype | 2 | {'alpha': 0.5, 'half_life': 90, 'w_hist': 1, 'w_model': 1} | 341 | 361 | 338 | 317 | 299 | 1,656 | 3,606 | 0 | 23.5 |
| PR | fixtype | 3 | {'alpha': 0.3, 'half_life': 30, 'w_hist': 3, 'w_model': 1} | 334 | 389 | 299 | 314 | 297 | 1,633 | 3,606 | 0 | 45.6 |
| PR | fixtype | 4 | {'alpha': 0.15, 'half_life': 30, 'w_hist': 5, 'w_model': 3} | 333 | 351 | 316 | 292 | 337 | 1,629 | 3,606 | 0 | 93.0 |
| PR | fixtype | 5 | {'alpha': 0.15, 'half_life': None, 'w_hist': 3, 'w_model': 1} | 343 | 347 | 342 | 307 | 298 | 1,637 | 3,606 | 0 | 95.2 |
| PR | fixtype | 6 | {'alpha': 0.3, 'half_life': 90, 'w_hist': 3, 'w_model': 1} | 341 | 356 | 339 | 311 | 296 | 1,643 | 3,606 | 0 | 44.9 |
| PR | fixtype | 7 | {'alpha': 0.5, 'half_life': 30, 'w_hist': 1, 'w_model': 1} | 337 | 395 | 327 | 312 | 296 | 1,667 | 3,606 | 0 | 23.3 |
| PR | team | 0 | {'alpha': 0.5, 'half_life': 90, 'w_hist': 5, 'w_model': 3} | 545 | 846 | 604 | 616 | 601 | 3,212 | 4,617 | 1 | 24.1 |
| PR | team | 1 | {'alpha': 0.3, 'half_life': 90, 'w_hist': 3, 'w_model': 3} | 542 | 839 | 605 | 615 | 598 | 3,199 | 4,617 | 0 | 43.7 |
| PR | team | 2 | {'alpha': 0.5, 'half_life': 90, 'w_hist': 1, 'w_model': 1} | 540 | 823 | 601 | 616 | 599 | 3,179 | 4,617 | 0 | 23.3 |
| PR | team | 3 | {'alpha': 0.3, 'half_life': 30, 'w_hist': 3, 'w_model': 1} | 538 | 826 | 591 | 606 | 592 | 3,153 | 4,617 | 0 | 45.1 |
| PR | team | 4 | {'alpha': 0.15, 'half_life': 30, 'w_hist': 5, 'w_model': 3} | 540 | 837 | 588 | 614 | 588 | 3,167 | 4,617 | 0 | 102 |
| PR | team | 5 | {'alpha': 0.15, 'half_life': None, 'w_hist': 3, 'w_model': 1} | 515 | 802 | 570 | 588 | 571 | 3,046 | 4,617 | 0 | 92.6 |
| PR | team | 6 | {'alpha': 0.3, 'half_life': 90, 'w_hist': 3, 'w_model': 1} | 530 | 821 | 594 | 615 | 590 | 3,150 | 4,617 | 0 | 45.1 |
| PR | team | 7 | {'alpha': 0.5, 'half_life': 30, 'w_hist': 1, 'w_model': 1} | 537 | 830 | 600 | 619 | 595 | 3,181 | 4,617 | 0 | 23.3 |
| LTR | fixtype | 0 | {'num_leaves': 15, 'learning_rate': 0.05, 'min_data_in_leaf': 20} | 352 | 355 | 352 | 332 | 366 | 1,757 | 3,606 | 1 | 4.522 |
| LTR | fixtype | 1 | {'num_leaves': 15, 'learning_rate': 0.05, 'min_data_in_leaf': 50} | 363 | 342 | 349 | 327 | 363 | 1,744 | 3,606 | 0 | 4.324 |
| LTR | fixtype | 2 | {'num_leaves': 15, 'learning_rate': 0.1, 'min_data_in_leaf': 20} | 355 | 331 | 347 | 329 | 356 | 1,718 | 3,606 | 0 | 4.314 |
| LTR | fixtype | 3 | {'num_leaves': 15, 'learning_rate': 0.1, 'min_data_in_leaf': 50} | 345 | 345 | 350 | 330 | 350 | 1,720 | 3,606 | 0 | 4.245 |
| LTR | fixtype | 4 | {'num_leaves': 31, 'learning_rate': 0.05, 'min_data_in_leaf': 20} | 358 | 347 | 319 | 325 | 364 | 1,713 | 3,606 | 0 | 8.093 |
| LTR | fixtype | 5 | {'num_leaves': 31, 'learning_rate': 0.05, 'min_data_in_leaf': 50} | 351 | 346 | 355 | 325 | 318 | 1,695 | 3,606 | 0 | 7.481 |
| LTR | fixtype | 6 | {'num_leaves': 31, 'learning_rate': 0.1, 'min_data_in_leaf': 20} | 344 | 349 | 300 | 307 | 356 | 1,656 | 3,606 | 0 | 7.578 |
| LTR | fixtype | 7 | {'num_leaves': 31, 'learning_rate': 0.1, 'min_data_in_leaf': 50} | 329 | 337 | 346 | 306 | 353 | 1,671 | 3,606 | 0 | 7.469 |
| LTR | team | 0 | {'num_leaves': 15, 'learning_rate': 0.05, 'min_data_in_leaf': 20} | 562 | 871 | 608 | 640 | 607 | 3,288 | 4,617 | 0 | 10.5 |
| LTR | team | 1 | {'num_leaves': 15, 'learning_rate': 0.05, 'min_data_in_leaf': 50} | 562 | 871 | 607 | 634 | 610 | 3,284 | 4,617 | 0 | 10.5 |
| LTR | team | 2 | {'num_leaves': 15, 'learning_rate': 0.1, 'min_data_in_leaf': 20} | 568 | 863 | 611 | 636 | 607 | 3,285 | 4,617 | 0 | 10.7 |
| LTR | team | 3 | {'num_leaves': 15, 'learning_rate': 0.1, 'min_data_in_leaf': 50} | 567 | 870 | 605 | 639 | 606 | 3,287 | 4,617 | 0 | 10.8 |
| LTR | team | 4 | {'num_leaves': 31, 'learning_rate': 0.05, 'min_data_in_leaf': 20} | 567 | 867 | 611 | 638 | 604 | 3,287 | 4,617 | 0 | 14.5 |
| LTR | team | 5 | {'num_leaves': 31, 'learning_rate': 0.05, 'min_data_in_leaf': 50} | 565 | 868 | 605 | 645 | 606 | 3,289 | 4,617 | 1 | 14.5 |
| LTR | team | 6 | {'num_leaves': 31, 'learning_rate': 0.1, 'min_data_in_leaf': 20} | 559 | 864 | 606 | 642 | 603 | 3,274 | 4,617 | 0 | 14.9 |
| LTR | team | 7 | {'num_leaves': 31, 'learning_rate': 0.1, 'min_data_in_leaf': 50} | 553 | 858 | 603 | 634 | 595 | 3,243 | 4,617 | 0 | 15.0 |

### Validation of all settings (not used for choosing)
| algorithm | target | setting_index | setting | validation_tickets | named_in_top3 | hit_at_1 | hit_at_3 | mrr | chosen_by_training_weeks | note |
|---|---|---|---|---|---|---|---|---|---|---|
| B1 | fixtype | 0 | {} | 970 | 354 | 0.230 | 0.365 | 0.364 | 1 | validation not used for choosing |
| B1 | team | 0 | {} | 1,305 | 604 | 0.242 | 0.463 | 0.394 | 1 | validation not used for choosing |
| B2 | fixtype | 0 | {'min_tickets': 5} | 970 | 488 | 0.325 | 0.503 | 0.469 | 1 | validation not used for choosing |
| B2 | fixtype | 1 | {'min_tickets': 10} | 970 | 482 | 0.321 | 0.497 | 0.466 | 0 | validation not used for choosing |
| B2 | fixtype | 2 | {'min_tickets': 20} | 970 | 474 | 0.311 | 0.489 | 0.458 | 0 | validation not used for choosing |
| B2 | team | 0 | {'min_tickets': 5} | 1,305 | 921 | 0.511 | 0.706 | 0.628 | 1 | validation not used for choosing |
| B2 | team | 1 | {'min_tickets': 10} | 1,305 | 908 | 0.500 | 0.696 | 0.619 | 0 | validation not used for choosing |
| B2 | team | 2 | {'min_tickets': 20} | 1,305 | 881 | 0.481 | 0.675 | 0.602 | 0 | validation not used for choosing |
| B3 | fixtype | 0 | {'lookback_days': 90} | 970 | 491 | 0.328 | 0.506 | 0.473 | 0 | validation not used for choosing |
| B3 | fixtype | 1 | {'lookback_days': None} | 970 | 492 | 0.326 | 0.507 | 0.471 | 1 | validation not used for choosing |
| B3 | team | 0 | {'lookback_days': 90} | 1,305 | 925 | 0.524 | 0.709 | 0.637 | 0 | validation not used for choosing |
| B3 | team | 1 | {'lookback_days': None} | 1,305 | 934 | 0.533 | 0.716 | 0.644 | 1 | validation not used for choosing |
| PR | fixtype | 0 | {'alpha': 0.5, 'half_life': 90, 'w_hist': 5, 'w_model': 3} | 970 | 501 | 0.303 | 0.516 | 0.458 | 1 | validation not used for choosing |
| PR | fixtype | 1 | {'alpha': 0.3, 'half_life': 90, 'w_hist': 3, 'w_model': 3} | 970 | 494 | 0.306 | 0.509 | 0.459 | 0 | validation not used for choosing |
| PR | fixtype | 2 | {'alpha': 0.5, 'half_life': 90, 'w_hist': 1, 'w_model': 1} | 970 | 495 | 0.312 | 0.510 | 0.468 | 0 | validation not used for choosing |
| PR | fixtype | 3 | {'alpha': 0.3, 'half_life': 30, 'w_hist': 3, 'w_model': 1} | 970 | 522 | 0.336 | 0.538 | 0.483 | 0 | validation not used for choosing |
| PR | fixtype | 4 | {'alpha': 0.15, 'half_life': 30, 'w_hist': 5, 'w_model': 3} | 970 | 505 | 0.323 | 0.521 | 0.468 | 0 | validation not used for choosing |
| PR | fixtype | 5 | {'alpha': 0.15, 'half_life': None, 'w_hist': 3, 'w_model': 1} | 970 | 503 | 0.297 | 0.519 | 0.454 | 0 | validation not used for choosing |
| PR | fixtype | 6 | {'alpha': 0.3, 'half_life': 90, 'w_hist': 3, 'w_model': 1} | 970 | 500 | 0.316 | 0.515 | 0.471 | 0 | validation not used for choosing |
| PR | fixtype | 7 | {'alpha': 0.5, 'half_life': 30, 'w_hist': 1, 'w_model': 1} | 970 | 519 | 0.333 | 0.535 | 0.481 | 0 | validation not used for choosing |
| PR | team | 0 | {'alpha': 0.5, 'half_life': 90, 'w_hist': 5, 'w_model': 3} | 1,305 | 946 | 0.523 | 0.725 | 0.644 | 1 | validation not used for choosing |
| PR | team | 1 | {'alpha': 0.3, 'half_life': 90, 'w_hist': 3, 'w_model': 3} | 1,305 | 941 | 0.520 | 0.721 | 0.640 | 0 | validation not used for choosing |
| PR | team | 2 | {'alpha': 0.5, 'half_life': 90, 'w_hist': 1, 'w_model': 1} | 1,305 | 943 | 0.512 | 0.723 | 0.634 | 0 | validation not used for choosing |
| PR | team | 3 | {'alpha': 0.3, 'half_life': 30, 'w_hist': 3, 'w_model': 1} | 1,305 | 936 | 0.507 | 0.717 | 0.630 | 0 | validation not used for choosing |
| PR | team | 4 | {'alpha': 0.15, 'half_life': 30, 'w_hist': 5, 'w_model': 3} | 1,305 | 938 | 0.507 | 0.719 | 0.630 | 0 | validation not used for choosing |
| PR | team | 5 | {'alpha': 0.15, 'half_life': None, 'w_hist': 3, 'w_model': 1} | 1,305 | 898 | 0.497 | 0.688 | 0.616 | 0 | validation not used for choosing |
| PR | team | 6 | {'alpha': 0.3, 'half_life': 90, 'w_hist': 3, 'w_model': 1} | 1,305 | 933 | 0.510 | 0.715 | 0.629 | 0 | validation not used for choosing |
| PR | team | 7 | {'alpha': 0.5, 'half_life': 30, 'w_hist': 1, 'w_model': 1} | 1,305 | 938 | 0.520 | 0.719 | 0.637 | 0 | validation not used for choosing |
| LTR | fixtype | 0 | {'num_leaves': 15, 'learning_rate': 0.05, 'min_data_in_leaf': 20} | 970 | 524 | 0.345 | 0.540 | 0.489 | 1 | validation not used for choosing |
| LTR | fixtype | 1 | {'num_leaves': 15, 'learning_rate': 0.05, 'min_data_in_leaf': 50} | 970 | 527 | 0.352 | 0.543 | 0.494 | 0 | validation not used for choosing |
| LTR | fixtype | 2 | {'num_leaves': 15, 'learning_rate': 0.1, 'min_data_in_leaf': 20} | 970 | 524 | 0.333 | 0.540 | 0.484 | 0 | validation not used for choosing |
| LTR | fixtype | 3 | {'num_leaves': 15, 'learning_rate': 0.1, 'min_data_in_leaf': 50} | 970 | 523 | 0.343 | 0.539 | 0.490 | 0 | validation not used for choosing |
| LTR | fixtype | 4 | {'num_leaves': 31, 'learning_rate': 0.05, 'min_data_in_leaf': 20} | 970 | 517 | 0.346 | 0.533 | 0.489 | 0 | validation not used for choosing |
| LTR | fixtype | 5 | {'num_leaves': 31, 'learning_rate': 0.05, 'min_data_in_leaf': 50} | 970 | 523 | 0.358 | 0.539 | 0.496 | 0 | validation not used for choosing |
| LTR | fixtype | 6 | {'num_leaves': 31, 'learning_rate': 0.1, 'min_data_in_leaf': 20} | 970 | 516 | 0.346 | 0.532 | 0.486 | 0 | validation not used for choosing |
| LTR | fixtype | 7 | {'num_leaves': 31, 'learning_rate': 0.1, 'min_data_in_leaf': 50} | 970 | 518 | 0.352 | 0.534 | 0.490 | 0 | validation not used for choosing |
| LTR | team | 0 | {'num_leaves': 15, 'learning_rate': 0.05, 'min_data_in_leaf': 20} | 1,305 | 976 | 0.565 | 0.748 | 0.675 | 0 | validation not used for choosing |
| LTR | team | 1 | {'num_leaves': 15, 'learning_rate': 0.05, 'min_data_in_leaf': 50} | 1,305 | 981 | 0.563 | 0.752 | 0.675 | 0 | validation not used for choosing |
| LTR | team | 2 | {'num_leaves': 15, 'learning_rate': 0.1, 'min_data_in_leaf': 20} | 1,305 | 969 | 0.572 | 0.743 | 0.679 | 0 | validation not used for choosing |
| LTR | team | 3 | {'num_leaves': 15, 'learning_rate': 0.1, 'min_data_in_leaf': 50} | 1,305 | 979 | 0.566 | 0.750 | 0.675 | 0 | validation not used for choosing |
| LTR | team | 4 | {'num_leaves': 31, 'learning_rate': 0.05, 'min_data_in_leaf': 20} | 1,305 | 968 | 0.568 | 0.742 | 0.677 | 0 | validation not used for choosing |
| LTR | team | 5 | {'num_leaves': 31, 'learning_rate': 0.05, 'min_data_in_leaf': 50} | 1,305 | 983 | 0.559 | 0.753 | 0.673 | 1 | validation not used for choosing |
| LTR | team | 6 | {'num_leaves': 31, 'learning_rate': 0.1, 'min_data_in_leaf': 20} | 1,305 | 966 | 0.568 | 0.740 | 0.674 | 0 | validation not used for choosing |
| LTR | team | 7 | {'num_leaves': 31, 'learning_rate': 0.1, 'min_data_in_leaf': 50} | 1,305 | 971 | 0.566 | 0.744 | 0.675 | 0 | validation not used for choosing |

### Generic fix types dropped
| fix_type | tickets | share_of_tickets_with_a_fix_type |
|---|---|---|
| FT01 | 711 | 0.059 |
| FT17 | 307 | 0.026 |
| FT42 | 304 | 0.025 |
| FT44 | 84 | 0.007 |
| FT47 | 59 | 0.005 |
| FT48 | 91 | 0.008 |
| FT07 | 474 | 0.039 |
| FT49 | 70 | 0.006 |
| FT50 | 20 | 0.002 |
| all dropped types | 2,120 | 0.176 |

### (a) given the true issue: hit@1, hit@3, MRR (TOTAL rows)
| target | algorithm | issue | measure | tickets | value | lo | hi | minus_built | minus_built_lo | minus_built_hi |
|---|---|---|---|---|---|---|---|---|---|---|
| fixtype | B1 | TOTAL | hit_at_1 | 970 | 0.230 | 0.201 | 0.258 | -0.005 | -0.020 | 0.006 |
| fixtype | B1 | TOTAL | hit_at_3 | 970 | 0.365 | 0.332 | 0.399 | -0.079 | -0.103 | -0.057 |
| fixtype | B1 | TOTAL | mrr | 970 | 0.364 | 0.339 | 0.389 | -0.024 | -0.038 | -0.015 |
| fixtype | B2 | TOTAL | hit_at_1 | 970 | 0.325 | 0.292 | 0.358 | 0.090 | 0.058 | 0.121 |
| fixtype | B2 | TOTAL | hit_at_3 | 970 | 0.503 | 0.469 | 0.537 | 0.059 | 0.024 | 0.092 |
| fixtype | B2 | TOTAL | mrr | 970 | 0.469 | 0.441 | 0.496 | 0.081 | 0.056 | 0.104 |
| fixtype | B3 | TOTAL | hit_at_1 | 970 | 0.326 | 0.292 | 0.358 | 0.091 | 0.062 | 0.118 |
| fixtype | B3 | TOTAL | hit_at_3 | 970 | 0.507 | 0.475 | 0.544 | 0.063 | 0.033 | 0.094 |
| fixtype | B3 | TOTAL | mrr | 970 | 0.471 | 0.444 | 0.497 | 0.083 | 0.062 | 0.105 |
| fixtype | PR | TOTAL | hit_at_1 | 970 | 0.303 | 0.271 | 0.338 | 0.068 | 0.039 | 0.097 |
| fixtype | PR | TOTAL | hit_at_3 | 970 | 0.516 | 0.482 | 0.549 | 0.072 | 0.037 | 0.107 |
| fixtype | PR | TOTAL | mrr | 970 | 0.458 | 0.431 | 0.485 | 0.070 | 0.047 | 0.093 |
| fixtype | LTR | TOTAL | hit_at_1 | 970 | 0.345 | 0.313 | 0.380 | 0.110 | 0.080 | 0.140 |
| fixtype | LTR | TOTAL | hit_at_3 | 970 | 0.540 | 0.506 | 0.575 | 0.096 | 0.062 | 0.128 |
| fixtype | LTR | TOTAL | mrr | 970 | 0.489 | 0.462 | 0.516 | 0.101 | 0.079 | 0.124 |
| fixtype | BUILT | TOTAL | hit_at_1 | 970 | 0.235 | 0.207 | 0.264 |  |  |  |
| fixtype | BUILT | TOTAL | hit_at_3 | 970 | 0.444 | 0.415 | 0.476 |  |  |  |
| fixtype | BUILT | TOTAL | mrr | 970 | 0.388 | 0.364 | 0.412 |  |  |  |
| team | B1 | TOTAL | hit_at_1 | 1,305 | 0.242 | 0.219 | 0.267 | -0.008 | -0.017 | -0.001 |
| team | B1 | TOTAL | hit_at_3 | 1,305 | 0.463 | 0.432 | 0.493 | -0.074 | -0.094 | -0.055 |
| team | B1 | TOTAL | mrr | 1,305 | 0.394 | 0.373 | 0.416 | -0.032 | -0.042 | -0.025 |
| team | B2 | TOTAL | hit_at_1 | 1,305 | 0.511 | 0.480 | 0.540 | 0.261 | 0.227 | 0.294 |
| team | B2 | TOTAL | hit_at_3 | 1,305 | 0.706 | 0.677 | 0.732 | 0.169 | 0.143 | 0.197 |
| team | B2 | TOTAL | mrr | 1,305 | 0.628 | 0.602 | 0.652 | 0.201 | 0.176 | 0.225 |
| team | B3 | TOTAL | hit_at_1 | 1,305 | 0.533 | 0.502 | 0.560 | 0.283 | 0.252 | 0.316 |
| team | B3 | TOTAL | hit_at_3 | 1,305 | 0.716 | 0.689 | 0.740 | 0.179 | 0.153 | 0.205 |
| team | B3 | TOTAL | mrr | 1,305 | 0.644 | 0.618 | 0.666 | 0.217 | 0.195 | 0.239 |
| team | PR | TOTAL | hit_at_1 | 1,305 | 0.523 | 0.492 | 0.550 | 0.273 | 0.243 | 0.303 |
| team | PR | TOTAL | hit_at_3 | 1,305 | 0.725 | 0.698 | 0.749 | 0.188 | 0.161 | 0.214 |
| team | PR | TOTAL | mrr | 1,305 | 0.644 | 0.619 | 0.665 | 0.217 | 0.196 | 0.238 |
| team | LTR | TOTAL | hit_at_1 | 1,305 | 0.559 | 0.530 | 0.587 | 0.309 | 0.277 | 0.342 |
| team | LTR | TOTAL | hit_at_3 | 1,305 | 0.753 | 0.728 | 0.777 | 0.216 | 0.190 | 0.241 |
| team | LTR | TOTAL | mrr | 1,305 | 0.673 | 0.650 | 0.694 | 0.246 | 0.224 | 0.268 |
| team | BUILT | TOTAL | hit_at_1 | 1,305 | 0.250 | 0.225 | 0.276 |  |  |  |
| team | BUILT | TOTAL | hit_at_3 | 1,305 | 0.537 | 0.508 | 0.567 |  |  |  |
| team | BUILT | TOTAL | mrr | 1,305 | 0.427 | 0.404 | 0.449 |  |  |  |

### (a) paired differences
| target | a | b | measure | a_minus_b | lo | hi |
|---|---|---|---|---|---|---|
| fixtype | B1 | B2 | hit_at_1 | -0.095 | -0.125 | -0.065 |
| fixtype | B1 | B2 | hit_at_3 | -0.138 | -0.172 | -0.104 |
| fixtype | B1 | B3 | hit_at_1 | -0.096 | -0.126 | -0.066 |
| fixtype | B1 | B3 | hit_at_3 | -0.142 | -0.176 | -0.110 |
| fixtype | B1 | PR | hit_at_1 | -0.073 | -0.105 | -0.042 |
| fixtype | B1 | PR | hit_at_3 | -0.152 | -0.189 | -0.116 |
| fixtype | B1 | LTR | hit_at_1 | -0.115 | -0.148 | -0.084 |
| fixtype | B1 | LTR | hit_at_3 | -0.175 | -0.212 | -0.141 |
| fixtype | B1 | BUILT | hit_at_1 | -0.005 | -0.020 | 0.006 |
| fixtype | B1 | BUILT | hit_at_3 | -0.079 | -0.103 | -0.057 |
| fixtype | B2 | B3 | hit_at_1 | -0.001 | -0.019 | 0.017 |
| fixtype | B2 | B3 | hit_at_3 | -0.004 | -0.022 | 0.012 |
| fixtype | B2 | PR | hit_at_1 | 0.022 | -0.011 | 0.052 |
| fixtype | B2 | PR | hit_at_3 | -0.013 | -0.042 | 0.014 |
| fixtype | B2 | LTR | hit_at_1 | -0.021 | -0.045 | 0.003 |
| fixtype | B2 | LTR | hit_at_3 | -0.037 | -0.063 | -0.012 |
| fixtype | B2 | BUILT | hit_at_1 | 0.090 | 0.058 | 0.121 |
| fixtype | B2 | BUILT | hit_at_3 | 0.059 | 0.024 | 0.092 |
| fixtype | B3 | PR | hit_at_1 | 0.023 | -0.001 | 0.045 |
| fixtype | B3 | PR | hit_at_3 | -0.009 | -0.035 | 0.017 |
| fixtype | B3 | LTR | hit_at_1 | -0.020 | -0.041 | 0.000 |
| fixtype | B3 | LTR | hit_at_3 | -0.033 | -0.055 | -0.010 |
| fixtype | B3 | BUILT | hit_at_1 | 0.091 | 0.062 | 0.118 |
| fixtype | B3 | BUILT | hit_at_3 | 0.063 | 0.033 | 0.094 |
| fixtype | LTR | PR | hit_at_1 | 0.042 | 0.018 | 0.067 |
| fixtype | LTR | PR | hit_at_3 | 0.024 | 0.003 | 0.045 |
| fixtype | BUILT | PR | hit_at_1 | -0.068 | -0.097 | -0.039 |
| fixtype | BUILT | PR | hit_at_3 | -0.072 | -0.107 | -0.037 |
| fixtype | BUILT | LTR | hit_at_1 | -0.110 | -0.140 | -0.080 |
| fixtype | BUILT | LTR | hit_at_3 | -0.096 | -0.128 | -0.062 |
| team | B1 | B2 | hit_at_1 | -0.269 | -0.302 | -0.237 |
| team | B1 | B2 | hit_at_3 | -0.243 | -0.270 | -0.214 |
| team | B1 | B3 | hit_at_1 | -0.290 | -0.323 | -0.260 |
| team | B1 | B3 | hit_at_3 | -0.253 | -0.280 | -0.225 |
| team | B1 | PR | hit_at_1 | -0.280 | -0.310 | -0.250 |
| team | B1 | PR | hit_at_3 | -0.262 | -0.289 | -0.235 |
| team | B1 | LTR | hit_at_1 | -0.316 | -0.351 | -0.284 |
| team | B1 | LTR | hit_at_3 | -0.290 | -0.316 | -0.263 |
| team | B1 | BUILT | hit_at_1 | -0.008 | -0.017 | -0.001 |
| team | B1 | BUILT | hit_at_3 | -0.074 | -0.094 | -0.055 |
| team | B2 | B3 | hit_at_1 | -0.021 | -0.036 | -0.008 |
| team | B2 | B3 | hit_at_3 | -0.010 | -0.022 | 0.001 |
| team | B2 | PR | hit_at_1 | -0.011 | -0.038 | 0.013 |
| team | B2 | PR | hit_at_3 | -0.019 | -0.039 | 0.002 |
| team | B2 | LTR | hit_at_1 | -0.048 | -0.069 | -0.027 |
| team | B2 | LTR | hit_at_3 | -0.048 | -0.066 | -0.029 |
| team | B2 | BUILT | hit_at_1 | 0.261 | 0.227 | 0.294 |
| team | B2 | BUILT | hit_at_3 | 0.169 | 0.143 | 0.197 |
| team | B3 | PR | hit_at_1 | 0.010 | -0.010 | 0.031 |
| team | B3 | PR | hit_at_3 | -0.009 | -0.026 | 0.009 |
| team | B3 | LTR | hit_at_1 | -0.026 | -0.044 | -0.009 |
| team | B3 | LTR | hit_at_3 | -0.038 | -0.054 | -0.020 |
| team | B3 | BUILT | hit_at_1 | 0.283 | 0.252 | 0.316 |
| team | B3 | BUILT | hit_at_3 | 0.179 | 0.153 | 0.205 |
| team | LTR | PR | hit_at_1 | 0.036 | 0.018 | 0.055 |
| team | LTR | PR | hit_at_3 | 0.028 | 0.016 | 0.040 |
| team | BUILT | PR | hit_at_1 | -0.273 | -0.303 | -0.243 |
| team | BUILT | PR | hit_at_3 | -0.188 | -0.214 | -0.161 |
| team | BUILT | LTR | hit_at_1 | -0.309 | -0.342 | -0.277 |
| team | BUILT | LTR | hit_at_3 | -0.216 | -0.241 | -0.190 |

### (b) end to end: named and right label
| target | architecture | algorithm | scorable_tickets_with_a_known_label | scorable_tickets | scorable_hours | top3_tickets | top3_tickets_lo | top3_tickets_hi | top3_hours | top3_hours_lo | top3_hours_hi | top1_tickets | top1_tickets_lo | top1_tickets_hi | top1_hours | top1_hours_lo | top1_hours_hi | right3_top3_tickets | right3_top3_tickets_lo | right3_top3_tickets_hi | right3_top3_hours | right3_top3_hours_lo | right3_top3_hours_hi | right1_top3_tickets | right1_top3_tickets_lo | right1_top3_tickets_hi | right1_top3_hours | right1_top3_hours_lo | right1_top3_hours_hi | right3_top1_tickets | right3_top1_tickets_lo | right3_top1_tickets_hi | right3_top1_hours | right3_top1_hours_lo | right3_top1_hours_hi | right1_top1_tickets | right1_top1_tickets_lo | right1_top1_tickets_hi | right1_top1_hours | right1_top1_hours_lo | right1_top1_hours_hi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixtype | direct | B1 | 768 | 1,359 | 108,181 | 1,158 | 1,084 | 1,235 | 88,965 | 75,886 | 102,483 | 786 | 725 | 850 | 49,653 | 39,867 | 60,811 | 272 | 238 | 310 | 6,809 | 5,004 | 8,890 | 170 | 143 | 199 | 4,402 | 3,121 | 5,829 | 202 | 172 | 235 | 5,759 | 4,035 | 7,722 | 141 | 116 | 169 | 4,062 | 2,801 | 5,492 |
| fixtype | direct | B2 | 768 | 1,359 | 108,181 | 1,158 | 1,084 | 1,235 | 88,965 | 75,886 | 102,483 | 786 | 725 | 850 | 49,653 | 39,867 | 60,811 | 388 | 344 | 431 | 10,349 | 8,169 | 12,798 | 258 | 226 | 296 | 6,399 | 4,794 | 8,346 | 286 | 249 | 321 | 7,633 | 5,807 | 9,719 | 194 | 163 | 225 | 4,998 | 3,578 | 6,491 |
| fixtype | direct | B3 | 768 | 1,359 | 108,181 | 1,158 | 1,084 | 1,235 | 88,965 | 75,886 | 102,483 | 786 | 725 | 850 | 49,653 | 39,867 | 60,811 | 387 | 344 | 431 | 9,885 | 7,793 | 12,191 | 254 | 221 | 293 | 5,830 | 4,263 | 7,527 | 283 | 245 | 319 | 7,560 | 5,735 | 9,631 | 194 | 163 | 227 | 4,699 | 3,358 | 6,187 |
| fixtype | direct | PR | 768 | 1,359 | 108,181 | 1,158 | 1,084 | 1,235 | 88,965 | 75,886 | 102,483 | 786 | 725 | 850 | 49,653 | 39,867 | 60,811 | 385 | 340 | 430 | 11,309 | 8,724 | 14,363 | 233 | 199 | 266 | 6,390 | 4,554 | 8,556 | 279 | 239 | 317 | 7,917 | 5,895 | 10,005 | 178 | 148 | 207 | 4,722 | 3,302 | 6,184 |
| fixtype | direct | LTR | 768 | 1,359 | 108,181 | 1,158 | 1,084 | 1,235 | 88,965 | 75,886 | 102,483 | 786 | 725 | 850 | 49,653 | 39,867 | 60,811 | 407 | 363 | 452 | 13,577 | 10,411 | 16,848 | 274 | 240 | 311 | 7,592 | 5,476 | 10,029 | 289 | 250 | 324 | 8,277 | 6,172 | 10,546 | 193 | 163 | 225 | 4,831 | 3,425 | 6,347 |
| fixtype | direct | BUILT | 768 | 1,359 | 108,181 | 1,158 | 1,084 | 1,235 | 88,965 | 75,886 | 102,483 | 786 | 725 | 850 | 49,653 | 39,867 | 60,811 | 331 | 294 | 372 | 8,241 | 6,188 | 10,554 | 167 | 141 | 196 | 4,396 | 3,118 | 5,818 | 236 | 203 | 272 | 6,126 | 4,352 | 7,997 | 138 | 114 | 166 | 4,056 | 2,792 | 5,481 |
| fixtype | mixed | B1 | 768 | 1,359 | 108,181 | 1,139 | 1,067 | 1,217 | 85,477 | 72,922 | 99,694 | 766 | 705 | 830 | 49,717 | 40,269 | 60,291 | 251 | 217 | 288 | 7,163 | 5,247 | 9,315 | 152 | 126 | 179 | 4,580 | 3,249 | 6,000 | 175 | 147 | 207 | 5,337 | 3,733 | 7,126 | 125 | 102 | 151 | 3,732 | 2,478 | 5,115 |
| fixtype | mixed | B2 | 768 | 1,359 | 108,181 | 1,139 | 1,067 | 1,217 | 85,477 | 72,922 | 99,694 | 766 | 705 | 830 | 49,717 | 40,269 | 60,291 | 374 | 331 | 416 | 11,007 | 8,576 | 13,612 | 242 | 208 | 277 | 6,216 | 4,559 | 8,200 | 252 | 218 | 286 | 7,326 | 5,433 | 9,452 | 166 | 138 | 196 | 4,397 | 2,988 | 5,840 |
| fixtype | mixed | B3 | 768 | 1,359 | 108,181 | 1,139 | 1,067 | 1,217 | 85,477 | 72,922 | 99,694 | 766 | 705 | 830 | 49,717 | 40,269 | 60,291 | 370 | 329 | 411 | 10,359 | 8,062 | 12,854 | 238 | 204 | 274 | 5,494 | 4,013 | 7,222 | 251 | 218 | 287 | 7,305 | 5,396 | 9,456 | 164 | 134 | 194 | 4,112 | 2,768 | 5,504 |
| fixtype | mixed | PR | 768 | 1,359 | 108,181 | 1,139 | 1,067 | 1,217 | 85,477 | 72,922 | 99,694 | 766 | 705 | 830 | 49,717 | 40,269 | 60,291 | 370 | 323 | 415 | 11,496 | 8,856 | 14,504 | 218 | 184 | 250 | 6,286 | 4,338 | 8,357 | 251 | 216 | 290 | 7,269 | 5,345 | 9,354 | 157 | 127 | 186 | 4,128 | 2,789 | 5,577 |
| fixtype | mixed | LTR | 768 | 1,359 | 108,181 | 1,139 | 1,067 | 1,217 | 85,477 | 72,922 | 99,694 | 766 | 705 | 830 | 49,717 | 40,269 | 60,291 | 394 | 349 | 439 | 13,935 | 10,742 | 17,173 | 259 | 224 | 294 | 7,618 | 5,517 | 10,153 | 267 | 234 | 305 | 9,089 | 6,682 | 11,498 | 171 | 142 | 201 | 4,989 | 3,438 | 6,591 |
| fixtype | mixed | BUILT | 768 | 1,359 | 108,181 | 1,139 | 1,067 | 1,217 | 85,477 | 72,922 | 99,694 | 766 | 705 | 830 | 49,717 | 40,269 | 60,291 | 309 | 272 | 349 | 8,288 | 6,206 | 10,560 | 149 | 124 | 177 | 4,574 | 3,238 | 5,985 | 203 | 171 | 237 | 5,744 | 4,052 | 7,556 | 122 | 98.0 | 149 | 3,726 | 2,479 | 5,109 |
| team | direct | B1 | 983 | 1,359 | 108,181 | 1,158 | 1,084 | 1,235 | 88,965 | 75,886 | 102,483 | 786 | 725 | 850 | 49,653 | 39,867 | 60,811 | 407 | 365 | 451 | 12,812 | 9,961 | 15,785 | 183 | 153 | 210 | 5,373 | 3,905 | 6,908 | 293 | 254 | 332 | 8,356 | 6,366 | 10,483 | 150 | 123 | 176 | 4,224 | 3,022 | 5,553 |
| team | direct | B2 | 983 | 1,359 | 108,181 | 1,158 | 1,084 | 1,235 | 88,965 | 75,886 | 102,483 | 786 | 725 | 850 | 49,653 | 39,867 | 60,811 | 645 | 591 | 706 | 20,517 | 16,817 | 24,421 | 492 | 441 | 547 | 13,109 | 10,288 | 15,903 | 465 | 415 | 516 | 13,200 | 10,697 | 16,185 | 364 | 319 | 408 | 8,652 | 6,636 | 10,810 |
| team | direct | B3 | 983 | 1,359 | 108,181 | 1,158 | 1,084 | 1,235 | 88,965 | 75,886 | 102,483 | 786 | 725 | 850 | 49,653 | 39,867 | 60,811 | 656 | 603 | 716 | 20,305 | 16,629 | 24,071 | 512 | 463 | 566 | 12,824 | 9,943 | 15,768 | 476 | 424 | 526 | 13,280 | 10,771 | 16,299 | 384 | 340 | 428 | 8,740 | 6,712 | 10,874 |
| team | direct | PR | 983 | 1,359 | 108,181 | 1,158 | 1,084 | 1,235 | 88,965 | 75,886 | 102,483 | 786 | 725 | 850 | 49,653 | 39,867 | 60,811 | 652 | 596 | 712 | 21,096 | 17,243 | 25,093 | 495 | 446 | 545 | 13,587 | 10,595 | 16,930 | 476 | 425 | 524 | 13,027 | 10,519 | 15,971 | 366 | 321 | 409 | 8,485 | 6,556 | 10,588 |
| team | direct | LTR | 983 | 1,359 | 108,181 | 1,158 | 1,084 | 1,235 | 88,965 | 75,886 | 102,483 | 786 | 725 | 850 | 49,653 | 39,867 | 60,811 | 679 | 625 | 741 | 22,310 | 18,343 | 26,478 | 529 | 479 | 583 | 15,771 | 12,425 | 19,091 | 485 | 434 | 533 | 13,524 | 10,998 | 16,500 | 388 | 342 | 432 | 9,737 | 7,676 | 11,975 |
| team | direct | BUILT | 983 | 1,359 | 108,181 | 1,158 | 1,084 | 1,235 | 88,965 | 75,886 | 102,483 | 786 | 725 | 850 | 49,653 | 39,867 | 60,811 | 469 | 424 | 519 | 14,522 | 11,551 | 17,676 | 183 | 153 | 210 | 5,373 | 3,905 | 6,908 | 347 | 305 | 391 | 9,329 | 7,329 | 11,687 | 150 | 123 | 176 | 4,224 | 3,022 | 5,553 |
| team | mixed | B1 | 983 | 1,359 | 108,181 | 1,139 | 1,067 | 1,217 | 85,477 | 72,922 | 99,694 | 766 | 705 | 830 | 49,717 | 40,269 | 60,291 | 384 | 343 | 428 | 12,279 | 9,661 | 15,397 | 172 | 143 | 199 | 5,127 | 3,763 | 6,697 | 254 | 219 | 291 | 7,808 | 5,755 | 10,123 | 136 | 110 | 162 | 4,040 | 2,873 | 5,383 |
| team | mixed | B2 | 983 | 1,359 | 108,181 | 1,139 | 1,067 | 1,217 | 85,477 | 72,922 | 99,694 | 766 | 705 | 830 | 49,717 | 40,269 | 60,291 | 641 | 588 | 701 | 21,035 | 17,085 | 25,040 | 481 | 432 | 537 | 13,155 | 10,172 | 16,047 | 448 | 401 | 497 | 13,801 | 11,091 | 16,957 | 336 | 294 | 380 | 8,430 | 6,341 | 10,744 |
| team | mixed | B3 | 983 | 1,359 | 108,181 | 1,139 | 1,067 | 1,217 | 85,477 | 72,922 | 99,694 | 766 | 705 | 830 | 49,717 | 40,269 | 60,291 | 651 | 596 | 711 | 20,551 | 16,638 | 24,631 | 499 | 452 | 555 | 12,570 | 9,752 | 15,489 | 459 | 411 | 510 | 13,880 | 11,177 | 16,992 | 355 | 313 | 399 | 8,507 | 6,389 | 10,832 |
| team | mixed | PR | 983 | 1,359 | 108,181 | 1,139 | 1,067 | 1,217 | 85,477 | 72,922 | 99,694 | 766 | 705 | 830 | 49,717 | 40,269 | 60,291 | 646 | 592 | 704 | 21,515 | 17,438 | 25,472 | 486 | 438 | 535 | 13,416 | 10,391 | 16,692 | 457 | 410 | 506 | 14,030 | 11,305 | 17,262 | 355 | 315 | 398 | 9,647 | 7,369 | 12,076 |
| team | mixed | LTR | 983 | 1,359 | 108,181 | 1,139 | 1,067 | 1,217 | 85,477 | 72,922 | 99,694 | 766 | 705 | 830 | 49,717 | 40,269 | 60,291 | 673 | 618 | 733 | 22,572 | 18,247 | 26,821 | 520 | 471 | 572 | 15,341 | 11,999 | 18,752 | 467 | 420 | 517 | 14,411 | 11,684 | 17,769 | 368 | 326 | 412 | 9,599 | 7,482 | 12,170 |
| team | mixed | BUILT | 983 | 1,359 | 108,181 | 1,139 | 1,067 | 1,217 | 85,477 | 72,922 | 99,694 | 766 | 705 | 830 | 49,717 | 40,269 | 60,291 | 450 | 405 | 501 | 14,571 | 11,738 | 17,851 | 172 | 143 | 199 | 5,127 | 3,763 | 6,697 | 319 | 282 | 363 | 10,033 | 7,803 | 12,510 | 136 | 110 | 162 | 4,040 | 2,873 | 5,383 |

### (b) paired differences, right label in the top 3
| target | architecture | a | b | right3_top3_tickets_a_minus_b | lo | hi | hours_a_minus_b | hours_lo | hours_hi |
|---|---|---|---|---|---|---|---|---|---|
| fixtype | direct | B1 | B2 | -116 | -145 | -86.0 | -3,541 | -5,475 | -1,658 |
| fixtype | direct | B1 | B3 | -115 | -143 | -87.0 | -3,076 | -4,832 | -1,265 |
| fixtype | direct | B1 | PR | -113 | -143 | -79.0 | -4,500 | -7,128 | -2,082 |
| fixtype | direct | B1 | LTR | -135 | -166 | -104 | -6,768 | -9,790 | -4,017 |
| fixtype | direct | B1 | BUILT | -59.0 | -79.0 | -42.0 | -1,432 | -2,570 | -613 |
| fixtype | direct | B2 | B3 | 1.000 | -8.000 | 10.0 | 464 | -164 | 1,329 |
| fixtype | direct | B2 | PR | 3.000 | -15.0 | 21.0 | -960 | -2,990 | 760 |
| fixtype | direct | B2 | LTR | -19.0 | -37.0 | -2.975 | -3,227 | -5,564 | -981 |
| fixtype | direct | B2 | BUILT | 57.0 | 31.0 | 84.0 | 2,109 | 131 | 4,069 |
| fixtype | direct | B3 | PR | 2.000 | -16.0 | 20.0 | -1,424 | -3,605 | 438 |
| fixtype | direct | B3 | LTR | -20.0 | -38.0 | -3.000 | -3,692 | -6,061 | -1,358 |
| fixtype | direct | B3 | BUILT | 56.0 | 31.0 | 82.0 | 1,644 | -269 | 3,630 |
| fixtype | direct | LTR | PR | 22.0 | 7.000 | 38.0 | 2,268 | 119 | 4,599 |
| fixtype | direct | BUILT | PR | -54.0 | -84.0 | -24.0 | -3,068 | -5,696 | -673 |
| fixtype | direct | BUILT | LTR | -76.0 | -107 | -47.0 | -5,336 | -8,211 | -2,541 |
| fixtype | mixed | B1 | B2 | -123 | -152 | -92.0 | -3,844 | -5,804 | -1,880 |
| fixtype | mixed | B1 | B3 | -119 | -148 | -90.0 | -3,196 | -5,063 | -1,263 |
| fixtype | mixed | B1 | PR | -119 | -150 | -87.0 | -4,333 | -6,860 | -2,075 |
| fixtype | mixed | B1 | LTR | -143 | -174 | -113 | -6,772 | -9,671 | -3,991 |
| fixtype | mixed | B1 | BUILT | -58.0 | -77.0 | -41.0 | -1,125 | -2,073 | -457 |
| fixtype | mixed | B2 | B3 | 4.000 | -5.000 | 13.0 | 648 | 124 | 1,433 |
| fixtype | mixed | B2 | PR | 4.000 | -15.0 | 24.0 | -489 | -2,527 | 1,260 |
| fixtype | mixed | B2 | LTR | -20.0 | -39.0 | -3.000 | -2,928 | -5,211 | -827 |
| fixtype | mixed | B2 | BUILT | 65.0 | 39.0 | 92.0 | 2,719 | 737 | 4,685 |
| fixtype | mixed | B3 | PR | 0.000 | -19.0 | 19.0 | -1,137 | -3,236 | 825 |
| fixtype | mixed | B3 | LTR | -24.0 | -42.0 | -8.000 | -3,576 | -5,927 | -1,341 |
| fixtype | mixed | B3 | BUILT | 61.0 | 35.0 | 88.0 | 2,071 | 226 | 3,893 |
| fixtype | mixed | LTR | PR | 24.0 | 8.000 | 41.0 | 2,439 | 133 | 4,813 |
| fixtype | mixed | BUILT | PR | -61.0 | -92.0 | -30.0 | -3,208 | -5,711 | -796 |
| fixtype | mixed | BUILT | LTR | -85.0 | -117 | -57.0 | -5,647 | -8,552 | -2,968 |
| team | direct | B1 | B2 | -238 | -277 | -202 | -7,706 | -10,374 | -5,060 |
| team | direct | B1 | B3 | -249 | -288 | -215 | -7,493 | -10,246 | -5,032 |
| team | direct | B1 | PR | -245 | -281 | -211 | -8,285 | -11,110 | -5,554 |
| team | direct | B1 | LTR | -272 | -311 | -237 | -9,498 | -12,577 | -6,757 |
| team | direct | B1 | BUILT | -62.0 | -83.0 | -43.0 | -1,711 | -3,418 | -110 |
| team | direct | B2 | B3 | -11.0 | -21.0 | -1.000 | 212 | -578 | 1,120 |
| team | direct | B2 | PR | -7.000 | -26.0 | 14.0 | -579 | -2,677 | 1,235 |
| team | direct | B2 | LTR | -34.0 | -53.0 | -17.0 | -1,793 | -3,629 | -185 |
| team | direct | B2 | BUILT | 176 | 144 | 214 | 5,995 | 3,509 | 8,997 |
| team | direct | B3 | PR | 4.000 | -13.0 | 22.0 | -791 | -2,874 | 955 |
| team | direct | B3 | LTR | -23.0 | -40.0 | -7.000 | -2,005 | -4,014 | -357 |
| team | direct | B3 | BUILT | 187 | 156 | 223 | 5,783 | 3,495 | 8,610 |
| team | direct | LTR | PR | 27.0 | 16.0 | 40.0 | 1,214 | 446 | 2,251 |
| team | direct | BUILT | PR | -183 | -216 | -152 | -6,574 | -9,526 | -3,861 |
| team | direct | BUILT | LTR | -210 | -245 | -178 | -7,788 | -11,061 | -5,015 |
| team | mixed | B1 | B2 | -257 | -297 | -222 | -8,757 | -11,680 | -6,110 |
| team | mixed | B1 | B3 | -267 | -308 | -232 | -8,273 | -11,079 | -5,747 |
| team | mixed | B1 | PR | -262 | -299 | -227 | -9,236 | -12,356 | -6,451 |
| team | mixed | B1 | LTR | -289 | -328 | -253 | -10,294 | -13,612 | -7,440 |
| team | mixed | B1 | BUILT | -66.0 | -86.0 | -47.0 | -2,293 | -3,944 | -748 |
| team | mixed | B2 | B3 | -10.0 | -19.0 | -2.000 | 484 | -83.8 | 1,314 |
| team | mixed | B2 | PR | -5.000 | -24.0 | 15.0 | -479 | -2,613 | 1,293 |
| team | mixed | B2 | LTR | -32.0 | -50.0 | -15.0 | -1,537 | -3,484 | -12.2 |
| team | mixed | B2 | BUILT | 191 | 160 | 228 | 6,464 | 4,011 | 9,358 |
| team | mixed | B3 | PR | 5.000 | -12.0 | 23.0 | -963 | -3,074 | 802 |
| team | mixed | B3 | LTR | -22.0 | -38.0 | -7.000 | -2,021 | -4,008 | -494 |
| team | mixed | B3 | BUILT | 201 | 170 | 238 | 5,980 | 3,608 | 8,910 |
| team | mixed | LTR | PR | 27.0 | 16.0 | 39.0 | 1,057 | 417 | 1,996 |
| team | mixed | BUILT | PR | -196 | -230 | -164 | -6,944 | -10,239 | -4,153 |
| team | mixed | BUILT | LTR | -223 | -259 | -191 | -8,001 | -11,446 | -5,179 |

### (c) fleet lists at 1% and 5%
| target | setup | architecture | budget_pct | algorithm | caught_with_a_known_label | tickets_caught | tickets_caught_lo | tickets_caught_hi | hours_caught | hours_caught_lo | hours_caught_hi | median_days_of_warning | scorable_tickets_whole_fleet | right_fix_tickets | right_fix_tickets_lo | right_fix_tickets_hi | right_fix_hours | right_fix_hours_lo | right_fix_hours_hi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixtype | direct@1 | direct | 1 | B1 | 193 | 210 | 177 | 244 | 4,296 | 2,568 | 6,489 | 3.000 | 1,127 | 91 | 72.0 | 113 | 1,650 | 1,037 | 2,330 |
| fixtype | direct@1 | direct | 1 | B2 | 193 | 210 | 177 | 244 | 4,296 | 2,568 | 6,489 | 3.000 | 1,127 | 130 | 106 | 157 | 1,789 | 1,167 | 2,486 |
| fixtype | direct@1 | direct | 1 | B3 | 193 | 210 | 177 | 244 | 4,296 | 2,568 | 6,489 | 3.000 | 1,127 | 130 | 106 | 158 | 1,745 | 1,149 | 2,432 |
| fixtype | direct@1 | direct | 1 | PR | 193 | 210 | 177 | 244 | 4,296 | 2,568 | 6,489 | 3.000 | 1,127 | 137 | 112 | 165 | 1,721 | 1,114 | 2,390 |
| fixtype | direct@1 | direct | 1 | LTR | 193 | 210 | 177 | 244 | 4,296 | 2,568 | 6,489 | 3.000 | 1,127 | 137 | 111 | 166 | 1,750 | 1,151 | 2,438 |
| fixtype | direct@1 | direct | 1 | BUILT | 193 | 210 | 177 | 244 | 4,296 | 2,568 | 6,489 | 3.000 | 1,127 | 111 | 88.0 | 136 | 1,694 | 1,085 | 2,361 |
| fixtype | direct@5 | direct | 5 | B1 | 288 | 338 | 297 | 380 | 11,568 | 7,947 | 16,072 | 3.000 | 1,127 | 130 | 109 | 156 | 3,187 | 2,133 | 4,401 |
| fixtype | direct@5 | direct | 5 | B2 | 288 | 338 | 297 | 380 | 11,568 | 7,947 | 16,072 | 3.000 | 1,127 | 175 | 147 | 205 | 3,079 | 2,086 | 4,157 |
| fixtype | direct@5 | direct | 5 | B3 | 288 | 338 | 297 | 380 | 11,568 | 7,947 | 16,072 | 3.000 | 1,127 | 174 | 146 | 204 | 3,032 | 2,054 | 4,110 |
| fixtype | direct@5 | direct | 5 | PR | 288 | 338 | 297 | 380 | 11,568 | 7,947 | 16,072 | 3.000 | 1,127 | 178 | 149 | 207 | 2,728 | 1,885 | 3,721 |
| fixtype | direct@5 | direct | 5 | LTR | 288 | 338 | 297 | 380 | 11,568 | 7,947 | 16,072 | 3.000 | 1,127 | 185 | 156 | 217 | 3,154 | 2,126 | 4,269 |
| fixtype | direct@5 | direct | 5 | BUILT | 288 | 338 | 297 | 380 | 11,568 | 7,947 | 16,072 | 3.000 | 1,127 | 155 | 130 | 183 | 3,332 | 2,277 | 4,555 |
| fixtype | mixed@1 | mixed | 1 | B1 | 168 | 188 | 156 | 220 | 5,986 | 3,750 | 8,596 | 3.000 | 1,127 | 84 | 64.0 | 104 | 1,617 | 1,019 | 2,272 |
| fixtype | mixed@1 | mixed | 1 | B2 | 168 | 188 | 156 | 220 | 5,986 | 3,750 | 8,596 | 3.000 | 1,127 | 116 | 93.0 | 141 | 1,705 | 1,125 | 2,367 |
| fixtype | mixed@1 | mixed | 1 | B3 | 168 | 188 | 156 | 220 | 5,986 | 3,750 | 8,596 | 3.000 | 1,127 | 117 | 93.0 | 143 | 1,707 | 1,128 | 2,369 |
| fixtype | mixed@1 | mixed | 1 | PR | 168 | 188 | 156 | 220 | 5,986 | 3,750 | 8,596 | 3.000 | 1,127 | 119 | 95.0 | 146 | 1,640 | 1,036 | 2,283 |
| fixtype | mixed@1 | mixed | 1 | LTR | 168 | 188 | 156 | 220 | 5,986 | 3,750 | 8,596 | 3.000 | 1,127 | 121 | 97.0 | 149 | 2,097 | 1,213 | 3,152 |
| fixtype | mixed@1 | mixed | 1 | BUILT | 168 | 188 | 156 | 220 | 5,986 | 3,750 | 8,596 | 3.000 | 1,127 | 96 | 74.0 | 119 | 1,614 | 1,013 | 2,278 |
| fixtype | mixed@5 | mixed | 5 | B1 | 251 | 309 | 270 | 349 | 10,337 | 7,060 | 14,365 | 3.000 | 1,127 | 108 | 86.0 | 130 | 2,800 | 1,736 | 4,043 |
| fixtype | mixed@5 | mixed | 5 | B2 | 251 | 309 | 270 | 349 | 10,337 | 7,060 | 14,365 | 3.000 | 1,127 | 154 | 128 | 182 | 2,678 | 1,681 | 3,911 |
| fixtype | mixed@5 | mixed | 5 | B3 | 251 | 309 | 270 | 349 | 10,337 | 7,060 | 14,365 | 3.000 | 1,127 | 156 | 129 | 184 | 2,680 | 1,684 | 3,921 |
| fixtype | mixed@5 | mixed | 5 | PR | 251 | 309 | 270 | 349 | 10,337 | 7,060 | 14,365 | 3.000 | 1,127 | 164 | 137 | 195 | 2,639 | 1,653 | 3,880 |
| fixtype | mixed@5 | mixed | 5 | LTR | 251 | 309 | 270 | 349 | 10,337 | 7,060 | 14,365 | 3.000 | 1,127 | 166 | 137 | 196 | 3,436 | 1,962 | 5,024 |
| fixtype | mixed@5 | mixed | 5 | BUILT | 251 | 309 | 270 | 349 | 10,337 | 7,060 | 14,365 | 3.000 | 1,127 | 128 | 104 | 153 | 2,927 | 1,869 | 4,198 |
| team | direct@1 | direct | 1 | B1 | 203 | 210 | 177 | 244 | 4,296 | 2,568 | 6,489 | 3.000 | 1,127 | 144 | 119 | 173 | 2,561 | 1,631 | 3,576 |
| team | direct@1 | direct | 1 | B2 | 203 | 210 | 177 | 244 | 4,296 | 2,568 | 6,489 | 3.000 | 1,127 | 192 | 160 | 224 | 2,701 | 1,746 | 3,759 |
| team | direct@1 | direct | 1 | B3 | 203 | 210 | 177 | 244 | 4,296 | 2,568 | 6,489 | 3.000 | 1,127 | 198 | 166 | 231 | 2,706 | 1,749 | 3,765 |
| team | direct@1 | direct | 1 | PR | 203 | 210 | 177 | 244 | 4,296 | 2,568 | 6,489 | 3.000 | 1,127 | 199 | 167 | 232 | 2,724 | 1,765 | 3,794 |
| team | direct@1 | direct | 1 | LTR | 203 | 210 | 177 | 244 | 4,296 | 2,568 | 6,489 | 3.000 | 1,127 | 200 | 167 | 233 | 2,722 | 1,766 | 3,794 |
| team | direct@1 | direct | 1 | BUILT | 203 | 210 | 177 | 244 | 4,296 | 2,568 | 6,489 | 3.000 | 1,127 | 152 | 125 | 182 | 2,664 | 1,711 | 3,710 |
| team | direct@5 | direct | 5 | B1 | 318 | 338 | 297 | 380 | 11,568 | 7,947 | 16,072 | 3.000 | 1,127 | 189 | 160 | 219 | 4,224 | 2,983 | 5,712 |
| team | direct@5 | direct | 5 | B2 | 318 | 338 | 297 | 380 | 11,568 | 7,947 | 16,072 | 3.000 | 1,127 | 277 | 239 | 315 | 5,326 | 3,930 | 6,909 |
| team | direct@5 | direct | 5 | B3 | 318 | 338 | 297 | 380 | 11,568 | 7,947 | 16,072 | 3.000 | 1,127 | 289 | 252 | 327 | 5,412 | 4,003 | 7,012 |
| team | direct@5 | direct | 5 | PR | 318 | 338 | 297 | 380 | 11,568 | 7,947 | 16,072 | 3.000 | 1,127 | 285 | 248 | 323 | 4,898 | 3,514 | 6,394 |
| team | direct@5 | direct | 5 | LTR | 318 | 338 | 297 | 380 | 11,568 | 7,947 | 16,072 | 3.000 | 1,127 | 290 | 253 | 329 | 5,208 | 3,818 | 6,762 |
| team | direct@5 | direct | 5 | BUILT | 318 | 338 | 297 | 380 | 11,568 | 7,947 | 16,072 | 3.000 | 1,127 | 214 | 183 | 245 | 4,901 | 3,537 | 6,382 |
| team | mixed@1 | mixed | 1 | B1 | 178 | 188 | 156 | 220 | 5,986 | 3,750 | 8,596 | 3.000 | 1,127 | 125 | 101 | 152 | 2,566 | 1,533 | 3,898 |
| team | mixed@1 | mixed | 1 | B2 | 178 | 188 | 156 | 220 | 5,986 | 3,750 | 8,596 | 3.000 | 1,127 | 168 | 138 | 199 | 3,067 | 1,968 | 4,462 |
| team | mixed@1 | mixed | 1 | B3 | 178 | 188 | 156 | 220 | 5,986 | 3,750 | 8,596 | 3.000 | 1,127 | 176 | 145 | 208 | 3,151 | 2,036 | 4,560 |
| team | mixed@1 | mixed | 1 | PR | 178 | 188 | 156 | 220 | 5,986 | 3,750 | 8,596 | 3.000 | 1,127 | 174 | 144 | 205 | 3,150 | 2,035 | 4,559 |
| team | mixed@1 | mixed | 1 | LTR | 178 | 188 | 156 | 220 | 5,986 | 3,750 | 8,596 | 3.000 | 1,127 | 176 | 145 | 208 | 3,151 | 2,036 | 4,560 |
| team | mixed@1 | mixed | 1 | BUILT | 178 | 188 | 156 | 220 | 5,986 | 3,750 | 8,596 | 3.000 | 1,127 | 136 | 110 | 164 | 2,783 | 1,710 | 4,099 |
| team | mixed@5 | mixed | 5 | B1 | 290 | 309 | 270 | 349 | 10,337 | 7,060 | 14,365 | 3.000 | 1,127 | 162 | 135 | 190 | 4,345 | 2,683 | 6,230 |
| team | mixed@5 | mixed | 5 | B2 | 290 | 309 | 270 | 349 | 10,337 | 7,060 | 14,365 | 3.000 | 1,127 | 255 | 218 | 292 | 5,398 | 3,724 | 7,457 |
| team | mixed@5 | mixed | 5 | B3 | 290 | 309 | 270 | 349 | 10,337 | 7,060 | 14,365 | 3.000 | 1,127 | 268 | 231 | 304 | 5,485 | 3,760 | 7,523 |
| team | mixed@5 | mixed | 5 | PR | 290 | 309 | 270 | 349 | 10,337 | 7,060 | 14,365 | 3.000 | 1,127 | 267 | 230 | 305 | 5,262 | 3,565 | 7,208 |
| team | mixed@5 | mixed | 5 | LTR | 290 | 309 | 270 | 349 | 10,337 | 7,060 | 14,365 | 3.000 | 1,127 | 269 | 232 | 306 | 5,263 | 3,565 | 7,208 |
| team | mixed@5 | mixed | 5 | BUILT | 290 | 309 | 270 | 349 | 10,337 | 7,060 | 14,365 | 3.000 | 1,127 | 181 | 152 | 211 | 4,842 | 3,165 | 6,792 |

## Part 3a: classifiers, direct

### Every setting: training-week selection score and validation (not used for choosing)
| algorithm | setting_index | setting | chosen_by_training_weeks | validation_top3_tickets | validation_top3_hours | validation_top1_tickets | validation_alerts_1pct_tickets | validation_alerts_5pct_tickets | validation_roc_auc_mean | note | cv_fold1 | cv_fold2 | cv_fold3 | cv_fold4 | cv_fold5 | cv_top3_tickets | cv_top1_tickets | cv_roc_auc_mean | final_fit_seconds | cv_fit_seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LR | 0 | {'C': 0.001, 'penalty': 'enet0.2', 'class_weight': 'balanced'} | 1 | 1,166 | 87,895 | 742 | 231 | 399 | 0.864 | validation not used for choosing | 479 | 798 | 550 | 568 | 578 | 2,973 | 1,911 | 0.856 | 3,539 | 13,833 |
| LR | 1 | {'C': 10, 'penalty': 'enet0.5', 'class_weight': 'balanced'} | 0 | 1,171 | 89,493 | 706 | 230 | 357 | 0.842 | validation not used for choosing | 467 | 800 | 550 | 572 | 565 | 2,954 | 1,858 | 0.823 | 3,823 | 15,819 |
| LR | 2 | {'C': 0.1, 'penalty': 'l2', 'class_weight': 'none'} | 0 | 1,096 | 59,896 | 703 | 244 | 362 | 0.851 | validation not used for choosing | 481 | 664 | 542 | 572 | 567 | 2,826 | 1,757 | 0.775 | 2,753 | 11,039 |
| LR | 3 | {'C': 0.01, 'penalty': 'enet0.5', 'class_weight': 'balanced'} | 0 | 1,170 | 90,300 | 726 | 234 | 369 | 0.849 | validation not used for choosing | 466 | 801 | 543 | 574 | 565 | 2,949 | 1,887 | 0.836 | 4,300 | 17,148 |
| LR | 4 | {'C': 10, 'penalty': 'enet0.2', 'class_weight': 'balanced'} | 0 | 1,171 | 89,493 | 706 | 230 | 357 | 0.842 | validation not used for choosing | 467 | 800 | 550 | 572 | 565 | 2,954 | 1,858 | 0.823 | 3,787 | 15,666 |
| LR | 5 | {'C': 10, 'penalty': 'l2', 'class_weight': 'balanced'} | 0 | 1,171 | 89,493 | 706 | 230 | 357 | 0.842 | validation not used for choosing | 467 | 800 | 550 | 572 | 565 | 2,954 | 1,857 | 0.823 | 2,461 | 10,162 |
| LR | 6 | {'C': 10, 'penalty': 'enet0.2', 'class_weight': 'none'} | 0 | 1,095 | 59,895 | 706 | 245 | 377 | 0.851 | validation not used for choosing | 478 | 663 | 542 | 571 | 569 | 2,823 | 1,757 | 0.775 | 4,234 | 16,987 |
| LR | 7 | {'C': 0.01, 'penalty': 'enet0.5', 'class_weight': 'none'} | 0 | 1,086 | 62,524 | 710 | 250 | 405 | 0.849 | validation not used for choosing | 473 | 788 | 519 | 561 | 552 | 2,893 | 1,665 | 0.744 | 4,445 | 16,721 |
| RF | 0 | {'n_estimators': 600, 'max_depth': 16, 'min_samples_leaf': 50, 'max_features': 'sqrt', 'class_weight': 'balanced_subsample'} | 0 | 1,145 | 88,151 | 782 | 237 | 411 | 0.871 | validation not used for choosing | 493 | 751 | 548 | 549 | 571 | 2,912 | 1,904 | 0.867 | 170 | 626 |
| RF | 1 | {'n_estimators': 300, 'max_depth': 8, 'min_samples_leaf': 20, 'max_features': 0.3, 'class_weight': 'balanced_subsample'} | 0 | 1,155 | 88,930 | 749 | 237 | 376 | 0.865 | validation not used for choosing | 490 | 776 | 548 | 555 | 573 | 2,942 | 1,876 | 0.860 | 506 | 1,911 |
| RF | 2 | {'n_estimators': 600, 'max_depth': 16, 'min_samples_leaf': 5, 'max_features': 0.1, 'class_weight': None} | 0 | 1,138 | 87,688 | 771 | 264 | 444 | 0.862 | validation not used for choosing | 493 | 641 | 538 | 551 | 568 | 2,791 | 1,824 | 0.842 | 726 | 2,778 |
| RF | 3 | {'n_estimators': 300, 'max_depth': 8, 'min_samples_leaf': 5, 'max_features': 0.1, 'class_weight': 'balanced_subsample'} | 1 | 1,156 | 88,676 | 778 | 233 | 374 | 0.862 | validation not used for choosing | 492 | 812 | 551 | 557 | 580 | 2,992 | 1,892 | 0.862 | 198 | 734 |
| RF | 4 | {'n_estimators': 300, 'max_depth': 16, 'min_samples_leaf': 20, 'max_features': 'sqrt', 'class_weight': 'balanced_subsample'} | 0 | 1,149 | 88,705 | 785 | 211 | 395 | 0.866 | validation not used for choosing | 494 | 776 | 552 | 548 | 572 | 2,942 | 1,899 | 0.863 | 101 | 370 |
| RF | 5 | {'n_estimators': 600, 'max_depth': None, 'min_samples_leaf': 20, 'max_features': 0.3, 'class_weight': 'balanced_subsample'} | 0 | 1,146 | 85,554 | 775 | 245 | 419 | 0.861 | validation not used for choosing | 496 | 764 | 552 | 543 | 564 | 2,919 | 1,820 | 0.851 | 1,322 | 4,820 |
| RF | 6 | {'n_estimators': 600, 'max_depth': None, 'min_samples_leaf': 50, 'max_features': 0.3, 'class_weight': None} | 0 | 1,146 | 86,830 | 788 | 256 | 446 | 0.863 | validation not used for choosing | 482 | 659 | 547 | 548 | 563 | 2,799 | 1,787 | 0.848 | 2,481 | 9,021 |
| RF | 7 | {'n_estimators': 300, 'max_depth': 8, 'min_samples_leaf': 20, 'max_features': 'sqrt', 'class_weight': None} | 0 | 1,165 | 91,532 | 785 | 260 | 432 | 0.870 | validation not used for choosing | 481 | 612 | 558 | 549 | 569 | 2,769 | 1,800 | 0.852 | 95.9 | 366 |
| XGB | 0 | {'learning_rate': 0.03, 'max_depth': 5, 'min_child_weight': 10, 'subsample': 0.7, 'colsample_bytree': 0.8, 'reg_lambda': 1} | 0 | 1,125 | 82,598 | 760 | 179 | 331 | 0.860 | validation not used for choosing | 491 | 789 | 523 | 520 | 568 | 2,891 | 1,785 | 0.819 | 364 | 1,487 |
| XGB | 1 | {'learning_rate': 0.1, 'max_depth': 7, 'min_child_weight': 1, 'subsample': 0.9, 'colsample_bytree': 0.5, 'reg_lambda': 1} | 0 | 1,089 | 83,562 | 753 | 239 | 390 | 0.845 | validation not used for choosing | 489 | 807 | 494 | 549 | 543 | 2,882 | 1,701 | 0.786 | 268 | 1,013 |
| XGB | 2 | {'learning_rate': 0.03, 'max_depth': 3, 'min_child_weight': 1, 'subsample': 0.7, 'colsample_bytree': 0.8, 'reg_lambda': 1} | 0 | 1,137 | 82,216 | 761 | 241 | 390 | 0.864 | validation not used for choosing | 480 | 801 | 530 | 556 | 571 | 2,938 | 1,827 | 0.846 | 335 | 1,146 |
| XGB | 3 | {'learning_rate': 0.1, 'max_depth': 3, 'min_child_weight': 1, 'subsample': 0.9, 'colsample_bytree': 0.8, 'reg_lambda': 10} | 1 | 1,137 | 84,540 | 757 | 259 | 404 | 0.863 | validation not used for choosing | 481 | 824 | 534 | 557 | 576 | 2,972 | 1,843 | 0.850 | 225 | 997 |
| XGB | 4 | {'learning_rate': 0.1, 'max_depth': 5, 'min_child_weight': 1, 'subsample': 0.9, 'colsample_bytree': 0.5, 'reg_lambda': 1} | 0 | 1,128 | 83,936 | 718 | 155 | 375 | 0.856 | validation not used for choosing | 482 | 770 | 513 | 547 | 550 | 2,862 | 1,694 | 0.829 | 245 | 1,022 |
| XGB | 5 | {'learning_rate': 0.1, 'max_depth': 7, 'min_child_weight': 1, 'subsample': 0.7, 'colsample_bytree': 0.5, 'reg_lambda': 10} | 0 | 1,131 | 82,721 | 747 | 234 | 408 | 0.850 | validation not used for choosing | 470 | 680 | 493 | 527 | 565 | 2,735 | 1,669 | 0.804 | 276 | 1,058 |
| XGB | 6 | {'learning_rate': 0.03, 'max_depth': 5, 'min_child_weight': 1, 'subsample': 0.7, 'colsample_bytree': 0.5, 'reg_lambda': 1} | 0 | 1,126 | 79,107 | 782 | 206 | 400 | 0.860 | validation not used for choosing | 484 | 813 | 527 | 555 | 575 | 2,954 | 1,803 | 0.835 | 332 | 1,208 |
| XGB | 7 | {'learning_rate': 0.1, 'max_depth': 5, 'min_child_weight': 10, 'subsample': 0.9, 'colsample_bytree': 0.8, 'reg_lambda': 1} | 0 | 1,125 | 82,700 | 762 | 245 | 401 | 0.854 | validation not used for choosing | 494 | 805 | 552 | 550 | 558 | 2,959 | 1,755 | 0.823 | 253 | 1,020 |
| LGBM | 0 | {'num_leaves': 31, 'learning_rate': 0.1, 'min_child_samples': 100, 'colsample_bytree': 0.5, 'reg_lambda': 10} | 0 | 1,087 | 79,535 | 709 | 125 | 226 | 0.778 | validation not used for choosing | 437 | 603 | 521 | 539 | 543 | 2,643 | 1,586 | 0.725 | 120 | 461 |
| LGBM | 1 | {'num_leaves': 15, 'learning_rate': 0.03, 'min_child_samples': 100, 'colsample_bytree': 0.5, 'reg_lambda': 0} | 1 | 1,128 | 84,597 | 696 | 43.0 | 298 | 0.787 | validation not used for choosing | 480 | 814 | 536 | 540 | 555 | 2,925 | 1,861 | 0.743 | 106 | 398 |
| LGBM | 2 | {'num_leaves': 31, 'learning_rate': 0.1, 'min_child_samples': 20, 'colsample_bytree': 0.8, 'reg_lambda': 0} | 0 | 1,003 | 52,944 | 721 | 165 | 339 | 0.614 | validation not used for choosing | 406 | 742 | 527 | 563 | 501 | 2,739 | 1,701 | 0.640 | 92.2 | 331 |
| LGBM | 3 | {'num_leaves': 31, 'learning_rate': 0.1, 'min_child_samples': 100, 'colsample_bytree': 0.8, 'reg_lambda': 0} | 0 | 1,035 | 55,809 | 676 | 162 | 304 | 0.648 | validation not used for choosing | 454 | 724 | 520 | 531 | 456 | 2,685 | 1,669 | 0.598 | 85.8 | 379 |
| LGBM | 4 | {'num_leaves': 63, 'learning_rate': 0.03, 'min_child_samples': 20, 'colsample_bytree': 0.5, 'reg_lambda': 0} | 0 | 1,013 | 61,073 | 646 | 90.0 | 353 | 0.687 | validation not used for choosing | 449 | 748 | 479 | 532 | 501 | 2,709 | 1,679 | 0.619 | 144 | 575 |
| LGBM | 5 | {'num_leaves': 63, 'learning_rate': 0.03, 'min_child_samples': 100, 'colsample_bytree': 0.5, 'reg_lambda': 10} | 0 | 1,115 | 78,075 | 714 | 16.0 | 152 | 0.797 | validation not used for choosing | 476 | 813 | 503 | 540 | 558 | 2,890 | 1,660 | 0.781 | 112 | 529 |
| LGBM | 6 | {'num_leaves': 63, 'learning_rate': 0.03, 'min_child_samples': 20, 'colsample_bytree': 0.8, 'reg_lambda': 0} | 0 | 1,060 | 78,069 | 567 | 68.0 | 86.0 | 0.668 | validation not used for choosing | 470 | 762 | 521 | 493 | 511 | 2,757 | 1,727 | 0.606 | 144 | 589 |
| LGBM | 7 | {'num_leaves': 63, 'learning_rate': 0.1, 'min_child_samples': 20, 'colsample_bytree': 0.5, 'reg_lambda': 0} | 0 | 1,026 | 59,666 | 670 | 92.0 | 276 | 0.597 | validation not used for choosing | 423 | 611 | 510 | 516 | 523 | 2,583 | 1,636 | 0.559 | 121 | 484 |
| MLP | 0 | {'hidden': [256, 128], 'alpha': 0.0001, 'learning_rate': 0.0003} | 0 | 1,072 | 81,220 | 632 | 238 | 353 | 0.809 | validation not used for choosing | 475 | 646 | 537 | 552 | 541 | 2,751 | 1,740 | 0.794 | 584 | 2,294 |
| MLP | 1 | {'hidden': [128, 64], 'alpha': 0.0001, 'learning_rate': 0.001} | 0 | 1,118 | 86,826 | 686 | 230 | 388 | 0.833 | validation not used for choosing | 460 | 761 | 551 | 558 | 545 | 2,875 | 1,704 | 0.825 | 450 | 1,639 |
| MLP | 2 | {'hidden': [128, 64], 'alpha': 0.001, 'learning_rate': 0.001} | 0 | 1,102 | 83,276 | 699 | 210 | 390 | 0.821 | validation not used for choosing | 485 | 802 | 526 | 543 | 527 | 2,883 | 1,656 | 0.828 | 442 | 1,452 |
| MLP | 3 | {'hidden': [128, 64], 'alpha': 0.01, 'learning_rate': 0.001} | 1 | 1,074 | 76,917 | 661 | 210 | 370 | 0.829 | validation not used for choosing | 473 | 830 | 555 | 577 | 549 | 2,984 | 1,765 | 0.831 | 347 | 1,244 |
| MLP | 4 | {'hidden': [128], 'alpha': 0.001, 'learning_rate': 0.001} | 0 | 1,103 | 78,099 | 677 | 199 | 375 | 0.812 | validation not used for choosing | 476 | 787 | 556 | 538 | 562 | 2,919 | 1,755 | 0.781 | 431 | 1,458 |
| MLP | 5 | {'hidden': [256, 128], 'alpha': 0.01, 'learning_rate': 0.001} | 0 | 1,109 | 85,869 | 663 | 181 | 350 | 0.830 | validation not used for choosing | 465 | 714 | 551 | 547 | 559 | 2,836 | 1,833 | 0.822 | 518 | 1,930 |
| MLP | 6 | {'hidden': [256, 128], 'alpha': 0.001, 'learning_rate': 0.001} | 0 | 1,123 | 76,147 | 667 | 249 | 407 | 0.833 | validation not used for choosing | 449 | 622 | 548 | 513 | 565 | 2,697 | 1,686 | 0.788 | 580 | 2,401 |
| MLP | 7 | {'hidden': [128], 'alpha': 0.01, 'learning_rate': 0.001} | 0 | 1,104 | 81,413 | 689 | 195 | 369 | 0.817 | validation not used for choosing | 455 | 762 | 552 | 558 | 565 | 2,892 | 1,801 | 0.790 | 372 | 1,473 |
| SEQ | 0 | {'hidden': 32, 'dropout': 0.1, 'lr': 0.001, 'loss': 'balanced'} | 0 | 1,163 | 88,916 | 772 | 264 | 422 | 0.868 | validation not used for choosing | 496 | 819 | 546 | 552 | 576 | 2,989 | 1,887 | 0.864 | 429 | 1,720 |
| SEQ | 1 | {'hidden': 32, 'dropout': 0.3, 'lr': 0.0003, 'loss': 'frame'} | 0 | 1,153 | 86,899 | 772 | 258 | 419 | 0.870 | validation not used for choosing | 495 | 825 | 545 | 551 | 572 | 2,988 | 1,902 | 0.867 | 803 | 3,226 |
| SEQ | 2 | {'hidden': 64, 'dropout': 0.1, 'lr': 0.001, 'loss': 'frame'} | 0 | 1,165 | 88,393 | 784 | 247 | 410 | 0.870 | validation not used for choosing | 488 | 806 | 550 | 551 | 571 | 2,966 | 1,826 | 0.865 | 1,177 | 4,810 |
| SEQ | 3 | {'hidden': 64, 'dropout': 0.1, 'lr': 0.001, 'loss': 'balanced'} | 0 | 1,156 | 84,850 | 770 | 250 | 418 | 0.869 | validation not used for choosing | 488 | 796 | 550 | 552 | 579 | 2,965 | 1,853 | 0.864 | 477 | 2,027 |
| SEQ | 4 | {'hidden': 64, 'dropout': 0.3, 'lr': 0.001, 'loss': 'balanced'} | 0 | 1,171 | 88,429 | 769 | 254 | 413 | 0.869 | validation not used for choosing | 494 | 796 | 548 | 554 | 577 | 2,969 | 1,862 | 0.864 | 708 | 2,328 |
| SEQ | 5 | {'hidden': 32, 'dropout': 0.3, 'lr': 0.001, 'loss': 'frame'} | 1 | 1,157 | 87,269 | 783 | 266 | 432 | 0.868 | validation not used for choosing | 497 | 824 | 546 | 553 | 572 | 2,992 | 1,906 | 0.868 | 816 | 3,068 |
| SEQ | 6 | {'hidden': 32, 'dropout': 0.1, 'lr': 0.0003, 'loss': 'frame'} | 0 | 1,148 | 82,607 | 777 | 243 | 425 | 0.870 | validation not used for choosing | 498 | 821 | 550 | 550 | 571 | 2,990 | 1,872 | 0.867 | 747 | 3,250 |
| SEQ | 7 | {'hidden': 64, 'dropout': 0.3, 'lr': 0.0003, 'loss': 'frame'} | 0 | 1,156 | 84,814 | 790 | 249 | 434 | 0.870 | validation not used for choosing | 491 | 813 | 552 | 550 | 573 | 2,979 | 1,904 | 0.866 | 1,122 | 4,869 |

### Main table (chosen settings, with the built choice)
| algorithm | chosen_setting | named top 3 (tickets) | top3 hours | named top 1 (tickets) | top1 hours | alerts 1% tickets | alerts 1% hours | alerts 1% days of warning | alerts 5% tickets | alerts 5% hours | alerts 5% days of warning | ROC-AUC | avg precision | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Logistic regression (saga) | {'C': 0.001, 'penalty': 'enet0.2', 'class_weight': 'balanced'} | 1,166 [1,091, 1,244] | 87,895 | 742 [683, 803] | 47,421 | 231 [198, 266] | 5,730 | 3.858 | 399 [358, 446] | 12,840 | 3.955 | 0.864 | 0.005 | 3,539 |
| Random forest | {'n_estimators': 300, 'max_depth': 8, 'min_samples_leaf': 5, 'max_features': 0.1, 'class_weight': 'balanced_subsample'} | 1,156 [1,083, 1,232] | 88,676 | 778 [718, 840] | 48,597 | 233 [198, 271] | 3,743 | 3.839 | 374 [331, 419] | 9,072 | 3.948 | 0.862 | 0.003 | 198 |
| XGBoost (early stopping) | {'learning_rate': 0.1, 'max_depth': 3, 'min_child_weight': 1, 'subsample': 0.9, 'colsample_bytree': 0.8, 'reg_lambda': 10} | 1,137 [1,064, 1,216] | 84,540 | 757 [700, 818] | 44,333 | 259 [222, 297] | 5,513 | 3.798 | 404 [359, 451] | 11,779 | 3.858 | 0.863 | 0.006 | 225 |
| LightGBM | {'num_leaves': 15, 'learning_rate': 0.03, 'min_child_samples': 100, 'colsample_bytree': 0.5, 'reg_lambda': 0} | 1,128 [1,057, 1,203] | 84,597 | 696 [642, 753] | 37,325 | 43.0 [29.0, 60.0] | 1,655 | 3.785 | 298 [259, 340] | 10,322 | 3.874 | 0.787 | 0.001 | 106 |
| Multilayer perceptron | {'hidden': [128, 64], 'alpha': 0.01, 'learning_rate': 0.001} | 1,074 [1,003, 1,154] | 76,917 | 661 [609, 720] | 38,127 | 210 [175, 243] | 4,990 | 3.874 | 370 [328, 417] | 13,126 | 3.902 | 0.829 | 0.005 | 347 |
| Event-sequence network stacked into A4 | {'hidden': 32, 'dropout': 0.3, 'lr': 0.001, 'loss': 'frame'} | 1,157 [1,084, 1,234] | 87,269 | 783 [723, 845] | 49,196 | 266 [227, 307] | 4,888 | 3.804 | 432 [384, 481] | 14,492 | 3.898 | 0.868 | 0.005 | 816 |
| built choice: direct_v1_A4 | built choice | 1,158 [1,084, 1,235] | 88,965 | 786 [725, 850] | 49,653 | 240 [203, 280] | 4,240 | 3.804 | 423 [377, 473] | 13,318 | 3.926 | 0.868 | 0.006 |  |

### Right fix and right team (built knowledge graph), tickets and hours
| algorithm | fixtype_named3_right3_tickets | fixtype_named3_right1_tickets | fixtype_named1_right3_tickets | team_named3_right3_tickets | team_named3_right1_tickets | team_named1_right3_tickets | fixtype_named3_right3_hours | team_named3_right3_hours |
|---|---|---|---|---|---|---|---|---|
| Logistic regression (saga) | 325 | 162 | 207 | 466 | 184 | 311 | 8,174 | 14,294 |
| Random forest | 319 | 163 | 219 | 456 | 180 | 336 | 7,995 | 14,347 |
| XGBoost (early stopping) | 312 | 155 | 204 | 449 | 177 | 305 | 8,336 | 13,939 |
| LightGBM | 315 | 157 | 226 | 446 | 181 | 325 | 7,744 | 13,432 |
| Multilayer perceptron | 308 | 147 | 222 | 443 | 171 | 323 | 7,962 | 14,471 |
| Event-sequence network stacked into A4 | 328 | 167 | 231 | 462 | 178 | 338 | 8,245 | 13,604 |
| built choice: direct_v1_A4 | 331 | 167 | 236 | 469 | 183 | 347 | 8,241 | 14,522 |

### Paired differences against the built choice: naming
| contrast | issue | group | measure | a_minus_b | lo | hi | scope | algorithm |
|---|---|---|---|---|---|---|---|---|
| Logistic regression (saga) minus built choice: direct_v1_A4 | TOTAL | top3 | tickets | 8.000 | -11.0 | 27.0 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | TOTAL | top3 | hours | -1,070 | -6,665 | 4,478 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | tickets | -3.000 | -7.025 | 1.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | hours | 15.6 | -4.143 | 51.7 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Freezing / hanging | top3 | tickets | 2.000 | -3.000 | 7.025 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Freezing / hanging | top3 | hours | 716 | -2,099 | 3,855 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | tickets | -2.000 | -11.0 | 7.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | hours | -616 | -3,006 | 1,672 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Boot / power | top3 | tickets | -1.000 | -11.0 | 9.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Boot / power | top3 | hours | -2,431 | -6,222 | 243 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Disk space / storage | top3 | tickets | -1.000 | -6.000 | 4.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Disk space / storage | top3 | hours | -0.311 | -759 | 749 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Driver reinstall | top3 | tickets | 14.0 | 4.000 | 26.0 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Driver reinstall | top3 | hours | 486 | -4.164 | 1,440 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Wi-Fi | top3 | tickets | 2.000 | -4.000 | 8.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Wi-Fi | top3 | hours | 974 | -576 | 3,227 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Battery / charger | top3 | tickets | -3.000 | -7.000 | 0.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Battery / charger | top3 | hours | -214 | -642 | 0.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | TOTAL | top1 | tickets | -44.0 | -75.0 | -12.0 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | TOTAL | top1 | hours | -2,232 | -7,683 | 3,052 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | tickets | -44.0 | -70.0 | -21.0 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | hours | -1,523 | -4,594 | 1,363 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Freezing / hanging | top1 | tickets | -7.000 | -14.0 | -1.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Freezing / hanging | top1 | hours | -3,343 | -7,551 | -85.7 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | tickets | 6.000 | 2.000 | 11.0 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | hours | 1,693 | 88.9 | 3,777 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Boot / power | top1 | tickets | 2.000 | 0.000 | 5.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Boot / power | top1 | hours | 123 | 0.000 | 338 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Disk space / storage | top1 | tickets | 0.000 | -7.000 | 7.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Disk space / storage | top1 | hours | 697 | -415 | 2,033 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Driver reinstall | top1 | tickets | -2.000 | -20.0 | 16.0 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Driver reinstall | top1 | hours | 120 | -889 | 1,113 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Wi-Fi | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Wi-Fi | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Battery / charger | top1 | tickets | 1.000 | 0.000 | 3.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Battery / charger | top1 | hours | 0.134 | 0.000 | 0.402 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | TOTAL | top3 | tickets | 7.000 | -12.0 | 26.0 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | TOTAL | top3 | hours | -2,287 | -7,394 | 2,392 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | tickets | -3.000 | -7.025 | 1.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | hours | 15.6 | -4.143 | 51.7 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Freezing / hanging | top3 | tickets | 1.000 | -4.000 | 6.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Freezing / hanging | top3 | hours | -501 | -2,366 | 642 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | tickets | -2.000 | -11.0 | 7.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | hours | -616 | -3,006 | 1,672 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Boot / power | top3 | tickets | -1.000 | -11.0 | 9.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Boot / power | top3 | hours | -2,431 | -6,222 | 243 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Disk space / storage | top3 | tickets | -1.000 | -6.000 | 4.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Disk space / storage | top3 | hours | -0.311 | -759 | 749 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Driver reinstall | top3 | tickets | 14.0 | 4.000 | 26.0 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Driver reinstall | top3 | hours | 486 | -4.164 | 1,440 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Wi-Fi | top3 | tickets | 2.000 | -4.000 | 8.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Wi-Fi | top3 | hours | 974 | -576 | 3,227 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Battery / charger | top3 | tickets | -3.000 | -7.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Battery / charger | top3 | hours | -214 | -642 | 0.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | TOTAL | top1 | tickets | -42.0 | -73.0 | -10.0 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | TOTAL | top1 | hours | 38.4 | -4,380 | 4,104 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | tickets | -44.0 | -70.0 | -21.0 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | hours | -1,523 | -4,594 | 1,363 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Freezing / hanging | top1 | tickets | -5.000 | -11.0 | 0.025 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Freezing / hanging | top1 | hours | -1,072 | -3,208 | 99.9 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | tickets | 6.000 | 2.000 | 11.0 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | hours | 1,693 | 88.9 | 3,777 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Boot / power | top1 | tickets | 2.000 | 0.000 | 5.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Boot / power | top1 | hours | 123 | 0.000 | 338 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Disk space / storage | top1 | tickets | 0.000 | -7.000 | 7.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Disk space / storage | top1 | hours | 697 | -415 | 2,033 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Driver reinstall | top1 | tickets | -2.000 | -20.0 | 16.0 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Driver reinstall | top1 | hours | 120 | -889 | 1,113 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Wi-Fi | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Wi-Fi | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Battery / charger | top1 | tickets | 1.000 | 0.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Battery / charger | top1 | hours | 0.134 | 0.000 | 0.402 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Random forest minus built choice: direct_v1_A4 | TOTAL | top3 | tickets | -2.000 | -19.0 | 15.0 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | TOTAL | top3 | hours | -289 | -5,188 | 4,627 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | tickets | 1.000 | 0.000 | 3.000 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | hours | 17.4 | 0.000 | 52.3 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Freezing / hanging | top3 | tickets | 4.000 | -1.000 | 10.0 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Freezing / hanging | top3 | hours | 1,870 | 126 | 4,681 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | tickets | 3.000 | -4.000 | 10.0 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | hours | 866 | -1,504 | 3,393 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Boot / power | top3 | tickets | -5.000 | -15.0 | 4.000 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Boot / power | top3 | hours | -2,777 | -6,394 | -142 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Disk space / storage | top3 | tickets | -3.000 | -7.000 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Disk space / storage | top3 | hours | -172 | -511 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Driver reinstall | top3 | tickets | 3.000 | -6.000 | 11.0 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Driver reinstall | top3 | hours | 473 | -12.0 | 1,432 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Wi-Fi | top3 | tickets | -4.000 | -10.0 | 1.000 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Wi-Fi | top3 | hours | -565 | -1,328 | -21.9 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Battery / charger | top3 | tickets | -1.000 | -3.000 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Battery / charger | top3 | hours | -2.088 | -6.263 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | TOTAL | top1 | tickets | -8.000 | -35.0 | 20.0 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | TOTAL | top1 | hours | -1,056 | -6,987 | 4,778 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | tickets | 23.0 | 3.975 | 42.0 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | hours | 171 | -2,935 | 3,031 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Freezing / hanging | top1 | tickets | 0.000 | -5.000 | 5.000 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Freezing / hanging | top1 | hours | -295 | -4,628 | 3,777 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | tickets | -1.000 | -5.000 | 2.000 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | hours | -984 | -3,752 | 1,346 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Boot / power | top1 | tickets | 0.000 | -3.000 | 3.000 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Boot / power | top1 | hours | -52.8 | -160 | 0.439 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Disk space / storage | top1 | tickets | 2.000 | -4.000 | 8.025 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Disk space / storage | top1 | hours | 886 | -3.362 | 2,133 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Driver reinstall | top1 | tickets | -32.0 | -50.0 | -13.0 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Driver reinstall | top1 | hours | -781 | -1,786 | -58.6 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Wi-Fi | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Wi-Fi | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | TOTAL | top3 | tickets | -3.000 | -20.0 | 14.0 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | TOTAL | top3 | hours | -1,507 | -6,020 | 2,595 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | tickets | 1.000 | 0.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | hours | 17.4 | 0.000 | 52.3 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Freezing / hanging | top3 | tickets | 3.000 | -2.000 | 8.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Freezing / hanging | top3 | hours | 652 | 31.1 | 1,500 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | tickets | 3.000 | -4.000 | 10.0 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | hours | 866 | -1,504 | 3,393 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Boot / power | top3 | tickets | -5.000 | -15.0 | 4.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Boot / power | top3 | hours | -2,777 | -6,394 | -142 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Disk space / storage | top3 | tickets | -3.000 | -7.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Disk space / storage | top3 | hours | -172 | -511 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Driver reinstall | top3 | tickets | 3.000 | -6.000 | 11.0 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Driver reinstall | top3 | hours | 473 | -12.0 | 1,432 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Wi-Fi | top3 | tickets | -4.000 | -10.0 | 1.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Wi-Fi | top3 | hours | -565 | -1,328 | -21.9 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Battery / charger | top3 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Battery / charger | top3 | hours | -2.088 | -6.263 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | TOTAL | top1 | tickets | -8.000 | -35.0 | 19.0 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | TOTAL | top1 | hours | -1,026 | -6,191 | 3,697 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | tickets | 23.0 | 3.975 | 42.0 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | hours | 171 | -2,935 | 3,031 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Freezing / hanging | top1 | tickets | 0.000 | -4.000 | 4.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Freezing / hanging | top1 | hours | -264 | -3,000 | 1,924 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | tickets | -1.000 | -5.000 | 2.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | hours | -984 | -3,752 | 1,346 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Boot / power | top1 | tickets | 0.000 | -3.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Boot / power | top1 | hours | -52.8 | -160 | 0.439 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Disk space / storage | top1 | tickets | 2.000 | -4.000 | 8.025 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Disk space / storage | top1 | hours | 886 | -3.362 | 2,133 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Driver reinstall | top1 | tickets | -32.0 | -50.0 | -13.0 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Driver reinstall | top1 | hours | -781 | -1,786 | -58.6 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Wi-Fi | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Wi-Fi | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: direct_v1_A4 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | TOTAL | top3 | tickets | -21.0 | -40.0 | -3.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | TOTAL | top3 | hours | -4,425 | -10,251 | 1,253 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | tickets | 2.000 | 0.000 | 5.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | hours | 20.0 | 0.000 | 57.4 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Freezing / hanging | top3 | tickets | 3.000 | -3.000 | 9.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Freezing / hanging | top3 | hours | 1,979 | 227 | 4,832 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | tickets | -5.000 | -13.0 | 2.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | hours | -2,965 | -6,538 | 507 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Boot / power | top3 | tickets | -17.0 | -27.0 | -7.975 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Boot / power | top3 | hours | -3,912 | -7,707 | -1,114 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Disk space / storage | top3 | tickets | -4.000 | -10.0 | 1.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Disk space / storage | top3 | hours | 101 | -444 | 836 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Driver reinstall | top3 | tickets | 13.0 | 6.000 | 21.0 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Driver reinstall | top3 | hours | 1,050 | 16.6 | 2,639 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Wi-Fi | top3 | tickets | -1.000 | -6.000 | 4.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Wi-Fi | top3 | hours | -478 | -1,247 | 41.8 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Battery / charger | top3 | tickets | -12.0 | -19.0 | -6.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Battery / charger | top3 | hours | -220 | -650 | -2.342 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | TOTAL | top1 | tickets | -29.0 | -54.0 | -1.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | TOTAL | top1 | hours | -5,320 | -11,557 | 498 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | tickets | 3.000 | -16.0 | 22.0 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | hours | 932 | -1,220 | 3,021 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Freezing / hanging | top1 | tickets | -12.0 | -20.0 | -5.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Freezing / hanging | top1 | hours | -2,991 | -8,016 | 1,289 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | tickets | -3.000 | -7.000 | 0.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | hours | -2,323 | -5,312 | 0.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Boot / power | top1 | tickets | -1.000 | -3.025 | 0.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Boot / power | top1 | hours | -53.0 | -160 | 0.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Disk space / storage | top1 | tickets | -9.000 | -15.0 | -3.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Disk space / storage | top1 | hours | -459 | -1,120 | -18.5 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Driver reinstall | top1 | tickets | -8.000 | -23.0 | 6.025 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Driver reinstall | top1 | hours | -476 | -1,284 | 5.210 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Wi-Fi | top1 | tickets | 1.000 | 0.000 | 3.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Wi-Fi | top1 | hours | 49.8 | 0.000 | 149 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | TOTAL | top3 | tickets | -22.0 | -41.0 | -4.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | TOTAL | top3 | hours | -5,642 | -10,972 | -583 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | tickets | 2.000 | 0.000 | 5.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | hours | 20.0 | 0.000 | 57.4 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Freezing / hanging | top3 | tickets | 2.000 | -3.000 | 7.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Freezing / hanging | top3 | hours | 762 | 84.9 | 1,716 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | tickets | -5.000 | -13.0 | 2.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | hours | -2,965 | -6,538 | 507 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Boot / power | top3 | tickets | -17.0 | -27.0 | -7.975 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Boot / power | top3 | hours | -3,912 | -7,707 | -1,114 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Disk space / storage | top3 | tickets | -4.000 | -10.0 | 1.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Disk space / storage | top3 | hours | 101 | -444 | 836 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Driver reinstall | top3 | tickets | 13.0 | 6.000 | 21.0 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Driver reinstall | top3 | hours | 1,050 | 16.6 | 2,639 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Wi-Fi | top3 | tickets | -1.000 | -6.000 | 4.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Wi-Fi | top3 | hours | -478 | -1,247 | 41.8 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Battery / charger | top3 | tickets | -12.0 | -19.0 | -6.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Battery / charger | top3 | hours | -220 | -650 | -2.342 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | TOTAL | top1 | tickets | -28.0 | -53.0 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | TOTAL | top1 | hours | -4,136 | -9,032 | -269 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | tickets | 3.000 | -16.0 | 22.0 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | hours | 932 | -1,220 | 3,021 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Freezing / hanging | top1 | tickets | -11.0 | -18.0 | -5.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Freezing / hanging | top1 | hours | -1,807 | -4,342 | -189 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | tickets | -3.000 | -7.000 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | hours | -2,323 | -5,312 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Boot / power | top1 | tickets | -1.000 | -3.025 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Boot / power | top1 | hours | -53.0 | -160 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Disk space / storage | top1 | tickets | -9.000 | -15.0 | -3.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Disk space / storage | top1 | hours | -459 | -1,120 | -18.5 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Driver reinstall | top1 | tickets | -8.000 | -23.0 | 6.025 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Driver reinstall | top1 | hours | -476 | -1,284 | 5.210 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Wi-Fi | top1 | tickets | 1.000 | 0.000 | 3.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Wi-Fi | top1 | hours | 49.8 | 0.000 | 149 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| LightGBM minus built choice: direct_v1_A4 | TOTAL | top3 | tickets | -30.0 | -53.0 | -7.000 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | TOTAL | top3 | hours | -4,369 | -10,275 | 901 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | tickets | -3.000 | -9.000 | 2.000 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | hours | -393 | -1,187 | 38.0 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Freezing / hanging | top3 | tickets | -11.0 | -20.0 | -3.000 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Freezing / hanging | top3 | hours | -2,986 | -7,926 | 1,539 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | tickets | -7.000 | -17.0 | 2.000 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | hours | -142 | -2,300 | 2,085 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Boot / power | top3 | tickets | 6.000 | -4.000 | 16.0 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Boot / power | top3 | hours | -76.2 | -911 | 669 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Disk space / storage | top3 | tickets | -4.000 | -10.0 | 1.000 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Disk space / storage | top3 | hours | -307 | -1,652 | 1,053 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Driver reinstall | top3 | tickets | -1.000 | -13.0 | 11.0 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Driver reinstall | top3 | hours | 471 | -13.9 | 1,428 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Wi-Fi | top3 | tickets | 2.000 | -6.000 | 10.0 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Wi-Fi | top3 | hours | -716 | -1,535 | -58.5 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Battery / charger | top3 | tickets | -12.0 | -19.0 | -6.000 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Battery / charger | top3 | hours | -220 | -650 | -2.342 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | TOTAL | top1 | tickets | -90.0 | -126 | -50.0 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | TOTAL | top1 | hours | -12,328 | -21,215 | -4,065 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | tickets | -41.0 | -68.0 | -12.0 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | hours | 2,860 | -774 | 7,189 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Freezing / hanging | top1 | tickets | -38.0 | -51.0 | -27.0 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Freezing / hanging | top1 | hours | -12,446 | -19,724 | -6,222 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | tickets | -2.000 | -6.000 | 2.000 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | hours | -2,297 | -5,261 | 26.2 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Boot / power | top1 | tickets | 3.000 | -1.000 | 8.000 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Boot / power | top1 | hours | -51.5 | -160 | 2.946 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Disk space / storage | top1 | tickets | -26.0 | -37.0 | -15.0 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Disk space / storage | top1 | hours | -1,580 | -2,921 | -317 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Driver reinstall | top1 | tickets | 14.0 | -6.000 | 33.0 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Driver reinstall | top1 | hours | 1,186 | -749 | 3,508 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Wi-Fi | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Wi-Fi | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | TOTAL | top3 | tickets | -30.0 | -53.0 | -7.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | TOTAL | top3 | hours | -4,418 | -8,954 | -258 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | tickets | -3.000 | -9.000 | 2.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | hours | -393 | -1,187 | 38.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Freezing / hanging | top3 | tickets | -11.0 | -20.0 | -3.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Freezing / hanging | top3 | hours | -3,035 | -6,438 | -372 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | tickets | -7.000 | -17.0 | 2.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | hours | -142 | -2,300 | 2,085 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Boot / power | top3 | tickets | 6.000 | -4.000 | 16.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Boot / power | top3 | hours | -76.2 | -911 | 669 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Disk space / storage | top3 | tickets | -4.000 | -10.0 | 1.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Disk space / storage | top3 | hours | -307 | -1,652 | 1,053 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Driver reinstall | top3 | tickets | -1.000 | -13.0 | 11.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Driver reinstall | top3 | hours | 471 | -13.9 | 1,428 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Wi-Fi | top3 | tickets | 2.000 | -6.000 | 10.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Wi-Fi | top3 | hours | -716 | -1,535 | -58.5 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Battery / charger | top3 | tickets | -12.0 | -19.0 | -6.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Battery / charger | top3 | hours | -220 | -650 | -2.342 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | TOTAL | top1 | tickets | -82.0 | -118 | -42.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | TOTAL | top1 | hours | -2,917 | -8,647 | 3,631 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | tickets | -41.0 | -68.0 | -12.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | hours | 2,860 | -774 | 7,189 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Freezing / hanging | top1 | tickets | -30.0 | -42.0 | -19.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Freezing / hanging | top1 | hours | -3,035 | -5,692 | -1,060 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | tickets | -2.000 | -6.000 | 2.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | hours | -2,297 | -5,261 | 26.2 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Boot / power | top1 | tickets | 3.000 | -1.000 | 8.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Boot / power | top1 | hours | -51.5 | -160 | 2.946 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Disk space / storage | top1 | tickets | -26.0 | -37.0 | -15.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Disk space / storage | top1 | hours | -1,580 | -2,921 | -317 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Driver reinstall | top1 | tickets | 14.0 | -6.000 | 33.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Driver reinstall | top1 | hours | 1,186 | -749 | 3,508 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Wi-Fi | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Wi-Fi | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| Multilayer perceptron minus built choice: direct_v1_A4 | TOTAL | top3 | tickets | -84.0 | -113 | -52.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | TOTAL | top3 | hours | -12,048 | -20,198 | -4,299 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | tickets | -20.0 | -29.0 | -11.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | hours | -1,491 | -2,629 | -564 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Freezing / hanging | top3 | tickets | -16.0 | -26.0 | -6.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Freezing / hanging | top3 | hours | -8,228 | -15,276 | -1,876 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | tickets | 5.000 | -5.000 | 15.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | hours | -2,130 | -5,417 | 787 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Boot / power | top3 | tickets | 13.0 | 3.000 | 23.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Boot / power | top3 | hours | 512 | -462 | 1,544 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Disk space / storage | top3 | tickets | -31.0 | -42.0 | -20.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Disk space / storage | top3 | hours | -1,406 | -2,275 | -627 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Driver reinstall | top3 | tickets | -51.0 | -69.0 | -33.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Driver reinstall | top3 | hours | -795 | -2,653 | 993 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Wi-Fi | top3 | tickets | 19.0 | 11.0 | 28.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Wi-Fi | top3 | hours | 1,493 | 129 | 3,743 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Battery / charger | top3 | tickets | -3.000 | -9.000 | 2.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Battery / charger | top3 | hours | -2.796 | -8.295 | 1.253 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | TOTAL | top1 | tickets | -125 | -164 | -82.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | TOTAL | top1 | hours | -11,527 | -19,510 | -4,021 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | tickets | -66.0 | -95.0 | -37.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | hours | 1,957 | -1,326 | 5,891 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Freezing / hanging | top1 | tickets | -29.0 | -40.0 | -19.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Freezing / hanging | top1 | hours | -9,469 | -15,936 | -4,176 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | tickets | 4.000 | -2.000 | 11.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | hours | -934 | -4,083 | 1,929 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Boot / power | top1 | tickets | 6.000 | 1.000 | 12.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Boot / power | top1 | hours | 280 | -52.9 | 825 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Disk space / storage | top1 | tickets | -33.0 | -45.0 | -22.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Disk space / storage | top1 | hours | -1,521 | -2,808 | -334 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Driver reinstall | top1 | tickets | -9.000 | -31.0 | 11.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Driver reinstall | top1 | hours | -1,841 | -3,654 | -445 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Wi-Fi | top1 | tickets | 1.000 | 0.000 | 3.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Wi-Fi | top1 | hours | 0.378 | 0.000 | 1.135 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Battery / charger | top1 | tickets | 1.000 | 0.000 | 4.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Battery / charger | top1 | hours | 0.579 | 0.000 | 2.317 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | TOTAL | top3 | tickets | -79.0 | -109 | -49.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | TOTAL | top3 | hours | -6,168 | -11,292 | -1,218 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | tickets | -20.0 | -29.0 | -11.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | hours | -1,491 | -2,629 | -564 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Freezing / hanging | top3 | tickets | -11.0 | -20.0 | -3.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Freezing / hanging | top3 | hours | -2,348 | -5,232 | -75.8 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | tickets | 5.000 | -5.000 | 15.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | hours | -2,130 | -5,417 | 787 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Boot / power | top3 | tickets | 13.0 | 3.000 | 23.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Boot / power | top3 | hours | 512 | -462 | 1,544 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Disk space / storage | top3 | tickets | -31.0 | -42.0 | -20.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Disk space / storage | top3 | hours | -1,406 | -2,275 | -627 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Driver reinstall | top3 | tickets | -51.0 | -69.0 | -33.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Driver reinstall | top3 | hours | -795 | -2,653 | 993 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Wi-Fi | top3 | tickets | 19.0 | 11.0 | 28.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Wi-Fi | top3 | hours | 1,493 | 129 | 3,743 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Battery / charger | top3 | tickets | -3.000 | -9.000 | 2.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Battery / charger | top3 | hours | -2.796 | -8.295 | 1.253 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | TOTAL | top1 | tickets | -119 | -158 | -77.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | TOTAL | top1 | hours | -4,510 | -10,350 | 1,433 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | tickets | -66.0 | -95.0 | -37.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | hours | 1,957 | -1,326 | 5,891 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Freezing / hanging | top1 | tickets | -23.0 | -33.0 | -14.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Freezing / hanging | top1 | hours | -2,452 | -4,971 | -669 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | tickets | 4.000 | -2.000 | 11.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | hours | -934 | -4,083 | 1,929 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Boot / power | top1 | tickets | 6.000 | 1.000 | 12.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Boot / power | top1 | hours | 280 | -52.9 | 825 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Disk space / storage | top1 | tickets | -33.0 | -45.0 | -22.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Disk space / storage | top1 | hours | -1,521 | -2,808 | -334 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Driver reinstall | top1 | tickets | -9.000 | -31.0 | 11.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Driver reinstall | top1 | hours | -1,841 | -3,654 | -445 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Wi-Fi | top1 | tickets | 1.000 | 0.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Wi-Fi | top1 | hours | 0.378 | 0.000 | 1.135 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Battery / charger | top1 | tickets | 1.000 | 0.000 | 4.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Battery / charger | top1 | hours | 0.579 | 0.000 | 2.317 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | TOTAL | top3 | tickets | -1.000 | -16.0 | 14.0 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | TOTAL | top3 | hours | -1,696 | -5,723 | 1,577 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | tickets | 0.000 | -3.000 | 3.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | hours | 17.3 | -0.260 | 52.3 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Freezing / hanging | top3 | tickets | -3.000 | -8.000 | 1.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Freezing / hanging | top3 | hours | 48.4 | -533 | 824 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | tickets | -2.000 | -10.0 | 5.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | hours | 300 | -1,439 | 1,933 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Boot / power | top3 | tickets | 0.000 | -8.000 | 8.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Boot / power | top3 | hours | -2,018 | -5,115 | 1.700 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Disk space / storage | top3 | tickets | -2.000 | -6.000 | 2.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Disk space / storage | top3 | hours | -75.1 | -461 | 299 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Driver reinstall | top3 | tickets | 12.0 | 6.000 | 19.0 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Driver reinstall | top3 | hours | 795 | 4.555 | 2,040 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Wi-Fi | top3 | tickets | -7.000 | -12.0 | -2.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Wi-Fi | top3 | hours | -764 | -1,608 | -130 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Battery / charger | top3 | tickets | 1.000 | 0.000 | 3.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Battery / charger | top3 | hours | 0.311 | 0.000 | 0.934 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | TOTAL | top1 | tickets | -3.000 | -27.0 | 19.0 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | TOTAL | top1 | hours | -457 | -4,915 | 4,095 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | tickets | 6.000 | -11.0 | 23.0 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | hours | 1,488 | -1,460 | 4,565 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Freezing / hanging | top1 | tickets | -1.000 | -5.000 | 4.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Freezing / hanging | top1 | hours | -2,153 | -5,628 | 188 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Boot / power | top1 | tickets | 0.000 | -3.000 | 3.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Boot / power | top1 | hours | 39.1 | -159 | 276 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Disk space / storage | top1 | tickets | -3.000 | -7.000 | 1.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Disk space / storage | top1 | hours | 15.1 | -24.3 | 87.8 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Driver reinstall | top1 | tickets | -5.000 | -18.0 | 8.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Driver reinstall | top1 | hours | 153 | -1,029 | 1,579 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Wi-Fi | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Wi-Fi | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | TOTAL | top3 | tickets | -1.000 | -16.0 | 14.0 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | TOTAL | top3 | hours | -1,696 | -5,723 | 1,577 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | tickets | 0.000 | -3.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Slow / unresponsive | top3 | hours | 17.3 | -0.260 | 52.3 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Freezing / hanging | top3 | tickets | -3.000 | -8.000 | 1.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Freezing / hanging | top3 | hours | 48.4 | -533 | 824 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | tickets | -2.000 | -10.0 | 5.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Crash / blue screen / restart | top3 | hours | 300 | -1,439 | 1,933 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Boot / power | top3 | tickets | 0.000 | -8.000 | 8.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Boot / power | top3 | hours | -2,018 | -5,115 | 1.700 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Disk space / storage | top3 | tickets | -2.000 | -6.000 | 2.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Disk space / storage | top3 | hours | -75.1 | -461 | 299 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Driver reinstall | top3 | tickets | 12.0 | 6.000 | 19.0 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Driver reinstall | top3 | hours | 795 | 4.555 | 2,040 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Wi-Fi | top3 | tickets | -7.000 | -12.0 | -2.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Wi-Fi | top3 | hours | -764 | -1,608 | -130 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Battery / charger | top3 | tickets | 1.000 | 0.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Battery / charger | top3 | hours | 0.311 | 0.000 | 0.934 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | TOTAL | top1 | tickets | -2.000 | -26.0 | 20.0 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | TOTAL | top1 | hours | 787 | -3,428 | 4,680 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | tickets | 6.000 | -11.0 | 23.0 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Slow / unresponsive | top1 | hours | 1,488 | -1,460 | 4,565 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Freezing / hanging | top1 | tickets | 0.000 | -4.000 | 4.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Freezing / hanging | top1 | hours | -909 | -3,041 | 275 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Crash / blue screen / restart | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Boot / power | top1 | tickets | 0.000 | -3.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Boot / power | top1 | hours | 39.1 | -159 | 276 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Disk space / storage | top1 | tickets | -3.000 | -7.000 | 1.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Disk space / storage | top1 | hours | 15.1 | -24.3 | 87.8 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Driver reinstall | top1 | tickets | -5.000 | -18.0 | 8.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Driver reinstall | top1 | hours | 153 | -1,029 | 1,579 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Wi-Fi | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Wi-Fi | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Event-sequence network stacked into A4 |

### Paired differences against the built choice: alerts
| contrast | flag_share_pct | measure | difference | lo | hi | algorithm |
|---|---|---|---|---|---|---|
| Logistic regression (saga) minus built choice: direct_v1_A4 | 1.000 | tickets | -9.000 | -34.0 | 17.0 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | 1.000 | hours | 1,490 | -1,076 | 4,290 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | 5.000 | tickets | -24.0 | -55.0 | 6.000 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | 5.000 | hours | -479 | -4,122 | 2,621 | Logistic regression (saga) |
| Random forest minus built choice: direct_v1_A4 | 1.000 | tickets | -7.000 | -31.0 | 16.0 | Random forest |
| Random forest minus built choice: direct_v1_A4 | 1.000 | hours | -498 | -2,280 | 1,342 | Random forest |
| Random forest minus built choice: direct_v1_A4 | 5.000 | tickets | -49.0 | -79.0 | -21.0 | Random forest |
| Random forest minus built choice: direct_v1_A4 | 5.000 | hours | -4,246 | -8,765 | -293 | Random forest |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | 1.000 | tickets | 19.0 | -1.000 | 39.0 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | 1.000 | hours | 1,272 | 79.8 | 2,856 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | 5.000 | tickets | -19.0 | -45.0 | 4.025 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | 5.000 | hours | -1,539 | -2,533 | -647 | XGBoost (early stopping) |
| LightGBM minus built choice: direct_v1_A4 | 1.000 | tickets | -197 | -235 | -161 | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | 1.000 | hours | -2,586 | -5,094 | 66.5 | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | 5.000 | tickets | -125 | -161 | -89.0 | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | 5.000 | hours | -2,997 | -6,623 | 389 | LightGBM |
| Multilayer perceptron minus built choice: direct_v1_A4 | 1.000 | tickets | -30.0 | -58.0 | -2.000 | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | 1.000 | hours | 749 | -1,938 | 3,757 | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | 5.000 | tickets | -53.0 | -85.0 | -20.0 | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | 5.000 | hours | -193 | -3,670 | 3,520 | Multilayer perceptron |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | 1.000 | tickets | 26.0 | 8.000 | 43.0 | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | 1.000 | hours | 647 | -480 | 2,118 | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | 5.000 | tickets | 9.000 | -14.0 | 32.0 | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | 5.000 | hours | 1,174 | -994 | 3,712 | Event-sequence network stacked into A4 |

### Paired differences against the built choice: right fix
| contrast | target | right_in_top3_tickets_difference | lo | hi | hours_difference | hours_lo | hours_hi | algorithm |
|---|---|---|---|---|---|---|---|---|
| Logistic regression (saga) minus built choice: direct_v1_A4 | fixtype | -6.000 | -17.0 | 4.000 | -66.8 | -197 | 45.9 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | team | -3.000 | -16.0 | 9.000 | -228 | -1,675 | 1,021 | Logistic regression (saga) |
| Random forest minus built choice: direct_v1_A4 | fixtype | -12.0 | -22.0 | -3.000 | -246 | -1,395 | 908 | Random forest |
| Random forest minus built choice: direct_v1_A4 | team | -13.0 | -23.0 | -3.000 | -175 | -1,261 | 975 | Random forest |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | fixtype | -19.0 | -31.0 | -7.975 | 94.9 | -1,167 | 1,388 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | team | -20.0 | -32.0 | -9.000 | -583 | -2,208 | 762 | XGBoost (early stopping) |
| LightGBM minus built choice: direct_v1_A4 | fixtype | -16.0 | -28.0 | -5.000 | -497 | -1,128 | -50.3 | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | team | -23.0 | -37.0 | -9.000 | -1,091 | -2,468 | 137 | LightGBM |
| Multilayer perceptron minus built choice: direct_v1_A4 | fixtype | -23.0 | -38.0 | -8.000 | -279 | -1,513 | 1,002 | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | team | -26.0 | -44.0 | -10.0 | -51.5 | -1,874 | 1,796 | Multilayer perceptron |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | fixtype | -3.000 | -11.0 | 4.000 | 4.546 | -869 | 953 | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | team | -7.000 | -16.0 | 1.000 | -918 | -2,373 | 387 | Event-sequence network stacked into A4 |

### Paired differences against the built choice: ROC-AUC
| contrast | issue | roc_auc_diff | lo | hi | algorithm |
|---|---|---|---|---|---|
| Logistic regression (saga) minus built choice: direct_v1_A4 | Slow | -0.005 | -0.010 | 0.001 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Freezing | -0.005 | -0.039 | 0.027 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Crash | 0.007 | -0.017 | 0.032 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Boot | 0.004 | -0.018 | 0.027 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Disk | -0.003 | -0.020 | 0.013 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Driver | -0.010 | -0.018 | -0.002 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Wi-Fi | -0.021 | -0.050 | 0.006 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: direct_v1_A4 | Battery | -0.003 | -0.051 | 0.048 | Logistic regression (saga) |
| Random forest minus built choice: direct_v1_A4 | Slow | -0.013 | -0.017 | -0.008 | Random forest |
| Random forest minus built choice: direct_v1_A4 | Freezing | 0.017 | -0.009 | 0.038 | Random forest |
| Random forest minus built choice: direct_v1_A4 | Crash | -0.016 | -0.030 | -0.003 | Random forest |
| Random forest minus built choice: direct_v1_A4 | Boot | 0.002 | -0.012 | 0.014 | Random forest |
| Random forest minus built choice: direct_v1_A4 | Disk | -0.009 | -0.020 | 0.003 | Random forest |
| Random forest minus built choice: direct_v1_A4 | Driver | -0.016 | -0.023 | -0.010 | Random forest |
| Random forest minus built choice: direct_v1_A4 | Wi-Fi | -0.013 | -0.029 | 0.003 | Random forest |
| Random forest minus built choice: direct_v1_A4 | Battery | -0.002 | -0.017 | 0.015 | Random forest |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Slow | -0.002 | -0.004 | 0.000 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Freezing | -0.003 | -0.032 | 0.026 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Crash | -0.009 | -0.021 | 0.005 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Boot | 0.001 | -0.012 | 0.014 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Disk | -0.011 | -0.021 | -0.001 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Driver | -0.005 | -0.010 | -0.001 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Wi-Fi | -0.001 | -0.017 | 0.014 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: direct_v1_A4 | Battery | -0.016 | -0.042 | 0.011 | XGBoost (early stopping) |
| LightGBM minus built choice: direct_v1_A4 | Slow | -0.052 | -0.061 | -0.044 | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Freezing | -0.025 | -0.064 | 0.010 | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Crash | -0.030 | -0.057 | -0.007 | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Boot | -0.066 | -0.103 | -0.030 | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Disk | -0.074 | -0.109 | -0.040 | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Driver | -0.059 | -0.081 | -0.042 | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Wi-Fi | -0.164 | -0.241 | -0.091 | LightGBM |
| LightGBM minus built choice: direct_v1_A4 | Battery | -0.179 | -0.256 | -0.097 | LightGBM |
| Multilayer perceptron minus built choice: direct_v1_A4 | Slow | -0.036 | -0.048 | -0.025 | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Freezing | -0.015 | -0.056 | 0.022 | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Crash | -0.026 | -0.057 | 0.002 | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Boot | -0.030 | -0.064 | 0.004 | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Disk | -0.063 | -0.091 | -0.037 | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Driver | -0.036 | -0.052 | -0.023 | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Wi-Fi | -0.048 | -0.085 | -0.017 | Multilayer perceptron |
| Multilayer perceptron minus built choice: direct_v1_A4 | Battery | -0.060 | -0.151 | 0.009 | Multilayer perceptron |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Slow | -0.002 | -0.005 | 0.000 | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Freezing | 0.001 | -0.004 | 0.008 | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Crash | 0.004 | -0.003 | 0.012 | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Boot | 0.000 | -0.009 | 0.011 | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Disk | -0.003 | -0.010 | 0.004 | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Driver | -0.001 | -0.005 | 0.002 | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Wi-Fi | 0.001 | -0.007 | 0.010 | Event-sequence network stacked into A4 |
| Event-sequence network stacked into A4 minus built choice: direct_v1_A4 | Battery | 0.000 | -0.002 | 0.003 | Event-sequence network stacked into A4 |

### Paired differences between every two algorithms
| a | b | group | measure | a_minus_b | lo | hi |
|---|---|---|---|---|---|---|
| Logistic regression (saga) | Random forest | top3 | tickets | 10.0 | -10.0 | 30.0 |
| Logistic regression (saga) | Random forest | top3 | hours | -781 | -5,313 | 3,423 |
| Logistic regression (saga) | Random forest | top1 | tickets | -36.0 | -67.0 | -4.000 |
| Logistic regression (saga) | Random forest | top1 | hours | -1,176 | -6,017 | 4,061 |
| Logistic regression (saga) | Random forest | alerts 1% | tickets | -2.000 | -31.0 | 27.0 |
| Logistic regression (saga) | Random forest | alerts 1% | hours | 1,988 | -144 | 4,486 |
| Logistic regression (saga) | Random forest | alerts 5% | tickets | 25.0 | -9.000 | 57.0 |
| Logistic regression (saga) | Random forest | alerts 5% | hours | 3,767 | 571 | 7,175 |
| Logistic regression (saga) | XGBoost (early stopping) | top3 | tickets | 29.0 | 9.000 | 51.0 |
| Logistic regression (saga) | XGBoost (early stopping) | top3 | hours | 3,355 | -1,753 | 8,376 |
| Logistic regression (saga) | XGBoost (early stopping) | top1 | tickets | -15.0 | -46.0 | 16.0 |
| Logistic regression (saga) | XGBoost (early stopping) | top1 | hours | 3,087 | -3,009 | 9,198 |
| Logistic regression (saga) | XGBoost (early stopping) | alerts 1% | tickets | -28.0 | -54.0 | -2.975 |
| Logistic regression (saga) | XGBoost (early stopping) | alerts 1% | hours | 218 | -2,111 | 2,790 |
| Logistic regression (saga) | XGBoost (early stopping) | alerts 5% | tickets | -5.000 | -35.0 | 24.0 |
| Logistic regression (saga) | XGBoost (early stopping) | alerts 5% | hours | 1,060 | -2,427 | 4,062 |
| Logistic regression (saga) | LightGBM | top3 | tickets | 38.0 | 14.0 | 62.0 |
| Logistic regression (saga) | LightGBM | top3 | hours | 3,299 | -3,239 | 9,969 |
| Logistic regression (saga) | LightGBM | top1 | tickets | 46.0 | 3.975 | 88.0 |
| Logistic regression (saga) | LightGBM | top1 | hours | 10,096 | 2,434 | 17,928 |
| Logistic regression (saga) | LightGBM | alerts 1% | tickets | 188 | 152 | 224 |
| Logistic regression (saga) | LightGBM | alerts 1% | hours | 4,076 | 1,031 | 7,369 |
| Logistic regression (saga) | LightGBM | alerts 5% | tickets | 101 | 64.0 | 140 |
| Logistic regression (saga) | LightGBM | alerts 5% | hours | 2,518 | -2,045 | 6,861 |
| Logistic regression (saga) | Multilayer perceptron | top3 | tickets | 92.0 | 63.0 | 121 |
| Logistic regression (saga) | Multilayer perceptron | top3 | hours | 10,978 | 3,037 | 18,915 |
| Logistic regression (saga) | Multilayer perceptron | top1 | tickets | 81.0 | 40.0 | 120 |
| Logistic regression (saga) | Multilayer perceptron | top1 | hours | 9,294 | 2,905 | 16,286 |
| Logistic regression (saga) | Multilayer perceptron | alerts 1% | tickets | 21.0 | -6.000 | 46.0 |
| Logistic regression (saga) | Multilayer perceptron | alerts 1% | hours | 741 | -2,433 | 3,773 |
| Logistic regression (saga) | Multilayer perceptron | alerts 5% | tickets | 29.0 | -5.025 | 61.0 |
| Logistic regression (saga) | Multilayer perceptron | alerts 5% | hours | -286 | -4,081 | 3,068 |
| Logistic regression (saga) | Event-sequence network stacked into A4 | top3 | tickets | 9.000 | -11.0 | 30.0 |
| Logistic regression (saga) | Event-sequence network stacked into A4 | top3 | hours | 626 | -4,127 | 5,236 |
| Logistic regression (saga) | Event-sequence network stacked into A4 | top1 | tickets | -41.0 | -74.0 | -9.975 |
| Logistic regression (saga) | Event-sequence network stacked into A4 | top1 | hours | -1,775 | -6,572 | 2,748 |
| Logistic regression (saga) | Event-sequence network stacked into A4 | alerts 1% | tickets | -35.0 | -62.0 | -8.000 |
| Logistic regression (saga) | Event-sequence network stacked into A4 | alerts 1% | hours | 843 | -1,548 | 3,494 |
| Logistic regression (saga) | Event-sequence network stacked into A4 | alerts 5% | tickets | -33.0 | -63.0 | -2.000 |
| Logistic regression (saga) | Event-sequence network stacked into A4 | alerts 5% | hours | -1,653 | -5,885 | 2,147 |
| Random forest | XGBoost (early stopping) | top3 | tickets | 19.0 | 0.975 | 38.0 |
| Random forest | XGBoost (early stopping) | top3 | hours | 4,136 | -408 | 8,819 |
| Random forest | XGBoost (early stopping) | top1 | tickets | 21.0 | -10.0 | 52.0 |
| Random forest | XGBoost (early stopping) | top1 | hours | 4,264 | -179 | 9,287 |
| Random forest | XGBoost (early stopping) | alerts 1% | tickets | -26.0 | -49.0 | -3.975 |
| Random forest | XGBoost (early stopping) | alerts 1% | hours | -1,770 | -3,476 | -337 |
| Random forest | XGBoost (early stopping) | alerts 5% | tickets | -30.0 | -60.0 | 1.000 |
| Random forest | XGBoost (early stopping) | alerts 5% | hours | -2,707 | -6,923 | 1,133 |
| Random forest | LightGBM | top3 | tickets | 28.0 | 5.000 | 51.0 |
| Random forest | LightGBM | top3 | hours | 4,079 | -1,860 | 10,461 |
| Random forest | LightGBM | top1 | tickets | 82.0 | 40.0 | 121 |
| Random forest | LightGBM | top1 | hours | 11,272 | 3,321 | 19,158 |
| Random forest | LightGBM | alerts 1% | tickets | 190 | 154 | 228 |
| Random forest | LightGBM | alerts 1% | hours | 2,088 | -430 | 4,411 |
| Random forest | LightGBM | alerts 5% | tickets | 76.0 | 40.0 | 115 |
| Random forest | LightGBM | alerts 5% | hours | -1,249 | -5,827 | 3,183 |
| Random forest | Multilayer perceptron | top3 | tickets | 82.0 | 50.0 | 113 |
| Random forest | Multilayer perceptron | top3 | hours | 11,759 | 3,964 | 20,263 |
| Random forest | Multilayer perceptron | top1 | tickets | 117 | 73.0 | 155 |
| Random forest | Multilayer perceptron | top1 | hours | 10,470 | 3,264 | 17,538 |
| Random forest | Multilayer perceptron | alerts 1% | tickets | 23.0 | -5.000 | 51.0 |
| Random forest | Multilayer perceptron | alerts 1% | hours | -1,247 | -3,833 | 789 |
| Random forest | Multilayer perceptron | alerts 5% | tickets | 4.000 | -35.0 | 42.0 |
| Random forest | Multilayer perceptron | alerts 5% | hours | -4,053 | -8,516 | -9.185 |
| Random forest | Event-sequence network stacked into A4 | top3 | tickets | -1.000 | -19.0 | 17.0 |
| Random forest | Event-sequence network stacked into A4 | top3 | hours | 1,407 | -2,490 | 5,506 |
| Random forest | Event-sequence network stacked into A4 | top1 | tickets | -5.000 | -32.0 | 24.0 |
| Random forest | Event-sequence network stacked into A4 | top1 | hours | -599 | -5,689 | 4,689 |
| Random forest | Event-sequence network stacked into A4 | alerts 1% | tickets | -33.0 | -57.0 | -10.0 |
| Random forest | Event-sequence network stacked into A4 | alerts 1% | hours | -1,145 | -2,838 | 365 |
| Random forest | Event-sequence network stacked into A4 | alerts 5% | tickets | -58.0 | -88.0 | -28.0 |
| Random forest | Event-sequence network stacked into A4 | alerts 5% | hours | -5,420 | -9,987 | -1,369 |
| XGBoost (early stopping) | LightGBM | top3 | tickets | 9.000 | -14.0 | 33.0 |
| XGBoost (early stopping) | LightGBM | top3 | hours | -56.2 | -6,903 | 6,582 |
| XGBoost (early stopping) | LightGBM | top1 | tickets | 61.0 | 23.0 | 96.0 |
| XGBoost (early stopping) | LightGBM | top1 | hours | 7,009 | 89.9 | 14,145 |
| XGBoost (early stopping) | LightGBM | alerts 1% | tickets | 216 | 177 | 257 |
| XGBoost (early stopping) | LightGBM | alerts 1% | hours | 3,858 | 905 | 6,755 |
| XGBoost (early stopping) | LightGBM | alerts 5% | tickets | 106 | 69.0 | 142 |
| XGBoost (early stopping) | LightGBM | alerts 5% | hours | 1,458 | -1,798 | 4,933 |
| XGBoost (early stopping) | Multilayer perceptron | top3 | tickets | 63.0 | 32.0 | 95.0 |
| XGBoost (early stopping) | Multilayer perceptron | top3 | hours | 7,623 | -733 | 16,134 |
| XGBoost (early stopping) | Multilayer perceptron | top1 | tickets | 96.0 | 53.0 | 134 |
| XGBoost (early stopping) | Multilayer perceptron | top1 | hours | 6,207 | -283 | 12,558 |
| XGBoost (early stopping) | Multilayer perceptron | alerts 1% | tickets | 49.0 | 21.0 | 80.0 |
| XGBoost (early stopping) | Multilayer perceptron | alerts 1% | hours | 523 | -2,540 | 3,043 |
| XGBoost (early stopping) | Multilayer perceptron | alerts 5% | tickets | 34.0 | -5.000 | 69.0 |
| XGBoost (early stopping) | Multilayer perceptron | alerts 5% | hours | -1,346 | -5,114 | 2,021 |
| XGBoost (early stopping) | Event-sequence network stacked into A4 | top3 | tickets | -20.0 | -37.0 | -2.000 |
| XGBoost (early stopping) | Event-sequence network stacked into A4 | top3 | hours | -2,728 | -7,551 | 2,253 |
| XGBoost (early stopping) | Event-sequence network stacked into A4 | top1 | tickets | -26.0 | -51.0 | 1.000 |
| XGBoost (early stopping) | Event-sequence network stacked into A4 | top1 | hours | -4,862 | -11,004 | 676 |
| XGBoost (early stopping) | Event-sequence network stacked into A4 | alerts 1% | tickets | -7.000 | -27.0 | 14.0 |
| XGBoost (early stopping) | Event-sequence network stacked into A4 | alerts 1% | hours | 625 | -269 | 1,574 |
| XGBoost (early stopping) | Event-sequence network stacked into A4 | alerts 5% | tickets | -28.0 | -56.0 | 0.025 |
| XGBoost (early stopping) | Event-sequence network stacked into A4 | alerts 5% | hours | -2,713 | -5,324 | -414 |
| LightGBM | Multilayer perceptron | top3 | tickets | 54.0 | 24.0 | 83.0 |
| LightGBM | Multilayer perceptron | top3 | hours | 7,679 | 347 | 15,287 |
| LightGBM | Multilayer perceptron | top1 | tickets | 35.0 | 4.000 | 67.0 |
| LightGBM | Multilayer perceptron | top1 | hours | -802 | -6,474 | 4,555 |
| LightGBM | Multilayer perceptron | alerts 1% | tickets | -167 | -198 | -136 |
| LightGBM | Multilayer perceptron | alerts 1% | hours | -3,335 | -6,468 | -319 |
| LightGBM | Multilayer perceptron | alerts 5% | tickets | -72.0 | -104 | -44.0 |
| LightGBM | Multilayer perceptron | alerts 5% | hours | -2,804 | -7,390 | 1,579 |
| LightGBM | Event-sequence network stacked into A4 | top3 | tickets | -29.0 | -52.0 | -6.000 |
| LightGBM | Event-sequence network stacked into A4 | top3 | hours | -2,672 | -9,282 | 3,719 |
| LightGBM | Event-sequence network stacked into A4 | top1 | tickets | -87.0 | -123 | -47.0 |
| LightGBM | Event-sequence network stacked into A4 | top1 | hours | -11,871 | -19,153 | -4,642 |
| LightGBM | Event-sequence network stacked into A4 | alerts 1% | tickets | -223 | -262 | -186 |
| LightGBM | Event-sequence network stacked into A4 | alerts 1% | hours | -3,233 | -6,043 | -327 |
| LightGBM | Event-sequence network stacked into A4 | alerts 5% | tickets | -134 | -171 | -99.0 |
| LightGBM | Event-sequence network stacked into A4 | alerts 5% | hours | -4,170 | -8,235 | -211 |
| Multilayer perceptron | Event-sequence network stacked into A4 | top3 | tickets | -83.0 | -115 | -51.0 |
| Multilayer perceptron | Event-sequence network stacked into A4 | top3 | hours | -10,351 | -18,857 | -1,910 |
| Multilayer perceptron | Event-sequence network stacked into A4 | top1 | tickets | -122 | -161 | -79.0 |
| Multilayer perceptron | Event-sequence network stacked into A4 | top1 | hours | -11,069 | -17,778 | -4,464 |
| Multilayer perceptron | Event-sequence network stacked into A4 | alerts 1% | tickets | -56.0 | -84.0 | -28.0 |
| Multilayer perceptron | Event-sequence network stacked into A4 | alerts 1% | hours | 102 | -2,393 | 3,066 |
| Multilayer perceptron | Event-sequence network stacked into A4 | alerts 5% | tickets | -62.0 | -96.0 | -28.0 |
| Multilayer perceptron | Event-sequence network stacked into A4 | alerts 5% | hours | -1,366 | -4,334 | 1,610 |

### Early warning by budget
| algorithm | method | flag_share_pct | pcs_flagged | tickets_caught | tickets_scorable | share_of_tickets | tickets_caught_lo | tickets_caught_hi | hours_caught | hours_total | hours_caught_lo | hours_caught_hi | share_of_hours | lift_tickets | lift_hours | caught_new | tickets_new | caught_followup | tickets_followup | median_warning_days | ranking |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Logistic regression (saga) | Logistic regression (saga) | 1.000 | 14,442 | 231 | 1,359 | 0.170 | 198 | 266 | 5,730 | 108,181 | 3,517 | 8,326 | 0.053 | 124 | 38.5 | 184 | 1,259 | 47.0 | 100 | 3.858 | probability |
| Logistic regression (saga) | Logistic regression (saga) | 5.000 | 72,209 | 399 | 1,359 | 0.294 | 358 | 446 | 12,840 | 108,181 | 9,217 | 16,596 | 0.119 | 42.8 | 17.3 | 344 | 1,259 | 55.0 | 100 | 3.955 | probability |
| Random forest | Random forest | 1.000 | 14,442 | 233 | 1,359 | 0.171 | 198 | 271 | 3,743 | 108,181 | 2,351 | 5,363 | 0.035 | 125 | 25.2 | 197 | 1,259 | 36.0 | 100 | 3.839 | probability |
| Random forest | Random forest | 5.000 | 72,209 | 374 | 1,359 | 0.275 | 331 | 419 | 9,072 | 108,181 | 6,248 | 12,295 | 0.084 | 40.1 | 12.2 | 329 | 1,259 | 45.0 | 100 | 3.948 | probability |
| XGBoost (early stopping) | XGBoost (early stopping) | 1.000 | 14,442 | 259 | 1,359 | 0.191 | 222 | 297 | 5,513 | 108,181 | 3,475 | 7,729 | 0.051 | 139 | 37.1 | 209 | 1,259 | 50.0 | 100 | 3.798 | probability |
| XGBoost (early stopping) | XGBoost (early stopping) | 5.000 | 72,209 | 404 | 1,359 | 0.297 | 359 | 451 | 11,779 | 108,181 | 7,915 | 16,137 | 0.109 | 43.3 | 15.8 | 348 | 1,259 | 56.0 | 100 | 3.858 | probability |
| LightGBM | LightGBM | 1.000 | 14,442 | 43.0 | 1,359 | 0.032 | 29.0 | 60.0 | 1,655 | 108,181 | 37.7 | 3,754 | 0.015 | 23.1 | 11.1 | 34.0 | 1,259 | 9.000 | 100 | 3.785 | probability |
| LightGBM | LightGBM | 5.000 | 72,209 | 298 | 1,359 | 0.219 | 259 | 340 | 10,322 | 108,181 | 6,422 | 14,857 | 0.095 | 32.0 | 13.9 | 246 | 1,259 | 52.0 | 100 | 3.874 | probability |
| Multilayer perceptron | Multilayer perceptron | 1.000 | 14,442 | 210 | 1,359 | 0.155 | 175 | 243 | 4,990 | 108,181 | 2,873 | 7,846 | 0.046 | 113 | 33.5 | 171 | 1,259 | 39.0 | 100 | 3.874 | probability |
| Multilayer perceptron | Multilayer perceptron | 5.000 | 72,209 | 370 | 1,359 | 0.272 | 328 | 417 | 13,126 | 108,181 | 9,234 | 17,760 | 0.121 | 39.7 | 17.6 | 316 | 1,259 | 54.0 | 100 | 3.902 | probability |
| Event-sequence network stacked into A4 | Event-sequence network stacked into A4 | 1.000 | 14,442 | 266 | 1,359 | 0.196 | 227 | 307 | 4,888 | 108,181 | 2,913 | 7,095 | 0.045 | 143 | 32.9 | 218 | 1,259 | 48.0 | 100 | 3.804 | probability |
| Event-sequence network stacked into A4 | Event-sequence network stacked into A4 | 5.000 | 72,209 | 432 | 1,359 | 0.318 | 384 | 481 | 14,492 | 108,181 | 10,225 | 19,329 | 0.134 | 46.3 | 19.5 | 374 | 1,259 | 58.0 | 100 | 3.898 | probability |
| built choice: direct_v1_A4 | built choice: direct_v1_A4 | 1.000 | 14,442 | 240 | 1,359 | 0.177 | 203 | 280 | 4,240 | 108,181 | 2,707 | 6,128 | 0.039 | 129 | 28.5 | 198 | 1,259 | 42.0 | 100 | 3.804 | probability |
| built choice: direct_v1_A4 | built choice: direct_v1_A4 | 5.000 | 72,209 | 423 | 1,359 | 0.311 | 377 | 473 | 13,318 | 108,181 | 9,306 | 17,947 | 0.123 | 45.4 | 17.9 | 366 | 1,259 | 57.0 | 100 | 3.926 | probability |

### ROC-AUC and average precision per issue
| algorithm | method | issue | roc_auc | roc_auc_lo | roc_auc_hi | average_precision | ap_lo | ap_hi | positive_rows |
|---|---|---|---|---|---|---|---|---|---|
| Logistic regression (saga) | Logistic regression (saga) | Slow / unresponsive | 0.895 | 0.882 | 0.908 | 0.009 | 0.007 | 0.016 | 614 |
| Logistic regression (saga) | Logistic regression (saga) | Freezing / hanging | 0.711 | 0.673 | 0.748 | 0.001 | 0.000 | 0.001 | 150 |
| Logistic regression (saga) | Logistic regression (saga) | Crash / blue screen / restart | 0.841 | 0.804 | 0.873 | 0.001 | 0.001 | 0.004 | 106 |
| Logistic regression (saga) | Logistic regression (saga) | Boot / power | 0.853 | 0.820 | 0.881 | 0.001 | 0.000 | 0.002 | 94 |
| Logistic regression (saga) | Logistic regression (saga) | Disk space / storage | 0.907 | 0.877 | 0.933 | 0.024 | 0.015 | 0.080 | 169 |
| Logistic regression (saga) | Logistic regression (saga) | Driver reinstall | 0.926 | 0.910 | 0.941 | 0.005 | 0.004 | 0.009 | 215 |
| Logistic regression (saga) | Logistic regression (saga) | Wi-Fi | 0.847 | 0.794 | 0.893 | 0.001 | 0.000 | 0.003 | 67 |
| Logistic regression (saga) | Logistic regression (saga) | Battery / charger | 0.931 | 0.875 | 0.973 | 0.000 | 0.000 | 0.001 | 24 |
| Random forest | Random forest | Slow / unresponsive | 0.888 | 0.873 | 0.901 | 0.008 | 0.006 | 0.011 | 614 |
| Random forest | Random forest | Freezing / hanging | 0.733 | 0.701 | 0.764 | 0.000 | 0.000 | 0.009 | 150 |
| Random forest | Random forest | Crash / blue screen / restart | 0.817 | 0.776 | 0.852 | 0.000 | 0.000 | 0.001 | 106 |
| Random forest | Random forest | Boot / power | 0.850 | 0.823 | 0.874 | 0.000 | 0.000 | 0.001 | 94 |
| Random forest | Random forest | Disk space / storage | 0.901 | 0.871 | 0.928 | 0.012 | 0.008 | 0.039 | 169 |
| Random forest | Random forest | Driver reinstall | 0.920 | 0.905 | 0.934 | 0.005 | 0.003 | 0.012 | 215 |
| Random forest | Random forest | Wi-Fi | 0.856 | 0.819 | 0.888 | 0.000 | 0.000 | 0.000 | 67 |
| Random forest | Random forest | Battery / charger | 0.932 | 0.887 | 0.967 | 0.001 | 0.000 | 0.002 | 24 |
| XGBoost (early stopping) | XGBoost (early stopping) | Slow / unresponsive | 0.898 | 0.884 | 0.911 | 0.010 | 0.008 | 0.015 | 614 |
| XGBoost (early stopping) | XGBoost (early stopping) | Freezing / hanging | 0.713 | 0.680 | 0.748 | 0.007 | 0.000 | 0.024 | 150 |
| XGBoost (early stopping) | XGBoost (early stopping) | Crash / blue screen / restart | 0.825 | 0.789 | 0.858 | 0.001 | 0.000 | 0.002 | 106 |
| XGBoost (early stopping) | XGBoost (early stopping) | Boot / power | 0.850 | 0.819 | 0.877 | 0.000 | 0.000 | 0.001 | 94 |
| XGBoost (early stopping) | XGBoost (early stopping) | Disk space / storage | 0.899 | 0.868 | 0.926 | 0.021 | 0.013 | 0.041 | 169 |
| XGBoost (early stopping) | XGBoost (early stopping) | Driver reinstall | 0.931 | 0.917 | 0.945 | 0.008 | 0.005 | 0.014 | 215 |
| XGBoost (early stopping) | XGBoost (early stopping) | Wi-Fi | 0.867 | 0.829 | 0.902 | 0.000 | 0.000 | 0.001 | 67 |
| XGBoost (early stopping) | XGBoost (early stopping) | Battery / charger | 0.917 | 0.883 | 0.950 | 0.000 | 0.000 | 0.000 | 24 |
| LightGBM | LightGBM | Slow / unresponsive | 0.848 | 0.833 | 0.863 | 0.003 | 0.003 | 0.004 | 614 |
| LightGBM | LightGBM | Freezing / hanging | 0.691 | 0.649 | 0.727 | 0.000 | 0.000 | 0.000 | 150 |
| LightGBM | LightGBM | Crash / blue screen / restart | 0.803 | 0.762 | 0.840 | 0.000 | 0.000 | 0.000 | 106 |
| LightGBM | LightGBM | Boot / power | 0.783 | 0.734 | 0.830 | 0.000 | 0.000 | 0.001 | 94 |
| LightGBM | LightGBM | Disk space / storage | 0.836 | 0.794 | 0.877 | 0.002 | 0.001 | 0.003 | 169 |
| LightGBM | LightGBM | Driver reinstall | 0.877 | 0.852 | 0.898 | 0.002 | 0.001 | 0.002 | 215 |
| LightGBM | LightGBM | Wi-Fi | 0.704 | 0.619 | 0.782 | 0.000 | 0.000 | 0.000 | 67 |
| LightGBM | LightGBM | Battery / charger | 0.755 | 0.663 | 0.859 | 0.000 | 0.000 | 0.000 | 24 |
| Multilayer perceptron | Multilayer perceptron | Slow / unresponsive | 0.864 | 0.847 | 0.879 | 0.006 | 0.004 | 0.008 | 614 |
| Multilayer perceptron | Multilayer perceptron | Freezing / hanging | 0.701 | 0.660 | 0.744 | 0.001 | 0.000 | 0.010 | 150 |
| Multilayer perceptron | Multilayer perceptron | Crash / blue screen / restart | 0.807 | 0.760 | 0.849 | 0.001 | 0.001 | 0.020 | 106 |
| Multilayer perceptron | Multilayer perceptron | Boot / power | 0.819 | 0.781 | 0.855 | 0.001 | 0.000 | 0.026 | 94 |
| Multilayer perceptron | Multilayer perceptron | Disk space / storage | 0.847 | 0.809 | 0.882 | 0.020 | 0.009 | 0.052 | 169 |
| Multilayer perceptron | Multilayer perceptron | Driver reinstall | 0.899 | 0.880 | 0.917 | 0.007 | 0.005 | 0.028 | 215 |
| Multilayer perceptron | Multilayer perceptron | Wi-Fi | 0.820 | 0.763 | 0.867 | 0.001 | 0.000 | 0.007 | 67 |
| Multilayer perceptron | Multilayer perceptron | Battery / charger | 0.874 | 0.779 | 0.946 | 0.000 | 0.000 | 0.001 | 24 |
| Event-sequence network stacked into A4 | Event-sequence network stacked into A4 | Slow / unresponsive | 0.898 | 0.884 | 0.911 | 0.011 | 0.008 | 0.019 | 614 |
| Event-sequence network stacked into A4 | Event-sequence network stacked into A4 | Freezing / hanging | 0.718 | 0.684 | 0.751 | 0.001 | 0.000 | 0.008 | 150 |
| Event-sequence network stacked into A4 | Event-sequence network stacked into A4 | Crash / blue screen / restart | 0.838 | 0.803 | 0.868 | 0.000 | 0.000 | 0.001 | 106 |
| Event-sequence network stacked into A4 | Event-sequence network stacked into A4 | Boot / power | 0.849 | 0.816 | 0.879 | 0.000 | 0.000 | 0.001 | 94 |
| Event-sequence network stacked into A4 | Event-sequence network stacked into A4 | Disk space / storage | 0.907 | 0.879 | 0.932 | 0.020 | 0.013 | 0.051 | 169 |
| Event-sequence network stacked into A4 | Event-sequence network stacked into A4 | Driver reinstall | 0.935 | 0.921 | 0.949 | 0.008 | 0.005 | 0.016 | 215 |
| Event-sequence network stacked into A4 | Event-sequence network stacked into A4 | Wi-Fi | 0.869 | 0.835 | 0.902 | 0.000 | 0.000 | 0.001 | 67 |
| Event-sequence network stacked into A4 | Event-sequence network stacked into A4 | Battery / charger | 0.934 | 0.890 | 0.971 | 0.001 | 0.000 | 0.001 | 24 |
| built choice: direct_v1_A4 | built choice: direct_v1_A4 | Slow / unresponsive | 0.900 | 0.887 | 0.913 | 0.011 | 0.008 | 0.019 | 614 |
| built choice: direct_v1_A4 | built choice: direct_v1_A4 | Freezing / hanging | 0.716 | 0.683 | 0.749 | 0.000 | 0.000 | 0.001 | 150 |
| built choice: direct_v1_A4 | built choice: direct_v1_A4 | Crash / blue screen / restart | 0.833 | 0.797 | 0.864 | 0.000 | 0.000 | 0.001 | 106 |
| built choice: direct_v1_A4 | built choice: direct_v1_A4 | Boot / power | 0.849 | 0.817 | 0.877 | 0.000 | 0.000 | 0.001 | 94 |
| built choice: direct_v1_A4 | built choice: direct_v1_A4 | Disk space / storage | 0.910 | 0.883 | 0.934 | 0.028 | 0.016 | 0.062 | 169 |
| built choice: direct_v1_A4 | built choice: direct_v1_A4 | Driver reinstall | 0.936 | 0.923 | 0.949 | 0.008 | 0.006 | 0.019 | 215 |
| built choice: direct_v1_A4 | built choice: direct_v1_A4 | Wi-Fi | 0.868 | 0.834 | 0.899 | 0.000 | 0.000 | 0.001 | 67 |
| built choice: direct_v1_A4 | built choice: direct_v1_A4 | Battery / charger | 0.934 | 0.888 | 0.971 | 0.001 | 0.000 | 0.002 | 24 |

## Part 3b: classifiers, mixed fusion

### Every setting: training-week selection score and validation (not used for choosing)
| algorithm | setting_index | setting | chosen_by_training_weeks | validation_top3_tickets | validation_top3_hours | validation_top1_tickets | validation_alerts_1pct_tickets | validation_alerts_5pct_tickets | validation_roc_auc_mean | note | cv_fold1 | cv_fold2 | cv_fold3 | cv_fold4 | cv_fold5 | cv_top3_tickets | cv_top1_tickets | cv_roc_auc_mean | final_fit_seconds | cv_fit_seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LR | 0 | {'C': 0.001, 'penalty': 'enet0.2', 'class_weight': 'balanced'} | 1 | 1,143 | 85,227 | 725 | 199 | 361 | 0.839 | validation not used for choosing | 481 | 794 | 550 | 555 | 559 | 2,939 | 1,885 | 0.834 | 1,813 | 6,622 |
| LR | 1 | {'C': 10, 'penalty': 'enet0.5', 'class_weight': 'balanced'} | 0 | 1,125 | 82,546 | 686 | 191 | 364 | 0.821 | validation not used for choosing | 479 | 764 | 548 | 538 | 556 | 2,885 | 1,837 | 0.813 | 907 | 3,198 |
| LR | 2 | {'C': 0.1, 'penalty': 'l2', 'class_weight': 'none'} | 0 | 1,139 | 87,521 | 721 | 220 | 372 | 0.833 | validation not used for choosing | 474 | 680 | 552 | 542 | 554 | 2,802 | 1,802 | 0.819 | 296 | 1,236 |
| LR | 3 | {'C': 0.01, 'penalty': 'enet0.5', 'class_weight': 'balanced'} | 0 | 1,144 | 86,368 | 692 | 189 | 362 | 0.834 | validation not used for choosing | 486 | 764 | 547 | 538 | 560 | 2,895 | 1,878 | 0.823 | 1,607 | 5,376 |
| LR | 4 | {'C': 10, 'penalty': 'enet0.2', 'class_weight': 'balanced'} | 0 | 1,120 | 80,766 | 683 | 192 | 363 | 0.821 | validation not used for choosing | 480 | 762 | 548 | 538 | 557 | 2,885 | 1,839 | 0.813 | 992 | 3,246 |
| LR | 5 | {'C': 10, 'penalty': 'l2', 'class_weight': 'balanced'} | 0 | 1,122 | 80,759 | 687 | 196 | 367 | 0.821 | validation not used for choosing | 482 | 764 | 549 | 542 | 557 | 2,894 | 1,843 | 0.813 | 760 | 2,410 |
| LR | 6 | {'C': 10, 'penalty': 'enet0.2', 'class_weight': 'none'} | 0 | 1,143 | 87,137 | 712 | 220 | 366 | 0.833 | validation not used for choosing | 472 | 682 | 551 | 546 | 556 | 2,807 | 1,776 | 0.819 | 416 | 1,726 |
| LR | 7 | {'C': 0.01, 'penalty': 'enet0.5', 'class_weight': 'none'} | 0 | 1,129 | 84,199 | 721 | 201 | 369 | 0.824 | validation not used for choosing | 459 | 665 | 549 | 548 | 550 | 2,771 | 1,750 | 0.779 | 322 | 1,320 |
| RF | 0 | {'n_estimators': 600, 'max_depth': 16, 'min_samples_leaf': 50, 'max_features': 'sqrt', 'class_weight': 'balanced_subsample'} | 0 | 1,136 | 84,007 | 756 | 212 | 381 | 0.840 | validation not used for choosing | 476 | 735 | 547 | 552 | 558 | 2,868 | 1,805 | 0.840 | 38.9 | 142 |
| RF | 1 | {'n_estimators': 300, 'max_depth': 8, 'min_samples_leaf': 20, 'max_features': 0.3, 'class_weight': 'balanced_subsample'} | 1 | 1,136 | 84,917 | 763 | 243 | 386 | 0.828 | validation not used for choosing | 479 | 776 | 545 | 556 | 566 | 2,922 | 1,804 | 0.832 | 34.0 | 123 |
| RF | 2 | {'n_estimators': 600, 'max_depth': 16, 'min_samples_leaf': 5, 'max_features': 0.1, 'class_weight': None} | 0 | 1,137 | 87,180 | 775 | 248 | 423 | 0.835 | validation not used for choosing | 460 | 648 | 544 | 554 | 557 | 2,763 | 1,839 | 0.829 | 39.3 | 134 |
| RF | 3 | {'n_estimators': 300, 'max_depth': 8, 'min_samples_leaf': 5, 'max_features': 0.1, 'class_weight': 'balanced_subsample'} | 0 | 1,129 | 83,526 | 765 | 228 | 368 | 0.826 | validation not used for choosing | 479 | 776 | 553 | 554 | 559 | 2,921 | 1,817 | 0.829 | 21.4 | 78.2 |
| RF | 4 | {'n_estimators': 300, 'max_depth': 16, 'min_samples_leaf': 20, 'max_features': 'sqrt', 'class_weight': 'balanced_subsample'} | 0 | 1,145 | 83,141 | 773 | 231 | 385 | 0.837 | validation not used for choosing | 479 | 730 | 548 | 547 | 563 | 2,867 | 1,828 | 0.837 | 21.9 | 80.3 |
| RF | 5 | {'n_estimators': 600, 'max_depth': None, 'min_samples_leaf': 20, 'max_features': 0.3, 'class_weight': 'balanced_subsample'} | 0 | 1,141 | 86,496 | 759 | 232 | 397 | 0.822 | validation not used for choosing | 465 | 713 | 540 | 542 | 560 | 2,820 | 1,828 | 0.828 | 75.1 | 270 |
| RF | 6 | {'n_estimators': 600, 'max_depth': None, 'min_samples_leaf': 50, 'max_features': 0.3, 'class_weight': None} | 0 | 1,128 | 86,162 | 769 | 247 | 411 | 0.832 | validation not used for choosing | 468 | 663 | 542 | 552 | 567 | 2,792 | 1,854 | 0.826 | 87.4 | 298 |
| RF | 7 | {'n_estimators': 300, 'max_depth': 8, 'min_samples_leaf': 20, 'max_features': 'sqrt', 'class_weight': None} | 0 | 1,149 | 84,800 | 763 | 215 | 390 | 0.840 | validation not used for choosing | 469 | 600 | 555 | 554 | 557 | 2,735 | 1,792 | 0.825 | 16.9 | 60.1 |
| XGB | 0 | {'learning_rate': 0.03, 'max_depth': 5, 'min_child_weight': 10, 'subsample': 0.7, 'colsample_bytree': 0.8, 'reg_lambda': 1} | 0 | 1,091 | 75,961 | 692 | 252 | 348 | 0.821 | validation not used for choosing | 477 | 759 | 533 | 517 | 555 | 2,841 | 1,718 | 0.800 | 39.1 | 160 |
| XGB | 1 | {'learning_rate': 0.1, 'max_depth': 7, 'min_child_weight': 1, 'subsample': 0.9, 'colsample_bytree': 0.5, 'reg_lambda': 1} | 0 | 1,099 | 78,238 | 726 | 185 | 352 | 0.813 | validation not used for choosing | 469 | 819 | 479 | 551 | 556 | 2,874 | 1,700 | 0.780 | 24.8 | 108 |
| XGB | 2 | {'learning_rate': 0.03, 'max_depth': 3, 'min_child_weight': 1, 'subsample': 0.7, 'colsample_bytree': 0.8, 'reg_lambda': 1} | 0 | 1,107 | 83,363 | 720 | 229 | 371 | 0.831 | validation not used for choosing | 477 | 775 | 546 | 560 | 554 | 2,912 | 1,747 | 0.810 | 44.3 | 220 |
| XGB | 3 | {'learning_rate': 0.1, 'max_depth': 3, 'min_child_weight': 1, 'subsample': 0.9, 'colsample_bytree': 0.8, 'reg_lambda': 10} | 0 | 1,116 | 86,041 | 767 | 242 | 380 | 0.825 | validation not used for choosing | 481 | 793 | 540 | 563 | 547 | 2,924 | 1,840 | 0.816 | 32.4 | 127 |
| XGB | 4 | {'learning_rate': 0.1, 'max_depth': 5, 'min_child_weight': 1, 'subsample': 0.9, 'colsample_bytree': 0.5, 'reg_lambda': 1} | 1 | 1,065 | 63,547 | 711 | 232 | 360 | 0.825 | validation not used for choosing | 479 | 807 | 533 | 560 | 555 | 2,934 | 1,856 | 0.808 | 25.2 | 126 |
| XGB | 5 | {'learning_rate': 0.1, 'max_depth': 7, 'min_child_weight': 1, 'subsample': 0.7, 'colsample_bytree': 0.5, 'reg_lambda': 10} | 0 | 1,093 | 73,598 | 714 | 117 | 319 | 0.810 | validation not used for choosing | 475 | 764 | 522 | 539 | 567 | 2,867 | 1,767 | 0.794 | 26.0 | 109 |
| XGB | 6 | {'learning_rate': 0.03, 'max_depth': 5, 'min_child_weight': 1, 'subsample': 0.7, 'colsample_bytree': 0.5, 'reg_lambda': 1} | 0 | 1,124 | 81,208 | 664 | 200 | 307 | 0.822 | validation not used for choosing | 475 | 782 | 534 | 559 | 530 | 2,880 | 1,809 | 0.818 | 26.3 | 164 |
| XGB | 7 | {'learning_rate': 0.1, 'max_depth': 5, 'min_child_weight': 10, 'subsample': 0.9, 'colsample_bytree': 0.8, 'reg_lambda': 1} | 0 | 1,126 | 81,441 | 739 | 259 | 357 | 0.815 | validation not used for choosing | 473 | 743 | 532 | 547 | 561 | 2,856 | 1,797 | 0.809 | 24.6 | 103 |
| LGBM | 0 | {'num_leaves': 31, 'learning_rate': 0.1, 'min_child_samples': 100, 'colsample_bytree': 0.5, 'reg_lambda': 10} | 1 | 1,067 | 68,983 | 727 | 181 | 285 | 0.761 | validation not used for choosing | 472 | 825 | 528 | 535 | 563 | 2,923 | 1,803 | 0.722 | 8.847 | 30.7 |
| LGBM | 1 | {'num_leaves': 15, 'learning_rate': 0.03, 'min_child_samples': 100, 'colsample_bytree': 0.5, 'reg_lambda': 0} | 0 | 1,094 | 78,549 | 622 | 62.0 | 267 | 0.727 | validation not used for choosing | 461 | 811 | 537 | 536 | 512 | 2,857 | 1,748 | 0.722 | 5.715 | 20.7 |
| LGBM | 2 | {'num_leaves': 31, 'learning_rate': 0.1, 'min_child_samples': 20, 'colsample_bytree': 0.8, 'reg_lambda': 0} | 0 | 1,055 | 64,653 | 633 | 92.0 | 301 | 0.638 | validation not used for choosing | 460 | 740 | 527 | 551 | 554 | 2,832 | 1,803 | 0.681 | 5.893 | 21.3 |
| LGBM | 3 | {'num_leaves': 31, 'learning_rate': 0.1, 'min_child_samples': 100, 'colsample_bytree': 0.8, 'reg_lambda': 0} | 0 | 1,102 | 83,172 | 725 | 151 | 352 | 0.667 | validation not used for choosing | 448 | 758 | 502 | 525 | 534 | 2,767 | 1,667 | 0.650 | 6.466 | 21.8 |
| LGBM | 4 | {'num_leaves': 63, 'learning_rate': 0.03, 'min_child_samples': 20, 'colsample_bytree': 0.5, 'reg_lambda': 0} | 0 | 1,070 | 82,551 | 676 | 91.0 | 260 | 0.672 | validation not used for choosing | 445 | 734 | 508 | 558 | 540 | 2,785 | 1,836 | 0.656 | 9.818 | 33.7 |
| LGBM | 5 | {'num_leaves': 63, 'learning_rate': 0.03, 'min_child_samples': 100, 'colsample_bytree': 0.5, 'reg_lambda': 10} | 0 | 1,102 | 72,966 | 694 | 33.0 | 174 | 0.786 | validation not used for choosing | 473 | 830 | 502 | 552 | 492 | 2,849 | 1,534 | 0.755 | 10.5 | 30.3 |
| LGBM | 6 | {'num_leaves': 63, 'learning_rate': 0.03, 'min_child_samples': 20, 'colsample_bytree': 0.8, 'reg_lambda': 0} | 0 | 1,066 | 80,474 | 644 | 94.0 | 275 | 0.665 | validation not used for choosing | 446 | 694 | 534 | 541 | 538 | 2,753 | 1,818 | 0.668 | 7.727 | 32.7 |
| LGBM | 7 | {'num_leaves': 63, 'learning_rate': 0.1, 'min_child_samples': 20, 'colsample_bytree': 0.5, 'reg_lambda': 0} | 0 | 998 | 50,950 | 550 | 109 | 315 | 0.603 | validation not used for choosing | 434 | 806 | 513 | 555 | 550 | 2,858 | 1,737 | 0.615 | 7.015 | 33.7 |
| MLP | 0 | {'hidden': [256, 128], 'alpha': 0.0001, 'learning_rate': 0.0003} | 0 | 1,109 | 84,787 | 719 | 203 | 362 | 0.735 | validation not used for choosing | 458 | 717 | 534 | 536 | 543 | 2,788 | 1,796 | 0.717 | 75.3 | 315 |
| MLP | 1 | {'hidden': [128, 64], 'alpha': 0.0001, 'learning_rate': 0.001} | 0 | 1,118 | 81,105 | 692 | 220 | 323 | 0.777 | validation not used for choosing | 471 | 691 | 546 | 535 | 555 | 2,798 | 1,770 | 0.760 | 29.3 | 126 |
| MLP | 2 | {'hidden': [128, 64], 'alpha': 0.001, 'learning_rate': 0.001} | 0 | 1,121 | 82,202 | 709 | 206 | 360 | 0.777 | validation not used for choosing | 462 | 720 | 548 | 538 | 557 | 2,825 | 1,754 | 0.765 | 27.7 | 125 |
| MLP | 3 | {'hidden': [128, 64], 'alpha': 0.01, 'learning_rate': 0.001} | 0 | 1,101 | 82,327 | 714 | 229 | 352 | 0.775 | validation not used for choosing | 478 | 699 | 546 | 540 | 554 | 2,817 | 1,791 | 0.768 | 34.8 | 137 |
| MLP | 4 | {'hidden': [128], 'alpha': 0.001, 'learning_rate': 0.001} | 0 | 1,099 | 75,428 | 702 | 211 | 355 | 0.781 | validation not used for choosing | 451 | 773 | 551 | 537 | 546 | 2,858 | 1,788 | 0.726 | 27.9 | 115 |
| MLP | 5 | {'hidden': [256, 128], 'alpha': 0.01, 'learning_rate': 0.001} | 1 | 1,127 | 87,794 | 722 | 215 | 350 | 0.798 | validation not used for choosing | 477 | 761 | 547 | 544 | 548 | 2,877 | 1,770 | 0.789 | 73.7 | 316 |
| MLP | 6 | {'hidden': [256, 128], 'alpha': 0.001, 'learning_rate': 0.001} | 0 | 1,105 | 82,746 | 726 | 199 | 370 | 0.798 | validation not used for choosing | 472 | 739 | 538 | 545 | 545 | 2,839 | 1,763 | 0.788 | 85.0 | 324 |
| MLP | 7 | {'hidden': [128], 'alpha': 0.01, 'learning_rate': 0.001} | 0 | 1,101 | 74,046 | 703 | 225 | 351 | 0.783 | validation not used for choosing | 444 | 783 | 549 | 541 | 528 | 2,845 | 1,801 | 0.728 | 26.1 | 111 |

### Main table (chosen settings, with the built choice)
| algorithm | chosen_setting | named top 3 (tickets) | top3 hours | named top 1 (tickets) | top1 hours | alerts 1% tickets | alerts 1% hours | alerts 1% days of warning | alerts 5% tickets | alerts 5% hours | alerts 5% days of warning | ROC-AUC | avg precision | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Logistic regression (saga) | {'C': 0.001, 'penalty': 'enet0.2', 'class_weight': 'balanced'} | 1,143 [1,069, 1,220] | 85,227 | 725 [669, 788] | 42,079 | 199 [167, 231] | 5,378 | 3.895 | 361 [321, 404] | 9,895 | 3.911 | 0.839 | 0.006 | 1,813 |
| Random forest | {'n_estimators': 300, 'max_depth': 8, 'min_samples_leaf': 20, 'max_features': 0.3, 'class_weight': 'balanced_subsample'} | 1,136 [1,062, 1,213] | 84,917 | 763 [702, 826] | 47,001 | 243 [207, 280] | 5,464 | 3.820 | 386 [346, 434] | 13,339 | 3.901 | 0.828 | 0.007 | 34.0 |
| XGBoost (early stopping) | {'learning_rate': 0.1, 'max_depth': 5, 'min_child_weight': 1, 'subsample': 0.9, 'colsample_bytree': 0.5, 'reg_lambda': 1} | 1,065 [994, 1,138] | 63,547 | 711 [654, 768] | 35,981 | 232 [199, 268] | 4,546 | 3.800 | 360 [321, 405] | 11,113 | 3.919 | 0.825 | 0.005 | 25.2 |
| LightGBM | {'num_leaves': 31, 'learning_rate': 0.1, 'min_child_samples': 100, 'colsample_bytree': 0.5, 'reg_lambda': 10} | 1,067 [995, 1,138] | 68,983 | 727 [669, 791] | 36,809 | 181 [150, 214] | 4,395 | 3.874 | 285 [248, 327] | 9,019 | 3.829 | 0.761 | 0.005 | 8.847 |
| Multilayer perceptron | {'hidden': [256, 128], 'alpha': 0.01, 'learning_rate': 0.001} | 1,127 [1,055, 1,203] | 87,794 | 722 [665, 784] | 36,104 | 215 [183, 249] | 3,544 | 3.839 | 350 [310, 393] | 11,005 | 3.948 | 0.798 | 0.010 | 73.7 |
| built choice: mixed_v2_F3 | built choice | 1,139 [1,067, 1,217] | 85,477 | 766 [705, 830] | 49,717 | 232 [197, 266] | 6,760 | 3.793 | 382 [342, 427] | 11,507 | 3.911 | 0.835 | 0.008 |  |

### Right fix and right team (built knowledge graph), tickets and hours
| algorithm | fixtype_named3_right3_tickets | fixtype_named3_right1_tickets | fixtype_named1_right3_tickets | team_named3_right3_tickets | team_named3_right1_tickets | team_named1_right3_tickets | fixtype_named3_right3_hours | team_named3_right3_hours |
|---|---|---|---|---|---|---|---|---|
| Logistic regression (saga) | 311 | 155 | 172 | 454 | 177 | 270 | 8,588 | 15,266 |
| Random forest | 310 | 152 | 184 | 446 | 172 | 292 | 8,720 | 14,627 |
| XGBoost (early stopping) | 290 | 135 | 156 | 431 | 167 | 268 | 6,988 | 14,249 |
| LightGBM | 283 | 125 | 222 | 425 | 175 | 334 | 7,482 | 14,013 |
| Multilayer perceptron | 298 | 146 | 194 | 437 | 174 | 301 | 7,273 | 13,299 |
| built choice: mixed_v2_F3 | 309 | 149 | 203 | 450 | 172 | 319 | 8,288 | 14,571 |

### Paired differences against the built choice: naming
| contrast | issue | group | measure | a_minus_b | lo | hi | scope | algorithm |
|---|---|---|---|---|---|---|---|---|
| Logistic regression (saga) minus built choice: mixed_v2_F3 | TOTAL | top3 | tickets | 4.000 | -16.0 | 26.0 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | TOTAL | top3 | hours | -250 | -4,148 | 3,914 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | tickets | -2.000 | -7.000 | 3.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | hours | -3.941 | -18.7 | 6.352 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | tickets | 2.000 | -3.000 | 7.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | hours | 1,031 | -797 | 3,774 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | tickets | -1.000 | -11.0 | 9.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | hours | -1,632 | -4,329 | 881 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Boot / power | top3 | tickets | -4.000 | -15.0 | 6.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Boot / power | top3 | hours | 784 | -296 | 2,005 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Disk space / storage | top3 | tickets | -3.000 | -10.0 | 5.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Disk space / storage | top3 | hours | -640 | -1,738 | 387 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Driver reinstall | top3 | tickets | 3.000 | -4.000 | 10.0 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Driver reinstall | top3 | hours | 5.355 | -2.408 | 17.7 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Wi-Fi | top3 | tickets | 7.000 | 1.000 | 15.0 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Wi-Fi | top3 | hours | 204 | -144 | 631 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Battery / charger | top3 | tickets | 2.000 | 0.000 | 5.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Battery / charger | top3 | hours | 2.524 | 0.000 | 7.571 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | TOTAL | top1 | tickets | -41.0 | -73.0 | -8.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | TOTAL | top1 | hours | -7,638 | -14,174 | -1,527 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | tickets | 5.000 | -19.0 | 30.0 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | hours | -1,444 | -4,585 | 1,602 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | tickets | -10.0 | -19.0 | -1.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | hours | -7,357 | -12,941 | -2,485 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Boot / power | top1 | tickets | -1.000 | -5.000 | 2.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Boot / power | top1 | hours | -9.671 | -92.9 | 54.2 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Disk space / storage | top1 | tickets | -6.000 | -13.0 | 1.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Disk space / storage | top1 | hours | -142 | -959 | 718 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Driver reinstall | top1 | tickets | -30.0 | -50.0 | -11.0 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Driver reinstall | top1 | hours | 1,204 | -148 | 3,046 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Wi-Fi | top1 | tickets | 1.000 | -2.000 | 5.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Wi-Fi | top1 | hours | 110 | -135 | 432 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | TOTAL | top3 | tickets | 3.000 | -17.0 | 25.0 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | TOTAL | top3 | hours | -1,467 | -4,914 | 1,391 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | tickets | -2.000 | -7.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | hours | -3.941 | -18.7 | 6.352 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | tickets | 1.000 | -3.000 | 6.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | hours | -187 | -922 | 363 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | tickets | -1.000 | -11.0 | 9.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | hours | -1,632 | -4,329 | 881 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Boot / power | top3 | tickets | -4.000 | -15.0 | 6.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Boot / power | top3 | hours | 784 | -296 | 2,005 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Disk space / storage | top3 | tickets | -3.000 | -10.0 | 5.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Disk space / storage | top3 | hours | -640 | -1,738 | 387 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Driver reinstall | top3 | tickets | 3.000 | -4.000 | 10.0 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Driver reinstall | top3 | hours | 5.355 | -2.408 | 17.7 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Wi-Fi | top3 | tickets | 7.000 | 1.000 | 15.0 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Wi-Fi | top3 | hours | 204 | -144 | 631 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Battery / charger | top3 | tickets | 2.000 | 0.000 | 5.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Battery / charger | top3 | hours | 2.524 | 0.000 | 7.571 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | TOTAL | top1 | tickets | -37.0 | -68.0 | -4.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | TOTAL | top1 | hours | -2,854 | -7,219 | 1,635 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | tickets | 5.000 | -19.0 | 30.0 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | hours | -1,444 | -4,585 | 1,602 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | tickets | -6.000 | -14.0 | 2.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | hours | -2,572 | -5,520 | -406 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Boot / power | top1 | tickets | -1.000 | -5.000 | 2.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Boot / power | top1 | hours | -9.671 | -92.9 | 54.2 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Disk space / storage | top1 | tickets | -6.000 | -13.0 | 1.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Disk space / storage | top1 | hours | -142 | -959 | 718 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Driver reinstall | top1 | tickets | -30.0 | -50.0 | -11.0 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Driver reinstall | top1 | hours | 1,204 | -148 | 3,046 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Wi-Fi | top1 | tickets | 1.000 | -2.000 | 5.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Wi-Fi | top1 | hours | 110 | -135 | 432 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Logistic regression (saga) |
| Random forest minus built choice: mixed_v2_F3 | TOTAL | top3 | tickets | -3.000 | -21.0 | 16.0 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | TOTAL | top3 | hours | -560 | -5,808 | 4,562 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | tickets | 0.000 | -3.000 | 3.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | hours | -554 | -1,662 | 0.904 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | tickets | -1.000 | -6.000 | 4.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | hours | -115 | -3,516 | 3,502 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | tickets | 0.000 | -10.0 | 10.0 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | hours | 1,223 | -1,710 | 4,322 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Boot / power | top3 | tickets | -3.000 | -13.0 | 8.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Boot / power | top3 | hours | 611 | -395 | 1,694 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Disk space / storage | top3 | tickets | -1.000 | -7.000 | 6.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Disk space / storage | top3 | hours | -603 | -1,298 | 35.7 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Driver reinstall | top3 | tickets | 4.000 | -5.000 | 12.0 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Driver reinstall | top3 | hours | 3.745 | -0.237 | 8.728 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Wi-Fi | top3 | tickets | -2.000 | -7.000 | 2.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Wi-Fi | top3 | hours | -1,128 | -3,252 | 18.4 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Battery / charger | top3 | tickets | 0.000 | -2.025 | 3.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Battery / charger | top3 | hours | 1.954 | -0.268 | 6.263 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | TOTAL | top1 | tickets | -3.000 | -30.0 | 25.0 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | TOTAL | top1 | hours | -2,716 | -8,722 | 2,622 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | tickets | 44.0 | 23.0 | 65.0 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | hours | -819 | -4,344 | 1,560 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | tickets | 6.000 | -2.000 | 14.0 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | hours | -1,035 | -5,440 | 2,958 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | tickets | -1.000 | -3.000 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | hours | -1,047 | -3,141 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Boot / power | top1 | tickets | -2.000 | -5.000 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Boot / power | top1 | hours | -31.0 | -92.9 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Disk space / storage | top1 | tickets | -5.000 | -9.000 | -1.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Disk space / storage | top1 | hours | -598 | -1,620 | -7.263 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Driver reinstall | top1 | tickets | -44.0 | -63.0 | -27.0 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Driver reinstall | top1 | hours | 865 | -402 | 2,707 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Wi-Fi | top1 | tickets | -1.000 | -3.000 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Wi-Fi | top1 | hours | -51.2 | -154 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | TOTAL | top3 | tickets | -3.000 | -22.0 | 16.0 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | TOTAL | top3 | hours | -575 | -4,923 | 3,299 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | tickets | 0.000 | -3.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | hours | -554 | -1,662 | 0.904 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | tickets | -1.000 | -6.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | hours | -130 | -818 | 384 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | tickets | 0.000 | -10.0 | 10.0 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | hours | 1,223 | -1,710 | 4,322 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Boot / power | top3 | tickets | -3.000 | -13.0 | 8.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Boot / power | top3 | hours | 611 | -395 | 1,694 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Disk space / storage | top3 | tickets | -1.000 | -7.000 | 6.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Disk space / storage | top3 | hours | -603 | -1,298 | 35.7 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Driver reinstall | top3 | tickets | 4.000 | -5.000 | 12.0 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Driver reinstall | top3 | hours | 3.745 | -0.237 | 8.728 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Wi-Fi | top3 | tickets | -2.000 | -7.000 | 2.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Wi-Fi | top3 | hours | -1,128 | -3,252 | 18.4 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Battery / charger | top3 | tickets | 0.000 | -2.025 | 3.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Battery / charger | top3 | hours | 1.954 | -0.268 | 6.263 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | TOTAL | top1 | tickets | -2.000 | -28.0 | 26.0 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | TOTAL | top1 | hours | -1,479 | -6,207 | 2,468 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | tickets | 44.0 | 23.0 | 65.0 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | hours | -819 | -4,344 | 1,560 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | tickets | 7.000 | 0.000 | 15.0 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | hours | 203 | -1,150 | 1,747 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | hours | -1,047 | -3,141 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Boot / power | top1 | tickets | -2.000 | -5.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Boot / power | top1 | hours | -31.0 | -92.9 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Disk space / storage | top1 | tickets | -5.000 | -9.000 | -1.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Disk space / storage | top1 | hours | -598 | -1,620 | -7.263 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Driver reinstall | top1 | tickets | -44.0 | -63.0 | -27.0 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Driver reinstall | top1 | hours | 865 | -402 | 2,707 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Wi-Fi | top1 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Wi-Fi | top1 | hours | -51.2 | -154 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Random forest |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | TOTAL | top3 | tickets | -74.0 | -101 | -47.0 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | TOTAL | top3 | hours | -21,930 | -30,888 | -13,305 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | tickets | -14.0 | -24.0 | -6.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | hours | -1,449 | -3,047 | -304 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | tickets | -38.0 | -50.0 | -26.0 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | hours | -15,069 | -22,903 | -7,311 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | tickets | -4.000 | -14.0 | 6.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | hours | -1,845 | -5,184 | 1,463 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Boot / power | top3 | tickets | -12.0 | -24.0 | -1.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Boot / power | top3 | hours | -311 | -1,500 | 720 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Disk space / storage | top3 | tickets | -19.0 | -28.0 | -11.0 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Disk space / storage | top3 | hours | -2,398 | -3,844 | -1,178 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Driver reinstall | top3 | tickets | 15.0 | 5.000 | 24.0 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Driver reinstall | top3 | hours | 318 | -7.231 | 952 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Wi-Fi | top3 | tickets | -1.000 | -6.000 | 4.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Wi-Fi | top3 | hours | -1,176 | -3,389 | 262 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Battery / charger | top3 | tickets | -1.000 | -3.000 | 0.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Battery / charger | top3 | hours | -0.134 | -0.402 | 0.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | TOTAL | top1 | tickets | -55.0 | -84.0 | -25.0 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | TOTAL | top1 | hours | -13,737 | -21,297 | -6,406 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | tickets | 53.0 | 33.0 | 73.0 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | hours | 198 | -2,988 | 3,719 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | tickets | -35.0 | -47.0 | -25.0 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | hours | -11,682 | -18,220 | -5,815 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | tickets | -1.000 | -3.000 | 0.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | hours | -1,047 | -3,141 | 0.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Boot / power | top1 | tickets | -1.000 | -5.000 | 2.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Boot / power | top1 | hours | 278 | -92.9 | 926 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Disk space / storage | top1 | tickets | -10.0 | -16.0 | -4.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Disk space / storage | top1 | hours | -1,219 | -2,378 | -372 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Driver reinstall | top1 | tickets | -60.0 | -80.0 | -41.0 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Driver reinstall | top1 | hours | -213 | -2,149 | 1,566 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Wi-Fi | top1 | tickets | -1.000 | -3.000 | 0.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Wi-Fi | top1 | hours | -51.2 | -154 | 0.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | TOTAL | top3 | tickets | -65.0 | -92.0 | -39.0 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | TOTAL | top3 | hours | -11,175 | -16,488 | -6,122 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | tickets | -14.0 | -24.0 | -6.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | hours | -1,449 | -3,047 | -304 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | tickets | -29.0 | -40.0 | -18.0 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | hours | -4,314 | -7,178 | -2,062 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | tickets | -4.000 | -14.0 | 6.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | hours | -1,845 | -5,184 | 1,463 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Boot / power | top3 | tickets | -12.0 | -24.0 | -1.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Boot / power | top3 | hours | -311 | -1,500 | 720 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Disk space / storage | top3 | tickets | -19.0 | -28.0 | -11.0 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Disk space / storage | top3 | hours | -2,398 | -3,844 | -1,178 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Driver reinstall | top3 | tickets | 15.0 | 5.000 | 24.0 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Driver reinstall | top3 | hours | 318 | -7.231 | 952 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Wi-Fi | top3 | tickets | -1.000 | -6.000 | 4.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Wi-Fi | top3 | hours | -1,176 | -3,389 | 262 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Battery / charger | top3 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Battery / charger | top3 | hours | -0.134 | -0.402 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | TOTAL | top1 | tickets | -49.0 | -79.0 | -19.0 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | TOTAL | top1 | hours | -6,725 | -12,073 | -1,812 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | tickets | 53.0 | 33.0 | 73.0 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | hours | 198 | -2,988 | 3,719 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | tickets | -29.0 | -41.0 | -19.0 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | hours | -4,670 | -7,670 | -2,016 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | hours | -1,047 | -3,141 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Boot / power | top1 | tickets | -1.000 | -5.000 | 2.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Boot / power | top1 | hours | 278 | -92.9 | 926 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Disk space / storage | top1 | tickets | -10.0 | -16.0 | -4.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Disk space / storage | top1 | hours | -1,219 | -2,378 | -372 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Driver reinstall | top1 | tickets | -60.0 | -80.0 | -41.0 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Driver reinstall | top1 | hours | -213 | -2,149 | 1,566 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Wi-Fi | top1 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Wi-Fi | top1 | hours | -51.2 | -154 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | XGBoost (early stopping) |
| LightGBM minus built choice: mixed_v2_F3 | TOTAL | top3 | tickets | -72.0 | -100 | -46.0 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | TOTAL | top3 | hours | -16,494 | -27,216 | -6,364 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | tickets | 0.000 | -3.000 | 3.000 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | hours | -5.941 | -18.7 | 0.904 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | tickets | -67.0 | -85.0 | -51.0 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | hours | -25,172 | -35,099 | -16,064 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | tickets | 25.0 | 14.0 | 35.0 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | hours | 6,488 | 3,142 | 10,120 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Boot / power | top3 | tickets | -21.0 | -33.0 | -9.000 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Boot / power | top3 | hours | 1,371 | -746 | 4,658 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Disk space / storage | top3 | tickets | 3.000 | -6.000 | 13.0 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Disk space / storage | top3 | hours | 838 | -547 | 2,645 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Driver reinstall | top3 | tickets | -21.0 | -33.0 | -11.0 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Driver reinstall | top3 | hours | -334 | -1,564 | 614 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Wi-Fi | top3 | tickets | 10.0 | 2.975 | 18.0 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Wi-Fi | top3 | hours | 322 | 38.1 | 718 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Battery / charger | top3 | tickets | -1.000 | -3.000 | 0.000 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Battery / charger | top3 | hours | -0.134 | -0.402 | 0.000 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | TOTAL | top1 | tickets | -39.0 | -71.0 | -5.000 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | TOTAL | top1 | hours | -12,909 | -20,630 | -5,834 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | tickets | -11.0 | -33.0 | 12.0 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | hours | 640 | -2,207 | 3,991 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | tickets | -38.0 | -51.0 | -27.0 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | hours | -12,032 | -18,703 | -6,110 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | tickets | -1.000 | -3.000 | 0.000 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | hours | -1,047 | -3,141 | 0.000 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Boot / power | top1 | tickets | 3.000 | -1.000 | 8.000 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Boot / power | top1 | hours | 704 | 21.3 | 1,668 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Disk space / storage | top1 | tickets | -19.0 | -28.0 | -11.0 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Disk space / storage | top1 | hours | -1,486 | -2,765 | -614 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Driver reinstall | top1 | tickets | 26.0 | 8.975 | 44.0 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Driver reinstall | top1 | hours | 197 | -852 | 1,668 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Wi-Fi | top1 | tickets | 1.000 | -3.000 | 6.000 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Wi-Fi | top1 | hours | 116 | -154 | 501 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | TOTAL | top3 | tickets | -59.0 | -86.0 | -32.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | TOTAL | top3 | hours | -1,058 | -8,169 | 5,164 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | tickets | 0.000 | -3.000 | 3.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | hours | -5.941 | -18.7 | 0.904 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | tickets | -54.0 | -70.0 | -40.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | hours | -9,737 | -14,301 | -5,804 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | tickets | 25.0 | 14.0 | 35.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | hours | 6,488 | 3,142 | 10,120 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Boot / power | top3 | tickets | -21.0 | -33.0 | -9.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Boot / power | top3 | hours | 1,371 | -746 | 4,658 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Disk space / storage | top3 | tickets | 3.000 | -6.000 | 13.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Disk space / storage | top3 | hours | 838 | -547 | 2,645 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Driver reinstall | top3 | tickets | -21.0 | -33.0 | -11.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Driver reinstall | top3 | hours | -334 | -1,564 | 614 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Wi-Fi | top3 | tickets | 10.0 | 2.975 | 18.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Wi-Fi | top3 | hours | 322 | 38.1 | 718 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Battery / charger | top3 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Battery / charger | top3 | hours | -0.134 | -0.402 | 0.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | TOTAL | top1 | tickets | -33.0 | -64.0 | 0.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | TOTAL | top1 | hours | -5,896 | -11,396 | -549 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | tickets | -11.0 | -33.0 | 12.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | hours | 640 | -2,207 | 3,991 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | tickets | -32.0 | -44.0 | -21.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | hours | -5,020 | -8,022 | -2,209 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | hours | -1,047 | -3,141 | 0.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Boot / power | top1 | tickets | 3.000 | -1.000 | 8.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Boot / power | top1 | hours | 704 | 21.3 | 1,668 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Disk space / storage | top1 | tickets | -19.0 | -28.0 | -11.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Disk space / storage | top1 | hours | -1,486 | -2,765 | -614 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Driver reinstall | top1 | tickets | 26.0 | 8.975 | 44.0 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Driver reinstall | top1 | hours | 197 | -852 | 1,668 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Wi-Fi | top1 | tickets | 1.000 | -3.000 | 6.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Wi-Fi | top1 | hours | 116 | -154 | 501 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | LightGBM |
| Multilayer perceptron minus built choice: mixed_v2_F3 | TOTAL | top3 | tickets | -12.0 | -36.0 | 12.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | TOTAL | top3 | hours | 2,317 | -3,186 | 7,838 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | tickets | 1.000 | -2.000 | 4.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | hours | 2.799 | -0.151 | 8.246 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | tickets | 1.000 | -4.000 | 7.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | hours | 838 | -1,940 | 4,049 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | tickets | 4.000 | -7.000 | 16.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | hours | 3,531 | -315 | 7,570 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Boot / power | top3 | tickets | -6.000 | -17.0 | 4.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Boot / power | top3 | hours | -497 | -2,661 | 844 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Disk space / storage | top3 | tickets | -19.0 | -29.0 | -9.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Disk space / storage | top3 | hours | -2,178 | -3,622 | -985 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Driver reinstall | top3 | tickets | -3.000 | -13.0 | 6.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Driver reinstall | top3 | hours | -183 | -558 | 6.654 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Wi-Fi | top3 | tickets | 10.0 | 2.000 | 19.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Wi-Fi | top3 | hours | 803 | -22.7 | 1,933 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Battery / charger | top3 | tickets | 0.000 | -3.000 | 3.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Battery / charger | top3 | hours | 0.302 | -0.268 | 1.308 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | TOTAL | top1 | tickets | -44.0 | -76.0 | -10.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | TOTAL | top1 | hours | -13,613 | -21,019 | -6,744 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | tickets | 15.0 | -8.000 | 40.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | hours | 1,423 | -1,181 | 4,461 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | tickets | -37.0 | -51.0 | -25.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | hours | -12,017 | -18,692 | -6,095 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | tickets | -1.000 | -3.000 | 0.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | hours | -1,047 | -3,141 | 0.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Boot / power | top1 | tickets | -2.000 | -5.000 | 0.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Boot / power | top1 | hours | -31.0 | -92.9 | 0.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Disk space / storage | top1 | tickets | -9.000 | -15.0 | -3.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Disk space / storage | top1 | hours | -1,024 | -2,178 | -176 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Driver reinstall | top1 | tickets | -9.000 | -30.0 | 12.0 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Driver reinstall | top1 | hours | -865 | -2,533 | 127 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Wi-Fi | top1 | tickets | -1.000 | -3.000 | 0.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Wi-Fi | top1 | hours | -51.2 | -154 | 0.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | TOTAL | top3 | tickets | -13.0 | -37.0 | 11.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | TOTAL | top3 | hours | 1,100 | -3,824 | 5,729 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | tickets | 1.000 | -2.000 | 4.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Slow / unresponsive | top3 | hours | 2.799 | -0.151 | 8.246 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | tickets | 0.000 | -5.000 | 5.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Freezing / hanging | top3 | hours | -379 | -2,365 | 975 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | tickets | 4.000 | -7.000 | 16.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top3 | hours | 3,531 | -315 | 7,570 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Boot / power | top3 | tickets | -6.000 | -17.0 | 4.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Boot / power | top3 | hours | -497 | -2,661 | 844 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Disk space / storage | top3 | tickets | -19.0 | -29.0 | -9.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Disk space / storage | top3 | hours | -2,178 | -3,622 | -985 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Driver reinstall | top3 | tickets | -3.000 | -13.0 | 6.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Driver reinstall | top3 | hours | -183 | -558 | 6.654 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Wi-Fi | top3 | tickets | 10.0 | 2.000 | 19.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Wi-Fi | top3 | hours | 803 | -22.7 | 1,933 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Battery / charger | top3 | tickets | 0.000 | -3.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Battery / charger | top3 | hours | 0.302 | -0.268 | 1.308 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | TOTAL | top1 | tickets | -38.0 | -71.0 | -4.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | TOTAL | top1 | hours | -6,601 | -11,464 | -1,721 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | tickets | 15.0 | -8.000 | 40.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Slow / unresponsive | top1 | hours | 1,423 | -1,181 | 4,461 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | tickets | -31.0 | -44.0 | -20.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Freezing / hanging | top1 | hours | -5,005 | -8,022 | -2,207 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Crash / blue screen / restart | top1 | hours | -1,047 | -3,141 | 0.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Boot / power | top1 | tickets | -2.000 | -5.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Boot / power | top1 | hours | -31.0 | -92.9 | 0.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Disk space / storage | top1 | tickets | -9.000 | -15.0 | -3.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Disk space / storage | top1 | hours | -1,024 | -2,178 | -176 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Driver reinstall | top1 | tickets | -9.000 | -30.0 | 12.0 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Driver reinstall | top1 | hours | -865 | -2,533 | 127 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Wi-Fi | top1 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Wi-Fi | top1 | hours | -51.2 | -154 | 0.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Multilayer perceptron |

### Paired differences against the built choice: alerts
| contrast | flag_share_pct | measure | difference | lo | hi | algorithm |
|---|---|---|---|---|---|---|
| Logistic regression (saga) minus built choice: mixed_v2_F3 | 1.000 | tickets | -33.0 | -52.0 | -14.0 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | 1.000 | hours | -1,382 | -3,073 | 21.8 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | 5.000 | tickets | -21.0 | -50.0 | 5.000 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | 5.000 | hours | -1,612 | -4,375 | 578 | Logistic regression (saga) |
| Random forest minus built choice: mixed_v2_F3 | 1.000 | tickets | 11.0 | -12.0 | 34.0 | Random forest |
| Random forest minus built choice: mixed_v2_F3 | 1.000 | hours | -1,296 | -3,416 | 653 | Random forest |
| Random forest minus built choice: mixed_v2_F3 | 5.000 | tickets | 4.000 | -22.0 | 31.0 | Random forest |
| Random forest minus built choice: mixed_v2_F3 | 5.000 | hours | 1,832 | -1,118 | 5,462 | Random forest |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | 1.000 | tickets | 0.000 | -24.0 | 23.0 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | 1.000 | hours | -2,214 | -3,631 | -997 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | 5.000 | tickets | -22.0 | -48.0 | 3.025 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | 5.000 | hours | -394 | -2,960 | 2,274 | XGBoost (early stopping) |
| LightGBM minus built choice: mixed_v2_F3 | 1.000 | tickets | -51.0 | -77.0 | -24.0 | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | 1.000 | hours | -2,364 | -4,698 | -85.4 | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | 5.000 | tickets | -97.0 | -130 | -64.0 | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | 5.000 | hours | -2,488 | -5,523 | 324 | LightGBM |
| Multilayer perceptron minus built choice: mixed_v2_F3 | 1.000 | tickets | -17.0 | -40.0 | 5.000 | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | 1.000 | hours | -3,216 | -5,896 | -866 | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | 5.000 | tickets | -32.0 | -64.0 | -2.000 | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | 5.000 | hours | -502 | -3,090 | 2,161 | Multilayer perceptron |

### Paired differences against the built choice: right fix
| contrast | target | right_in_top3_tickets_difference | lo | hi | hours_difference | hours_lo | hours_hi | algorithm |
|---|---|---|---|---|---|---|---|---|
| Logistic regression (saga) minus built choice: mixed_v2_F3 | fixtype | 2.000 | -9.000 | 13.0 | 300 | -398 | 1,111 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | team | 4.000 | -10.0 | 18.0 | 695 | -175 | 1,761 | Logistic regression (saga) |
| Random forest minus built choice: mixed_v2_F3 | fixtype | 1.000 | -8.000 | 11.0 | 432 | -536 | 1,679 | Random forest |
| Random forest minus built choice: mixed_v2_F3 | team | -4.000 | -16.0 | 8.000 | 55.7 | -1,068 | 1,352 | Random forest |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | fixtype | -19.0 | -33.0 | -7.000 | -1,300 | -2,985 | 237 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | team | -19.0 | -35.0 | -4.000 | -322 | -2,005 | 1,390 | XGBoost (early stopping) |
| LightGBM minus built choice: mixed_v2_F3 | fixtype | -26.0 | -43.0 | -8.000 | -806 | -2,057 | 359 | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | team | -25.0 | -43.0 | -6.975 | -558 | -1,873 | 774 | LightGBM |
| Multilayer perceptron minus built choice: mixed_v2_F3 | fixtype | -11.0 | -24.0 | 3.000 | -1,015 | -2,145 | 45.7 | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | team | -13.0 | -29.0 | 4.000 | -1,272 | -2,715 | 88.0 | Multilayer perceptron |

### Paired differences against the built choice: ROC-AUC
| contrast | issue | roc_auc_diff | lo | hi | algorithm |
|---|---|---|---|---|---|
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Slow | -0.005 | -0.010 | -0.000 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Freezing | 0.007 | -0.018 | 0.033 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Crash | 0.015 | -0.007 | 0.037 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Boot | 0.002 | -0.037 | 0.035 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Disk | -0.010 | -0.028 | 0.008 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Driver | -0.010 | -0.017 | -0.002 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Wi-Fi | 0.013 | -0.004 | 0.030 | Logistic regression (saga) |
| Logistic regression (saga) minus built choice: mixed_v2_F3 | Battery | 0.023 | 0.003 | 0.043 | Logistic regression (saga) |
| Random forest minus built choice: mixed_v2_F3 | Slow | 0.005 | 0.000 | 0.010 | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Freezing | -0.005 | -0.027 | 0.015 | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Crash | -0.005 | -0.027 | 0.020 | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Boot | 0.005 | -0.008 | 0.019 | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Disk | 0.005 | -0.010 | 0.018 | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Driver | -0.030 | -0.038 | -0.022 | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Wi-Fi | -0.012 | -0.026 | 0.003 | Random forest |
| Random forest minus built choice: mixed_v2_F3 | Battery | -0.020 | -0.037 | -0.003 | Random forest |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Slow | -0.001 | -0.007 | 0.004 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Freezing | -0.023 | -0.058 | 0.013 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Crash | -0.027 | -0.047 | -0.005 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Boot | -0.013 | -0.034 | 0.008 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Disk | -0.005 | -0.016 | 0.008 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Driver | -0.003 | -0.009 | 0.002 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Wi-Fi | -0.009 | -0.022 | 0.006 | XGBoost (early stopping) |
| XGBoost (early stopping) minus built choice: mixed_v2_F3 | Battery | 0.003 | -0.031 | 0.033 | XGBoost (early stopping) |
| LightGBM minus built choice: mixed_v2_F3 | Slow | -0.051 | -0.060 | -0.043 | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Freezing | -0.266 | -0.319 | -0.207 | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Crash | -0.012 | -0.037 | 0.015 | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Boot | -0.057 | -0.090 | -0.024 | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Disk | -0.053 | -0.094 | -0.018 | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Driver | -0.008 | -0.018 | 0.001 | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Wi-Fi | -0.018 | -0.047 | 0.009 | LightGBM |
| LightGBM minus built choice: mixed_v2_F3 | Battery | -0.122 | -0.155 | -0.093 | LightGBM |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Slow | -0.023 | -0.036 | -0.012 | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Freezing | -0.088 | -0.135 | -0.036 | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Crash | -0.014 | -0.053 | 0.022 | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Boot | -0.030 | -0.080 | 0.015 | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Disk | -0.004 | -0.032 | 0.022 | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Driver | -0.019 | -0.033 | -0.004 | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Wi-Fi | -0.010 | -0.036 | 0.016 | Multilayer perceptron |
| Multilayer perceptron minus built choice: mixed_v2_F3 | Battery | -0.103 | -0.238 | 0.005 | Multilayer perceptron |

### Paired differences between every two algorithms
| a | b | group | measure | a_minus_b | lo | hi |
|---|---|---|---|---|---|---|
| Logistic regression (saga) | Random forest | top3 | tickets | 7.000 | -14.0 | 27.0 |
| Logistic regression (saga) | Random forest | top3 | hours | 310 | -4,646 | 5,594 |
| Logistic regression (saga) | Random forest | top1 | tickets | -38.0 | -63.0 | -13.0 |
| Logistic regression (saga) | Random forest | top1 | hours | -4,922 | -11,555 | 1,939 |
| Logistic regression (saga) | Random forest | alerts 1% | tickets | -44.0 | -64.0 | -24.0 |
| Logistic regression (saga) | Random forest | alerts 1% | hours | -85.8 | -1,478 | 1,261 |
| Logistic regression (saga) | Random forest | alerts 5% | tickets | -25.0 | -52.0 | -1.000 |
| Logistic regression (saga) | Random forest | alerts 5% | hours | -3,444 | -7,471 | 227 |
| Logistic regression (saga) | XGBoost (early stopping) | top3 | tickets | 78.0 | 53.0 | 106 |
| Logistic regression (saga) | XGBoost (early stopping) | top3 | hours | 21,680 | 13,750 | 30,273 |
| Logistic regression (saga) | XGBoost (early stopping) | top1 | tickets | 14.0 | -15.0 | 40.0 |
| Logistic regression (saga) | XGBoost (early stopping) | top1 | hours | 6,099 | 815 | 11,449 |
| Logistic regression (saga) | XGBoost (early stopping) | alerts 1% | tickets | -33.0 | -55.0 | -11.0 |
| Logistic regression (saga) | XGBoost (early stopping) | alerts 1% | hours | 832 | -964 | 2,211 |
| Logistic regression (saga) | XGBoost (early stopping) | alerts 5% | tickets | 1.000 | -24.0 | 25.0 |
| Logistic regression (saga) | XGBoost (early stopping) | alerts 5% | hours | -1,218 | -4,384 | 1,434 |
| Logistic regression (saga) | LightGBM | top3 | tickets | 76.0 | 49.0 | 107 |
| Logistic regression (saga) | LightGBM | top3 | hours | 16,244 | 6,256 | 26,711 |
| Logistic regression (saga) | LightGBM | top1 | tickets | -2.000 | -39.0 | 35.0 |
| Logistic regression (saga) | LightGBM | top1 | hours | 5,270 | -60.7 | 10,458 |
| Logistic regression (saga) | LightGBM | alerts 1% | tickets | 18.0 | -12.0 | 47.0 |
| Logistic regression (saga) | LightGBM | alerts 1% | hours | 983 | -1,549 | 3,530 |
| Logistic regression (saga) | LightGBM | alerts 5% | tickets | 76.0 | 36.0 | 114 |
| Logistic regression (saga) | LightGBM | alerts 5% | hours | 876 | -2,046 | 3,647 |
| Logistic regression (saga) | Multilayer perceptron | top3 | tickets | 16.0 | -5.000 | 38.0 |
| Logistic regression (saga) | Multilayer perceptron | top3 | hours | -2,567 | -7,252 | 2,213 |
| Logistic regression (saga) | Multilayer perceptron | top1 | tickets | 3.000 | -30.0 | 35.0 |
| Logistic regression (saga) | Multilayer perceptron | top1 | hours | 5,975 | 709 | 11,375 |
| Logistic regression (saga) | Multilayer perceptron | alerts 1% | tickets | -16.0 | -37.0 | 5.000 |
| Logistic regression (saga) | Multilayer perceptron | alerts 1% | hours | 1,834 | -116 | 4,232 |
| Logistic regression (saga) | Multilayer perceptron | alerts 5% | tickets | 11.0 | -21.0 | 46.0 |
| Logistic regression (saga) | Multilayer perceptron | alerts 5% | hours | -1,109 | -4,386 | 1,857 |
| Random forest | XGBoost (early stopping) | top3 | tickets | 71.0 | 45.0 | 98.0 |
| Random forest | XGBoost (early stopping) | top3 | hours | 21,370 | 13,525 | 30,095 |
| Random forest | XGBoost (early stopping) | top1 | tickets | 52.0 | 30.0 | 75.0 |
| Random forest | XGBoost (early stopping) | top1 | hours | 11,020 | 4,120 | 18,117 |
| Random forest | XGBoost (early stopping) | alerts 1% | tickets | 11.0 | -7.000 | 28.0 |
| Random forest | XGBoost (early stopping) | alerts 1% | hours | 918 | -1,060 | 2,751 |
| Random forest | XGBoost (early stopping) | alerts 5% | tickets | 26.0 | 6.000 | 47.0 |
| Random forest | XGBoost (early stopping) | alerts 5% | hours | 2,226 | -414 | 5,587 |
| Random forest | LightGBM | top3 | tickets | 69.0 | 41.0 | 98.0 |
| Random forest | LightGBM | top3 | hours | 15,934 | 5,575 | 26,502 |
| Random forest | LightGBM | top1 | tickets | 36.0 | 1.000 | 72.0 |
| Random forest | LightGBM | top1 | hours | 10,192 | 3,336 | 17,367 |
| Random forest | LightGBM | alerts 1% | tickets | 62.0 | 28.0 | 96.0 |
| Random forest | LightGBM | alerts 1% | hours | 1,069 | -1,716 | 3,833 |
| Random forest | LightGBM | alerts 5% | tickets | 101 | 63.0 | 140 |
| Random forest | LightGBM | alerts 5% | hours | 4,320 | 319 | 8,601 |
| Random forest | Multilayer perceptron | top3 | tickets | 9.000 | -13.0 | 32.0 |
| Random forest | Multilayer perceptron | top3 | hours | -2,877 | -8,698 | 2,479 |
| Random forest | Multilayer perceptron | top1 | tickets | 41.0 | 9.000 | 72.0 |
| Random forest | Multilayer perceptron | top1 | hours | 10,897 | 3,875 | 17,935 |
| Random forest | Multilayer perceptron | alerts 1% | tickets | 28.0 | 6.000 | 52.0 |
| Random forest | Multilayer perceptron | alerts 1% | hours | 1,920 | 253 | 4,045 |
| Random forest | Multilayer perceptron | alerts 5% | tickets | 36.0 | 6.000 | 67.0 |
| Random forest | Multilayer perceptron | alerts 5% | hours | 2,335 | -839 | 6,026 |
| XGBoost (early stopping) | LightGBM | top3 | tickets | -2.000 | -31.0 | 27.0 |
| XGBoost (early stopping) | LightGBM | top3 | hours | -5,436 | -13,498 | 3,129 |
| XGBoost (early stopping) | LightGBM | top1 | tickets | -16.0 | -49.0 | 17.0 |
| XGBoost (early stopping) | LightGBM | top1 | hours | -828 | -4,379 | 2,420 |
| XGBoost (early stopping) | LightGBM | alerts 1% | tickets | 51.0 | 18.0 | 85.0 |
| XGBoost (early stopping) | LightGBM | alerts 1% | hours | 151 | -1,966 | 2,253 |
| XGBoost (early stopping) | LightGBM | alerts 5% | tickets | 75.0 | 37.0 | 113 |
| XGBoost (early stopping) | LightGBM | alerts 5% | hours | 2,094 | -1,390 | 5,859 |
| XGBoost (early stopping) | Multilayer perceptron | top3 | tickets | -62.0 | -89.0 | -36.0 |
| XGBoost (early stopping) | Multilayer perceptron | top3 | hours | -24,247 | -33,735 | -15,049 |
| XGBoost (early stopping) | Multilayer perceptron | top1 | tickets | -11.0 | -39.0 | 15.0 |
| XGBoost (early stopping) | Multilayer perceptron | top1 | hours | -124 | -3,231 | 2,925 |
| XGBoost (early stopping) | Multilayer perceptron | alerts 1% | tickets | 17.0 | -5.000 | 43.0 |
| XGBoost (early stopping) | Multilayer perceptron | alerts 1% | hours | 1,002 | -1,180 | 3,781 |
| XGBoost (early stopping) | Multilayer perceptron | alerts 5% | tickets | 10.0 | -20.0 | 41.0 |
| XGBoost (early stopping) | Multilayer perceptron | alerts 5% | hours | 109 | -2,777 | 3,299 |
| LightGBM | Multilayer perceptron | top3 | tickets | -60.0 | -90.0 | -33.0 |
| LightGBM | Multilayer perceptron | top3 | hours | -18,811 | -28,993 | -8,784 |
| LightGBM | Multilayer perceptron | top1 | tickets | 5.000 | -23.0 | 34.0 |
| LightGBM | Multilayer perceptron | top1 | hours | 704 | -2,552 | 4,099 |
| LightGBM | Multilayer perceptron | alerts 1% | tickets | -34.0 | -62.0 | -7.000 |
| LightGBM | Multilayer perceptron | alerts 1% | hours | 851 | -1,502 | 3,638 |
| LightGBM | Multilayer perceptron | alerts 5% | tickets | -65.0 | -96.0 | -33.0 |
| LightGBM | Multilayer perceptron | alerts 5% | hours | -1,986 | -5,829 | 1,547 |

### Early warning by budget
| algorithm | method | flag_share_pct | pcs_flagged | tickets_caught | tickets_scorable | share_of_tickets | tickets_caught_lo | tickets_caught_hi | hours_caught | hours_total | hours_caught_lo | hours_caught_hi | share_of_hours | lift_tickets | lift_hours | caught_new | tickets_new | caught_followup | tickets_followup | median_warning_days | ranking |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Logistic regression (saga) | Logistic regression (saga) | 1.000 | 14,442 | 199 | 1,359 | 0.146 | 167 | 231 | 5,378 | 108,181 | 3,352 | 7,731 | 0.050 | 107 | 36.2 | 156 | 1,259 | 43.0 | 100 | 3.895 | probability |
| Logistic regression (saga) | Logistic regression (saga) | 5.000 | 72,209 | 361 | 1,359 | 0.266 | 321 | 404 | 9,895 | 108,181 | 6,966 | 13,147 | 0.091 | 38.7 | 13.3 | 307 | 1,259 | 54.0 | 100 | 3.911 | probability |
| Random forest | Random forest | 1.000 | 14,442 | 243 | 1,359 | 0.179 | 207 | 280 | 5,464 | 108,181 | 3,473 | 7,793 | 0.051 | 130 | 36.7 | 198 | 1,259 | 45.0 | 100 | 3.820 | probability |
| Random forest | Random forest | 5.000 | 72,209 | 386 | 1,359 | 0.284 | 346 | 434 | 13,339 | 108,181 | 9,166 | 17,952 | 0.123 | 41.4 | 17.9 | 329 | 1,259 | 57.0 | 100 | 3.901 | probability |
| XGBoost (early stopping) | XGBoost (early stopping) | 1.000 | 14,442 | 232 | 1,359 | 0.171 | 199 | 268 | 4,546 | 108,181 | 2,454 | 7,137 | 0.042 | 124 | 30.6 | 191 | 1,259 | 41.0 | 100 | 3.800 | probability |
| XGBoost (early stopping) | XGBoost (early stopping) | 5.000 | 72,209 | 360 | 1,359 | 0.265 | 321 | 405 | 11,113 | 108,181 | 7,733 | 15,075 | 0.103 | 38.6 | 14.9 | 309 | 1,259 | 51.0 | 100 | 3.919 | probability |
| LightGBM | LightGBM | 1.000 | 14,442 | 181 | 1,359 | 0.133 | 150 | 214 | 4,395 | 108,181 | 2,226 | 6,911 | 0.041 | 97.1 | 29.5 | 148 | 1,259 | 33.0 | 100 | 3.874 | probability |
| LightGBM | LightGBM | 5.000 | 72,209 | 285 | 1,359 | 0.210 | 248 | 327 | 9,019 | 108,181 | 6,106 | 12,374 | 0.083 | 30.6 | 12.1 | 239 | 1,259 | 46.0 | 100 | 3.829 | probability |
| Multilayer perceptron | Multilayer perceptron | 1.000 | 14,442 | 215 | 1,359 | 0.158 | 183 | 249 | 3,544 | 108,181 | 2,300 | 4,934 | 0.033 | 115 | 23.8 | 173 | 1,259 | 42.0 | 100 | 3.839 | probability |
| Multilayer perceptron | Multilayer perceptron | 5.000 | 72,209 | 350 | 1,359 | 0.258 | 310 | 393 | 11,005 | 108,181 | 8,048 | 14,656 | 0.102 | 37.5 | 14.8 | 296 | 1,259 | 54.0 | 100 | 3.948 | probability |
| built choice: mixed_v2_F3 | built choice: mixed_v2_F3 | 1.000 | 14,442 | 232 | 1,359 | 0.171 | 197 | 266 | 6,760 | 108,181 | 4,285 | 9,635 | 0.062 | 124 | 45.4 | 184 | 1,259 | 48.0 | 100 | 3.793 | probability |
| built choice: mixed_v2_F3 | built choice: mixed_v2_F3 | 5.000 | 72,209 | 382 | 1,359 | 0.281 | 342 | 427 | 11,507 | 108,181 | 7,922 | 15,327 | 0.106 | 41.0 | 15.5 | 321 | 1,259 | 61.0 | 100 | 3.911 | probability |

### ROC-AUC and average precision per issue
| algorithm | method | issue | roc_auc | roc_auc_lo | roc_auc_hi | average_precision | ap_lo | ap_hi | positive_rows |
|---|---|---|---|---|---|---|---|---|---|
| Logistic regression (saga) | Logistic regression (saga) | Slow / unresponsive | 0.863 | 0.847 | 0.877 | 0.007 | 0.005 | 0.014 | 614 |
| Logistic regression (saga) | Logistic regression (saga) | Freezing / hanging | 0.682 | 0.640 | 0.722 | 0.001 | 0.000 | 0.014 | 150 |
| Logistic regression (saga) | Logistic regression (saga) | Crash / blue screen / restart | 0.789 | 0.739 | 0.832 | 0.001 | 0.000 | 0.004 | 106 |
| Logistic regression (saga) | Logistic regression (saga) | Boot / power | 0.832 | 0.792 | 0.869 | 0.001 | 0.000 | 0.003 | 94 |
| Logistic regression (saga) | Logistic regression (saga) | Disk space / storage | 0.852 | 0.817 | 0.883 | 0.035 | 0.016 | 0.084 | 169 |
| Logistic regression (saga) | Logistic regression (saga) | Driver reinstall | 0.913 | 0.895 | 0.930 | 0.003 | 0.002 | 0.006 | 215 |
| Logistic regression (saga) | Logistic regression (saga) | Wi-Fi | 0.846 | 0.805 | 0.881 | 0.001 | 0.000 | 0.007 | 67 |
| Logistic regression (saga) | Logistic regression (saga) | Battery / charger | 0.935 | 0.907 | 0.962 | 0.000 | 0.000 | 0.002 | 24 |
| Random forest | Random forest | Slow / unresponsive | 0.873 | 0.859 | 0.886 | 0.009 | 0.007 | 0.013 | 614 |
| Random forest | Random forest | Freezing / hanging | 0.670 | 0.629 | 0.707 | 0.007 | 0.000 | 0.026 | 150 |
| Random forest | Random forest | Crash / blue screen / restart | 0.769 | 0.720 | 0.813 | 0.010 | 0.000 | 0.032 | 106 |
| Random forest | Random forest | Boot / power | 0.836 | 0.807 | 0.863 | 0.000 | 0.000 | 0.000 | 94 |
| Random forest | Random forest | Disk space / storage | 0.867 | 0.830 | 0.898 | 0.026 | 0.013 | 0.062 | 169 |
| Random forest | Random forest | Driver reinstall | 0.893 | 0.876 | 0.908 | 0.002 | 0.001 | 0.003 | 215 |
| Random forest | Random forest | Wi-Fi | 0.821 | 0.779 | 0.858 | 0.000 | 0.000 | 0.000 | 67 |
| Random forest | Random forest | Battery / charger | 0.893 | 0.860 | 0.927 | 0.000 | 0.000 | 0.000 | 24 |
| XGBoost (early stopping) | XGBoost (early stopping) | Slow / unresponsive | 0.867 | 0.853 | 0.881 | 0.008 | 0.006 | 0.014 | 614 |
| XGBoost (early stopping) | XGBoost (early stopping) | Freezing / hanging | 0.652 | 0.611 | 0.690 | 0.000 | 0.000 | 0.002 | 150 |
| XGBoost (early stopping) | XGBoost (early stopping) | Crash / blue screen / restart | 0.747 | 0.693 | 0.796 | 0.000 | 0.000 | 0.000 | 106 |
| XGBoost (early stopping) | XGBoost (early stopping) | Boot / power | 0.818 | 0.773 | 0.856 | 0.000 | 0.000 | 0.001 | 94 |
| XGBoost (early stopping) | XGBoost (early stopping) | Disk space / storage | 0.857 | 0.821 | 0.889 | 0.020 | 0.012 | 0.038 | 169 |
| XGBoost (early stopping) | XGBoost (early stopping) | Driver reinstall | 0.919 | 0.902 | 0.936 | 0.010 | 0.003 | 0.022 | 215 |
| XGBoost (early stopping) | XGBoost (early stopping) | Wi-Fi | 0.825 | 0.786 | 0.859 | 0.000 | 0.000 | 0.001 | 67 |
| XGBoost (early stopping) | XGBoost (early stopping) | Battery / charger | 0.915 | 0.893 | 0.939 | 0.000 | 0.000 | 0.000 | 24 |
| LightGBM | LightGBM | Slow / unresponsive | 0.816 | 0.802 | 0.830 | 0.002 | 0.002 | 0.002 | 614 |
| LightGBM | LightGBM | Freezing / hanging | 0.409 | 0.383 | 0.437 | 0.000 | 0.000 | 0.000 | 150 |
| LightGBM | LightGBM | Crash / blue screen / restart | 0.762 | 0.718 | 0.802 | 0.000 | 0.000 | 0.000 | 106 |
| LightGBM | LightGBM | Boot / power | 0.773 | 0.738 | 0.804 | 0.000 | 0.000 | 0.000 | 94 |
| LightGBM | LightGBM | Disk space / storage | 0.809 | 0.762 | 0.850 | 0.011 | 0.007 | 0.028 | 169 |
| LightGBM | LightGBM | Driver reinstall | 0.914 | 0.895 | 0.933 | 0.014 | 0.006 | 0.041 | 215 |
| LightGBM | LightGBM | Wi-Fi | 0.815 | 0.769 | 0.861 | 0.015 | 0.000 | 0.049 | 67 |
| LightGBM | LightGBM | Battery / charger | 0.790 | 0.745 | 0.835 | 0.000 | 0.000 | 0.000 | 24 |
| Multilayer perceptron | Multilayer perceptron | Slow / unresponsive | 0.845 | 0.827 | 0.859 | 0.007 | 0.005 | 0.015 | 614 |
| Multilayer perceptron | Multilayer perceptron | Freezing / hanging | 0.587 | 0.541 | 0.633 | 0.000 | 0.000 | 0.001 | 150 |
| Multilayer perceptron | Multilayer perceptron | Crash / blue screen / restart | 0.760 | 0.708 | 0.808 | 0.000 | 0.000 | 0.001 | 106 |
| Multilayer perceptron | Multilayer perceptron | Boot / power | 0.800 | 0.745 | 0.848 | 0.000 | 0.000 | 0.001 | 94 |
| Multilayer perceptron | Multilayer perceptron | Disk space / storage | 0.858 | 0.822 | 0.891 | 0.062 | 0.025 | 0.134 | 169 |
| Multilayer perceptron | Multilayer perceptron | Driver reinstall | 0.904 | 0.885 | 0.923 | 0.005 | 0.003 | 0.012 | 215 |
| Multilayer perceptron | Multilayer perceptron | Wi-Fi | 0.824 | 0.775 | 0.866 | 0.000 | 0.000 | 0.003 | 67 |
| Multilayer perceptron | Multilayer perceptron | Battery / charger | 0.809 | 0.684 | 0.917 | 0.000 | 0.000 | 0.000 | 24 |
| built choice: mixed_v2_F3 | built choice: mixed_v2_F3 | Slow / unresponsive | 0.868 | 0.854 | 0.882 | 0.010 | 0.007 | 0.016 | 614 |
| built choice: mixed_v2_F3 | built choice: mixed_v2_F3 | Freezing / hanging | 0.675 | 0.633 | 0.713 | 0.001 | 0.000 | 0.015 | 150 |
| built choice: mixed_v2_F3 | built choice: mixed_v2_F3 | Crash / blue screen / restart | 0.774 | 0.724 | 0.819 | 0.001 | 0.000 | 0.019 | 106 |
| built choice: mixed_v2_F3 | built choice: mixed_v2_F3 | Boot / power | 0.831 | 0.795 | 0.864 | 0.000 | 0.000 | 0.001 | 94 |
| built choice: mixed_v2_F3 | built choice: mixed_v2_F3 | Disk space / storage | 0.862 | 0.824 | 0.894 | 0.031 | 0.017 | 0.089 | 169 |
| built choice: mixed_v2_F3 | built choice: mixed_v2_F3 | Driver reinstall | 0.922 | 0.904 | 0.940 | 0.017 | 0.006 | 0.041 | 215 |
| built choice: mixed_v2_F3 | built choice: mixed_v2_F3 | Wi-Fi | 0.833 | 0.792 | 0.869 | 0.001 | 0.000 | 0.004 | 67 |
| built choice: mixed_v2_F3 | built choice: mixed_v2_F3 | Battery / charger | 0.913 | 0.879 | 0.943 | 0.000 | 0.000 | 0.000 | 24 |

## Part 2: detectors

### Every setting: training-week selection score and validation (not used for choosing)
| algorithm | setting_index | setting | chosen_by_training_weeks | validation_top3_tickets | validation_top3_hours | validation_top1_tickets | validation_alerts_1pct_tickets | validation_alerts_5pct_tickets | validation_roc_auc_mean | note | stability_spearman | final_fit_seconds | cv_fit_seconds | fusion_seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RZ | 0 | {'own_days': 14, 'combine': 'max'} | 1 | 1,142 | 88,801 | 766 | 217 | 386 | 0.838 | validation not used for choosing | 1.000 | 0.000 | 0.000 | 35.1 |
| RZ | 1 | {'own_days': 14, 'combine': 'mean3'} | 0 | 1,139 | 85,970 | 778 | 233 | 384 | 0.840 | validation not used for choosing | 1.000 | 0.000 | 0.000 | 35.0 |
| RZ | 2 | {'own_days': 28, 'combine': 'max'} | 0 | 1,129 | 85,314 | 766 | 228 | 383 | 0.836 | validation not used for choosing | 1.000 | 0.000 | 0.000 | 33.5 |
| RZ | 3 | {'own_days': 28, 'combine': 'mean3'} | 0 | 1,148 | 88,476 | 768 | 231 | 388 | 0.838 | validation not used for choosing | 1.000 | 0.000 | 0.000 | 35.2 |
| IF | 0 | {'n_estimators': 500, 'max_samples': 256, 'max_features': 0.5} | 0 | 1,131 | 82,314 | 757 | 213 | 372 | 0.836 | validation not used for choosing | 0.994 | 15.5 | 37.9 | 38.4 |
| IF | 1 | {'n_estimators': 500, 'max_samples': 4096, 'max_features': 1.0} | 1 | 1,115 | 82,605 | 754 | 216 | 363 | 0.835 | validation not used for choosing | 0.996 | 5.715 | 12.5 | 35.7 |
| IF | 2 | {'n_estimators': 200, 'max_samples': 4096, 'max_features': 0.5} | 0 | 1,128 | 84,307 | 757 | 211 | 388 | 0.837 | validation not used for choosing | 0.991 | 7.545 | 15.2 | 35.4 |
| IF | 3 | {'n_estimators': 500, 'max_samples': 4096, 'max_features': 0.5} | 0 | 1,118 | 85,710 | 766 | 228 | 384 | 0.836 | validation not used for choosing | 0.995 | 16.1 | 32.6 | 34.4 |
| IF | 4 | {'n_estimators': 200, 'max_samples': 1024, 'max_features': 0.5} | 0 | 1,124 | 81,754 | 760 | 215 | 383 | 0.837 | validation not used for choosing | 0.991 | 6.115 | 11.7 | 34.2 |
| IF | 5 | {'n_estimators': 500, 'max_samples': 1024, 'max_features': 0.5} | 0 | 1,123 | 83,270 | 769 | 222 | 382 | 0.838 | validation not used for choosing | 0.995 | 13.5 | 28.4 | 34.9 |
| IF | 6 | {'n_estimators': 200, 'max_samples': 256, 'max_features': 1.0} | 0 | 1,136 | 85,637 | 769 | 222 | 375 | 0.836 | validation not used for choosing | 0.992 | 1.416 | 2.413 | 35.5 |
| IF | 7 | {'n_estimators': 500, 'max_samples': 256, 'max_features': 1.0} | 0 | 1,137 | 84,214 | 758 | 211 | 374 | 0.836 | validation not used for choosing | 0.996 | 3.418 | 5.126 | 35.6 |
| LOF | 0 | {'n_neighbors': 20, 'metric': 'euclidean'} | 0 | 1,121 | 86,749 | 758 | 219 | 367 | 0.829 | validation not used for choosing | 0.713 | 35.8 | 38.6 | 34.4 |
| LOF | 1 | {'n_neighbors': 20, 'metric': 'manhattan'} | 0 | 1,133 | 87,811 | 762 | 205 | 379 | 0.829 | validation not used for choosing | 0.724 | 115 | 80.9 | 34.4 |
| LOF | 2 | {'n_neighbors': 50, 'metric': 'euclidean'} | 0 | 1,138 | 91,781 | 761 | 199 | 365 | 0.831 | validation not used for choosing | 0.795 | 37.2 | 42.4 | 35.3 |
| LOF | 3 | {'n_neighbors': 50, 'metric': 'manhattan'} | 0 | 1,127 | 88,285 | 763 | 209 | 372 | 0.829 | validation not used for choosing | 0.806 | 121 | 85.7 | 36.5 |
| LOF | 4 | {'n_neighbors': 100, 'metric': 'euclidean'} | 0 | 1,128 | 90,149 | 760 | 216 | 372 | 0.823 | validation not used for choosing | 0.853 | 39.4 | 47.7 | 35.5 |
| LOF | 5 | {'n_neighbors': 100, 'metric': 'manhattan'} | 1 | 1,119 | 86,722 | 742 | 214 | 367 | 0.824 | validation not used for choosing | 0.863 | 132 | 96.4 | 34.6 |
| ECOD | 0 | {} | 0 | 1,132 | 83,615 | 755 | 215 | 370 | 0.833 | validation not used for choosing | 0.999 | 3.536 | 12.9 | 35.9 |
| AE | 0 | {'layers': [64, 16, 64], 'learning_rate': 0.001, 'dropout': 0.0} | 0 | 1,125 | 87,198 | 765 | 221 | 371 | 0.836 | validation not used for choosing | 0.772 | 9.285 | 38.4 | 36.8 |
| AE | 1 | {'layers': [64, 16, 64], 'learning_rate': 0.001, 'dropout': 0.1} | 0 | 1,129 | 86,815 | 754 | 215 | 377 | 0.833 | validation not used for choosing | 0.951 | 10.6 | 28.6 | 36.2 |
| AE | 2 | {'layers': [64, 16, 64], 'learning_rate': 0.0003, 'dropout': 0.0} | 0 | 1,133 | 86,848 | 770 | 236 | 391 | 0.833 | validation not used for choosing | 0.746 | 10.7 | 38.6 | 35.3 |
| AE | 3 | {'layers': [64, 16, 64], 'learning_rate': 0.0003, 'dropout': 0.1} | 0 | 1,116 | 86,092 | 738 | 219 | 367 | 0.833 | validation not used for choosing | 0.940 | 14.4 | 41.2 | 35.1 |
| AE | 4 | {'layers': [32, 8, 32], 'learning_rate': 0.001, 'dropout': 0.0} | 0 | 1,109 | 84,936 | 772 | 224 | 393 | 0.830 | validation not used for choosing | 0.774 | 8.994 | 32.9 | 35.0 |
| AE | 5 | {'layers': [32, 8, 32], 'learning_rate': 0.001, 'dropout': 0.1} | 0 | 1,130 | 85,811 | 760 | 212 | 381 | 0.833 | validation not used for choosing | 0.947 | 6.733 | 23.8 | 34.8 |
| AE | 6 | {'layers': [32, 8, 32], 'learning_rate': 0.0003, 'dropout': 0.0} | 0 | 1,133 | 87,792 | 742 | 217 | 374 | 0.833 | validation not used for choosing | 0.804 | 9.824 | 35.9 | 34.6 |
| AE | 7 | {'layers': [32, 8, 32], 'learning_rate': 0.0003, 'dropout': 0.1} | 1 | 1,115 | 85,456 | 760 | 221 | 372 | 0.837 | validation not used for choosing | 0.961 | 11.2 | 35.8 | 36.5 |
| CUSUM | 0 | {'h': 4, 'k': 0.5} | 1 | 1,139 | 88,994 | 768 | 222 | 383 | 0.834 | validation not used for choosing | 1.000 | 0.000 | 0.000 | 33.9 |
| CUSUM | 1 | {'h': 4, 'k': 1} | 0 | 1,131 | 86,919 | 764 | 218 | 382 | 0.835 | validation not used for choosing | 1.000 | 0.000 | 0.000 | 34.5 |
| CUSUM | 2 | {'h': 5, 'k': 0.5} | 0 | 1,141 | 90,005 | 756 | 227 | 367 | 0.834 | validation not used for choosing | 1.000 | 0.000 | 0.000 | 34.9 |
| CUSUM | 3 | {'h': 5, 'k': 1} | 0 | 1,136 | 89,817 | 755 | 235 | 385 | 0.833 | validation not used for choosing | 1.000 | 0.000 | 0.000 | 35.4 |

### Main table (chosen settings, with the built choice)
| algorithm | chosen_setting | named top 3 (tickets) | top3 hours | named top 1 (tickets) | top1 hours | alerts 1% tickets | alerts 1% hours | alerts 1% days of warning | alerts 5% tickets | alerts 5% hours | alerts 5% days of warning | ROC-AUC | avg precision | fit s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Robust z-score | {'own_days': 14, 'combine': 'max'} | 1,142 [1,068, 1,218] | 88,801 | 766 [708, 829] | 48,628 | 217 [183, 251] | 6,105 | 3.808 | 386 [346, 431] | 12,001 | 3.901 | 0.838 | 0.007 | 35.1 |
| Isolation Forest | {'n_estimators': 500, 'max_samples': 4096, 'max_features': 1.0} | 1,115 [1,044, 1,189] | 82,605 | 754 [697, 814] | 43,587 | 216 [184, 249] | 5,851 | 3.814 | 363 [322, 406] | 10,876 | 3.973 | 0.835 | 0.007 | 41.4 |
| Local Outlier Factor (novelty) | {'n_neighbors': 100, 'metric': 'manhattan'} | 1,119 [1,047, 1,196] | 86,722 | 742 [686, 805] | 44,128 | 214 [182, 246] | 5,492 | 3.776 | 367 [326, 413] | 11,123 | 3.926 | 0.824 | 0.008 | 166 |
| ECOD (PyOD) | {} | 1,132 [1,060, 1,209] | 83,615 | 755 [700, 819] | 45,768 | 215 [183, 248] | 5,644 | 3.790 | 370 [331, 415] | 10,954 | 3.919 | 0.833 | 0.007 | 39.5 |
| Autoencoder | {'layers': [32, 8, 32], 'learning_rate': 0.0003, 'dropout': 0.1} | 1,115 [1,044, 1,192] | 85,456 | 760 [704, 826] | 49,747 | 221 [189, 256] | 6,057 | 3.794 | 372 [332, 417] | 11,232 | 3.934 | 0.837 | 0.008 | 47.8 |
| CUSUM change point | {'h': 4, 'k': 0.5} | 1,139 [1,062, 1,219] | 88,994 | 768 [708, 831] | 44,727 | 222 [187, 255] | 7,083 | 3.796 | 383 [341, 429] | 12,356 | 3.895 | 0.834 | 0.010 | 33.9 |
| built choice: mixed_v2 F3 | built choice | 1,139 [1,067, 1,217] | 85,477 | 766 [705, 830] | 49,717 | 232 [197, 266] | 6,760 | 3.793 | 382 [342, 427] | 11,507 | 3.911 | 0.835 | 0.008 |  |

### Right fix and right team (built knowledge graph), tickets and hours
| algorithm | fixtype_named3_right3_tickets | fixtype_named3_right1_tickets | fixtype_named1_right3_tickets | team_named3_right3_tickets | team_named3_right1_tickets | team_named1_right3_tickets | fixtype_named3_right3_hours | team_named3_right3_hours |
|---|---|---|---|---|---|---|---|---|
| Robust z-score | 318 | 154 | 212 | 452 | 172 | 330 | 9,004 | 14,627 |
| Isolation Forest | 307 | 153 | 198 | 443 | 170 | 302 | 8,592 | 14,191 |
| Local Outlier Factor (novelty) | 301 | 151 | 200 | 443 | 174 | 307 | 7,351 | 14,406 |
| ECOD (PyOD) | 310 | 156 | 201 | 447 | 174 | 317 | 7,980 | 14,443 |
| Autoencoder | 306 | 149 | 203 | 445 | 169 | 314 | 8,344 | 15,091 |
| CUSUM change point | 312 | 155 | 218 | 455 | 179 | 333 | 8,257 | 14,773 |
| built choice: mixed_v2 F3 | 309 | 149 | 203 | 450 | 172 | 319 | 8,288 | 14,571 |

### Paired differences against the built choice: naming
| contrast | issue | group | measure | a_minus_b | lo | hi | scope | algorithm |
|---|---|---|---|---|---|---|---|---|
| Robust z-score minus built choice: mixed_v2 F3 | TOTAL | top3 | tickets | 3.000 | -15.0 | 21.0 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | TOTAL | top3 | hours | 3,324 | -1,276 | 8,431 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | tickets | -1.000 | -3.000 | 0.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | hours | -2.142 | -6.425 | 0.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | tickets | -1.000 | -6.000 | 3.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | hours | 794 | -994 | 3,538 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | tickets | -2.000 | -12.0 | 8.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | hours | 1,152 | -1,881 | 4,273 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Boot / power | top3 | tickets | 7.000 | -1.000 | 15.0 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Boot / power | top3 | hours | 1,910 | -173 | 5,231 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Disk space / storage | top3 | tickets | -4.000 | -10.0 | 2.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Disk space / storage | top3 | hours | -588 | -1,182 | -93.6 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Driver reinstall | top3 | tickets | -3.000 | -9.025 | 3.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Driver reinstall | top3 | hours | -155 | -465 | 0.062 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Wi-Fi | top3 | tickets | 4.000 | -2.000 | 10.0 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Wi-Fi | top3 | hours | 211 | -25.0 | 570 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Battery / charger | top3 | tickets | 3.000 | 0.000 | 7.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Battery / charger | top3 | hours | 3.103 | 0.000 | 8.150 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | TOTAL | top1 | tickets | 0.000 | -20.0 | 21.0 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | TOTAL | top1 | hours | -1,089 | -4,543 | 2,979 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | tickets | -1.000 | -16.0 | 13.0 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | hours | -253 | -1,131 | 474 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | tickets | -3.000 | -10.0 | 3.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | hours | -222 | -2,446 | 2,855 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | tickets | -1.000 | -3.000 | 0.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | hours | -1,047 | -3,141 | 0.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Boot / power | top1 | tickets | -1.000 | -3.000 | 0.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Boot / power | top1 | hours | -31.0 | -92.9 | 0.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Disk space / storage | top1 | tickets | -3.000 | -9.000 | 2.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Disk space / storage | top1 | hours | -283 | -683 | -21.1 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Driver reinstall | top1 | tickets | 9.000 | -2.000 | 20.0 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Driver reinstall | top1 | hours | 544 | -4.438 | 1,632 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Wi-Fi | top1 | tickets | 0.000 | -3.000 | 3.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Wi-Fi | top1 | hours | 203 | -154 | 764 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | TOTAL | top3 | tickets | 2.000 | -15.0 | 20.0 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | TOTAL | top3 | hours | 2,107 | -1,870 | 6,451 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | hours | -2.142 | -6.425 | 0.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | tickets | -2.000 | -7.000 | 2.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | hours | -424 | -1,231 | 42.1 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | tickets | -2.000 | -12.0 | 8.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | hours | 1,152 | -1,881 | 4,273 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Boot / power | top3 | tickets | 7.000 | -1.000 | 15.0 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Boot / power | top3 | hours | 1,910 | -173 | 5,231 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Disk space / storage | top3 | tickets | -4.000 | -10.0 | 2.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Disk space / storage | top3 | hours | -588 | -1,182 | -93.6 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Driver reinstall | top3 | tickets | -3.000 | -9.025 | 3.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Driver reinstall | top3 | hours | -155 | -465 | 0.062 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Wi-Fi | top3 | tickets | 4.000 | -2.000 | 10.0 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Wi-Fi | top3 | hours | 211 | -25.0 | 570 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Battery / charger | top3 | tickets | 3.000 | 0.000 | 7.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Battery / charger | top3 | hours | 3.103 | 0.000 | 8.150 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | TOTAL | top1 | tickets | -1.000 | -21.0 | 19.0 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | TOTAL | top1 | hours | -2,244 | -5,101 | 420 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | tickets | -1.000 | -16.0 | 13.0 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | hours | -253 | -1,131 | 474 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | tickets | -4.000 | -11.0 | 2.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | hours | -1,377 | -2,851 | -269 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | hours | -1,047 | -3,141 | 0.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Boot / power | top1 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Boot / power | top1 | hours | -31.0 | -92.9 | 0.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Disk space / storage | top1 | tickets | -3.000 | -9.000 | 2.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Disk space / storage | top1 | hours | -283 | -683 | -21.1 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Driver reinstall | top1 | tickets | 9.000 | -2.000 | 20.0 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Driver reinstall | top1 | hours | 544 | -4.438 | 1,632 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Wi-Fi | top1 | tickets | 0.000 | -3.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Wi-Fi | top1 | hours | 203 | -154 | 764 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Robust z-score |
| Isolation Forest minus built choice: mixed_v2 F3 | TOTAL | top3 | tickets | -24.0 | -44.0 | -3.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | TOTAL | top3 | hours | -2,872 | -8,623 | 2,889 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | tickets | -1.000 | -3.000 | 0.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | hours | -554 | -1,662 | 0.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | tickets | -2.000 | -7.000 | 3.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | hours | 409 | -2,448 | 3,666 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | tickets | -2.000 | -12.0 | 9.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | hours | -1,237 | -4,874 | 2,460 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Boot / power | top3 | tickets | 3.000 | -6.000 | 11.0 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Boot / power | top3 | hours | 617 | -545 | 2,079 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Disk space / storage | top3 | tickets | -9.000 | -17.0 | -2.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Disk space / storage | top3 | hours | -788 | -1,729 | 80.7 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Driver reinstall | top3 | tickets | -13.0 | -23.0 | -4.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Driver reinstall | top3 | hours | -451 | -1,381 | 29.1 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Wi-Fi | top3 | tickets | 1.000 | -5.000 | 7.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Wi-Fi | top3 | hours | -867 | -3,195 | 562 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Battery / charger | top3 | tickets | -1.000 | -3.000 | 0.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Battery / charger | top3 | hours | -0.134 | -0.402 | 0.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | TOTAL | top1 | tickets | -12.0 | -37.0 | 12.0 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | TOTAL | top1 | hours | -6,131 | -12,603 | -587 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | tickets | -4.000 | -24.0 | 14.0 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | hours | -1,870 | -4,075 | 132 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | tickets | -9.000 | -19.0 | -1.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | hours | -2,758 | -7,646 | 1,658 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | tickets | 0.000 | -3.000 | 3.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | hours | -907 | -3,141 | 422 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Boot / power | top1 | tickets | -2.000 | -5.000 | 0.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Boot / power | top1 | hours | -31.0 | -92.9 | 0.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Disk space / storage | top1 | tickets | -5.000 | -11.0 | 1.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Disk space / storage | top1 | hours | -905 | -2,182 | 165 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Driver reinstall | top1 | tickets | 8.000 | -5.000 | 21.0 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Driver reinstall | top1 | hours | 339 | -977 | 1,934 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Wi-Fi | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Wi-Fi | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | TOTAL | top3 | tickets | -25.0 | -45.0 | -4.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | TOTAL | top3 | hours | -4,089 | -9,180 | 1,079 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | hours | -554 | -1,662 | 0.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | tickets | -3.000 | -8.000 | 1.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | hours | -809 | -2,484 | 57.9 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | tickets | -2.000 | -12.0 | 9.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | hours | -1,237 | -4,874 | 2,460 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Boot / power | top3 | tickets | 3.000 | -6.000 | 11.0 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Boot / power | top3 | hours | 617 | -545 | 2,079 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Disk space / storage | top3 | tickets | -9.000 | -17.0 | -2.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Disk space / storage | top3 | hours | -788 | -1,729 | 80.7 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Driver reinstall | top3 | tickets | -13.0 | -23.0 | -4.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Driver reinstall | top3 | hours | -451 | -1,381 | 29.1 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Wi-Fi | top3 | tickets | 1.000 | -5.000 | 7.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Wi-Fi | top3 | hours | -867 | -3,195 | 562 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Battery / charger | top3 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Battery / charger | top3 | hours | -0.134 | -0.402 | 0.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | TOTAL | top1 | tickets | -10.0 | -35.0 | 13.0 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | TOTAL | top1 | hours | -3,864 | -7,749 | -143 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | tickets | -4.000 | -24.0 | 14.0 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | hours | -1,870 | -4,075 | 132 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | tickets | -7.000 | -17.0 | 0.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | hours | -491 | -1,878 | 961 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | tickets | 0.000 | -3.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | hours | -907 | -3,141 | 422 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Boot / power | top1 | tickets | -2.000 | -5.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Boot / power | top1 | hours | -31.0 | -92.9 | 0.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Disk space / storage | top1 | tickets | -5.000 | -11.0 | 1.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Disk space / storage | top1 | hours | -905 | -2,182 | 165 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Driver reinstall | top1 | tickets | 8.000 | -5.000 | 21.0 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Driver reinstall | top1 | hours | 339 | -977 | 1,934 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Wi-Fi | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Wi-Fi | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Isolation Forest |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | TOTAL | top3 | tickets | -20.0 | -41.0 | 1.025 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | TOTAL | top3 | hours | 1,245 | -4,181 | 7,053 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | tickets | -2.000 | -5.000 | 0.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | hours | -631 | -1,815 | 0.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | tickets | 5.000 | -1.000 | 11.0 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | hours | 1,316 | -58.7 | 3,898 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | tickets | 7.000 | -4.000 | 18.0 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | hours | 2,119 | -693 | 5,134 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Boot / power | top3 | tickets | -15.0 | -25.0 | -5.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Boot / power | top3 | hours | 1,068 | -1,149 | 4,319 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Disk space / storage | top3 | tickets | -9.000 | -18.0 | 1.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Disk space / storage | top3 | hours | -1,491 | -2,639 | -452 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Driver reinstall | top3 | tickets | -9.000 | -18.0 | -1.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Driver reinstall | top3 | hours | -455 | -1,385 | 25.6 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Wi-Fi | top3 | tickets | 4.000 | -2.000 | 9.025 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Wi-Fi | top3 | hours | -681 | -2,933 | 745 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Battery / charger | top3 | tickets | -1.000 | -3.000 | 0.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Battery / charger | top3 | hours | -0.134 | -0.402 | 0.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | TOTAL | top1 | tickets | -24.0 | -50.0 | 3.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | TOTAL | top1 | hours | -5,589 | -11,971 | 10.5 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | tickets | -7.000 | -26.0 | 13.0 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | hours | -2,108 | -5,556 | 190 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | tickets | -7.000 | -17.0 | 2.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | hours | -1,514 | -6,439 | 3,150 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | tickets | 0.000 | -3.000 | 3.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | hours | -907 | -3,141 | 422 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Boot / power | top1 | tickets | -1.000 | -5.000 | 2.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Boot / power | top1 | hours | -9.671 | -92.9 | 54.2 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Disk space / storage | top1 | tickets | -7.000 | -15.0 | 1.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Disk space / storage | top1 | hours | -1,342 | -2,670 | -226 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Driver reinstall | top1 | tickets | -2.000 | -14.0 | 9.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Driver reinstall | top1 | hours | 87.3 | -64.5 | 343 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Wi-Fi | top1 | tickets | 0.000 | -3.000 | 3.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Wi-Fi | top1 | hours | 203 | -154 | 764 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | TOTAL | top3 | tickets | -21.0 | -42.0 | 0.025 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | TOTAL | top3 | hours | 27.6 | -4,911 | 5,123 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | tickets | -2.000 | -5.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | hours | -631 | -1,815 | 0.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | tickets | 4.000 | -1.000 | 10.0 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | hours | 98.6 | -92.5 | 387 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | tickets | 7.000 | -4.000 | 18.0 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | hours | 2,119 | -693 | 5,134 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Boot / power | top3 | tickets | -15.0 | -25.0 | -5.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Boot / power | top3 | hours | 1,068 | -1,149 | 4,319 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Disk space / storage | top3 | tickets | -9.000 | -18.0 | 1.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Disk space / storage | top3 | hours | -1,491 | -2,639 | -452 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Driver reinstall | top3 | tickets | -9.000 | -18.0 | -1.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Driver reinstall | top3 | hours | -455 | -1,385 | 25.6 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Wi-Fi | top3 | tickets | 4.000 | -2.000 | 9.025 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Wi-Fi | top3 | hours | -681 | -2,933 | 745 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Battery / charger | top3 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Battery / charger | top3 | hours | -0.134 | -0.402 | 0.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | TOTAL | top1 | tickets | -23.0 | -49.0 | 4.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | TOTAL | top1 | hours | -4,349 | -8,998 | -338 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | tickets | -7.000 | -26.0 | 13.0 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | hours | -2,108 | -5,556 | 190 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | tickets | -6.000 | -16.0 | 3.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | hours | -274 | -2,314 | 2,128 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | tickets | 0.000 | -3.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | hours | -907 | -3,141 | 422 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Boot / power | top1 | tickets | -1.000 | -5.000 | 2.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Boot / power | top1 | hours | -9.671 | -92.9 | 54.2 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Disk space / storage | top1 | tickets | -7.000 | -15.0 | 1.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Disk space / storage | top1 | hours | -1,342 | -2,670 | -226 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Driver reinstall | top1 | tickets | -2.000 | -14.0 | 9.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Driver reinstall | top1 | hours | 87.3 | -64.5 | 343 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Wi-Fi | top1 | tickets | 0.000 | -3.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Wi-Fi | top1 | hours | 203 | -154 | 764 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Local Outlier Factor (novelty) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | TOTAL | top3 | tickets | -7.000 | -26.0 | 12.0 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | TOTAL | top3 | hours | -1,862 | -6,582 | 2,916 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | tickets | -1.000 | -3.000 | 0.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | hours | -554 | -1,662 | 0.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | tickets | 1.000 | -2.000 | 4.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | hours | 1,337 | -3.300 | 3,895 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | tickets | -1.000 | -10.0 | 8.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | hours | -2,126 | -5,842 | 1,355 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Boot / power | top3 | tickets | 2.000 | -7.000 | 11.0 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Boot / power | top3 | hours | 386 | -660 | 1,839 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Disk space / storage | top3 | tickets | -3.000 | -11.0 | 5.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Disk space / storage | top3 | hours | -643 | -1,796 | 443 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Driver reinstall | top3 | tickets | -6.000 | -15.0 | 2.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Driver reinstall | top3 | hours | -454 | -1,370 | 5.532 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Wi-Fi | top3 | tickets | 1.000 | -3.000 | 5.025 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Wi-Fi | top3 | hours | 192 | -132 | 731 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Battery / charger | top3 | tickets | 0.000 | -2.000 | 3.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Battery / charger | top3 | hours | 0.445 | -0.268 | 1.918 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | TOTAL | top1 | tickets | -11.0 | -36.0 | 14.0 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | TOTAL | top1 | hours | -3,949 | -9,407 | 1,202 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | tickets | 4.000 | -16.0 | 24.0 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | hours | -237 | -2,002 | 1,394 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | tickets | -12.0 | -22.0 | -4.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | hours | -2,442 | -7,241 | 2,212 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | tickets | 0.000 | -3.000 | 3.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | hours | -907 | -3,141 | 422 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Boot / power | top1 | tickets | -2.000 | -5.000 | 0.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Boot / power | top1 | hours | -31.0 | -92.9 | 0.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Disk space / storage | top1 | tickets | -1.000 | -5.025 | 3.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Disk space / storage | top1 | hours | -451 | -1,345 | 40.7 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Driver reinstall | top1 | tickets | 1.000 | -11.0 | 11.0 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Driver reinstall | top1 | hours | 170 | -59.8 | 731 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Wi-Fi | top1 | tickets | -1.000 | -3.000 | 0.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Wi-Fi | top1 | hours | -51.2 | -154 | 0.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | TOTAL | top3 | tickets | -8.000 | -27.0 | 12.0 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | TOTAL | top3 | hours | -3,079 | -7,563 | 1,082 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | hours | -554 | -1,662 | 0.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | tickets | 0.000 | -3.000 | 3.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | hours | 120 | -4.950 | 364 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | tickets | -1.000 | -10.0 | 8.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | hours | -2,126 | -5,842 | 1,355 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Boot / power | top3 | tickets | 2.000 | -7.000 | 11.0 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Boot / power | top3 | hours | 386 | -660 | 1,839 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Disk space / storage | top3 | tickets | -3.000 | -11.0 | 5.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Disk space / storage | top3 | hours | -643 | -1,796 | 443 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Driver reinstall | top3 | tickets | -6.000 | -15.0 | 2.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Driver reinstall | top3 | hours | -454 | -1,370 | 5.532 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Wi-Fi | top3 | tickets | 1.000 | -3.000 | 5.025 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Wi-Fi | top3 | hours | 192 | -132 | 731 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Battery / charger | top3 | tickets | 0.000 | -2.000 | 3.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Battery / charger | top3 | hours | 0.445 | -0.268 | 1.918 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | TOTAL | top1 | tickets | -10.0 | -35.0 | 15.0 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | TOTAL | top1 | hours | -2,817 | -6,897 | 456 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | tickets | 4.000 | -16.0 | 24.0 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | hours | -237 | -2,002 | 1,394 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | tickets | -11.0 | -20.0 | -4.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | hours | -1,309 | -4,080 | 777 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | tickets | 0.000 | -3.000 | 3.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | hours | -907 | -3,141 | 422 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Boot / power | top1 | tickets | -2.000 | -5.000 | 0.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Boot / power | top1 | hours | -31.0 | -92.9 | 0.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Disk space / storage | top1 | tickets | -1.000 | -5.025 | 3.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Disk space / storage | top1 | hours | -451 | -1,345 | 40.7 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Driver reinstall | top1 | tickets | 1.000 | -11.0 | 11.0 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Driver reinstall | top1 | hours | 170 | -59.8 | 731 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Wi-Fi | top1 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Wi-Fi | top1 | hours | -51.2 | -154 | 0.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | ECOD (PyOD) |
| Autoencoder minus built choice: mixed_v2 F3 | TOTAL | top3 | tickets | -24.0 | -42.0 | -5.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | TOTAL | top3 | hours | -20.7 | -5,025 | 5,202 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | tickets | -1.000 | -3.000 | 0.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | hours | -554 | -1,662 | 0.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | tickets | -2.000 | -7.000 | 3.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | hours | 276 | -2,540 | 3,534 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | tickets | 8.000 | -1.000 | 18.0 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | hours | -477 | -3,180 | 2,238 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Boot / power | top3 | tickets | -14.0 | -23.0 | -5.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Boot / power | top3 | hours | 1,249 | -598 | 4,314 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Disk space / storage | top3 | tickets | -6.000 | -12.0 | 0.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Disk space / storage | top3 | hours | -177 | -954 | 623 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Driver reinstall | top3 | tickets | -11.0 | -19.0 | -3.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Driver reinstall | top3 | hours | -457 | -1,372 | 2.879 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Wi-Fi | top3 | tickets | 1.000 | -4.000 | 7.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Wi-Fi | top3 | hours | 120 | -175 | 517 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Battery / charger | top3 | tickets | 1.000 | 0.000 | 3.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Battery / charger | top3 | hours | 0.212 | 0.000 | 0.637 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | TOTAL | top1 | tickets | -6.000 | -28.0 | 16.0 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | TOTAL | top1 | hours | 29.4 | -4,987 | 5,330 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | tickets | -2.000 | -18.0 | 15.0 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | hours | 603 | -904 | 2,238 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | tickets | -3.000 | -11.0 | 5.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | hours | -56.9 | -3,801 | 4,051 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | tickets | 2.000 | -2.000 | 7.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | hours | -907 | -3,141 | 422 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Boot / power | top1 | tickets | -1.000 | -4.000 | 2.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Boot / power | top1 | hours | -6.672 | -92.9 | 72.9 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Disk space / storage | top1 | tickets | -1.000 | -6.000 | 4.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Disk space / storage | top1 | hours | -268 | -1,306 | 559 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Driver reinstall | top1 | tickets | 0.000 | -12.0 | 10.0 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Driver reinstall | top1 | hours | 716 | -42.6 | 2,019 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Wi-Fi | top1 | tickets | -1.000 | -3.000 | 0.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Wi-Fi | top1 | hours | -51.2 | -154 | 0.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | TOTAL | top3 | tickets | -25.0 | -43.0 | -6.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | TOTAL | top3 | hours | -1,238 | -5,706 | 3,415 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | hours | -554 | -1,662 | 0.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | tickets | -3.000 | -8.000 | 1.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | hours | -942 | -2,688 | -1.623 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | tickets | 8.000 | -1.000 | 18.0 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | hours | -477 | -3,180 | 2,238 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Boot / power | top3 | tickets | -14.0 | -23.0 | -5.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Boot / power | top3 | hours | 1,249 | -598 | 4,314 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Disk space / storage | top3 | tickets | -6.000 | -12.0 | 0.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Disk space / storage | top3 | hours | -177 | -954 | 623 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Driver reinstall | top3 | tickets | -11.0 | -19.0 | -3.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Driver reinstall | top3 | hours | -457 | -1,372 | 2.879 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Wi-Fi | top3 | tickets | 1.000 | -4.000 | 7.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Wi-Fi | top3 | hours | 120 | -175 | 517 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Battery / charger | top3 | tickets | 1.000 | 0.000 | 3.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Battery / charger | top3 | hours | 0.212 | 0.000 | 0.637 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | TOTAL | top1 | tickets | -7.000 | -29.0 | 14.0 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | TOTAL | top1 | hours | -1,125 | -5,885 | 3,177 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | tickets | -2.000 | -18.0 | 15.0 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | hours | 603 | -904 | 2,238 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | tickets | -4.000 | -12.0 | 3.025 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | hours | -1,212 | -4,424 | 1,802 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | tickets | 2.000 | -2.000 | 7.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | hours | -907 | -3,141 | 422 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Boot / power | top1 | tickets | -1.000 | -4.000 | 2.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Boot / power | top1 | hours | -6.672 | -92.9 | 72.9 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Disk space / storage | top1 | tickets | -1.000 | -6.000 | 4.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Disk space / storage | top1 | hours | -268 | -1,306 | 559 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Driver reinstall | top1 | tickets | 0.000 | -12.0 | 10.0 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Driver reinstall | top1 | hours | 716 | -42.6 | 2,019 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Wi-Fi | top1 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Wi-Fi | top1 | hours | -51.2 | -154 | 0.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | Autoencoder |
| CUSUM change point minus built choice: mixed_v2 F3 | TOTAL | top3 | tickets | 0.000 | -23.0 | 23.0 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | TOTAL | top3 | hours | 3,518 | -1,165 | 8,262 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | tickets | -3.000 | -7.000 | 0.000 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | hours | -631 | -1,816 | 0.000 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | tickets | 1.000 | -6.000 | 7.000 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | hours | 915 | -897 | 3,732 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | tickets | 5.000 | -7.000 | 16.0 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | hours | 4,224 | 842 | 7,502 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Boot / power | top3 | tickets | -3.000 | -13.0 | 7.000 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Boot / power | top3 | hours | 390 | -348 | 1,197 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Disk space / storage | top3 | tickets | -12.0 | -21.0 | -3.000 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Disk space / storage | top3 | hours | -1,406 | -2,573 | -452 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Driver reinstall | top3 | tickets | 0.000 | -9.000 | 9.025 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Driver reinstall | top3 | hours | -449 | -1,377 | 31.1 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Wi-Fi | top3 | tickets | 9.000 | 3.000 | 16.0 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Wi-Fi | top3 | hours | 472 | 25.4 | 1,142 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Battery / charger | top3 | tickets | 3.000 | 0.000 | 7.000 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Battery / charger | top3 | hours | 0.958 | 0.000 | 2.529 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | TOTAL | top1 | tickets | 2.000 | -25.0 | 30.0 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | TOTAL | top1 | hours | -4,990 | -10,109 | -229 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | tickets | -10.0 | -31.0 | 9.025 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | hours | -574 | -2,237 | 747 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | tickets | -5.000 | -13.0 | 2.025 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | hours | -4,160 | -8,456 | -522 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | tickets | -1.000 | -3.000 | 0.000 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | hours | -1,047 | -3,141 | 0.000 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Boot / power | top1 | tickets | 1.000 | -3.000 | 6.000 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Boot / power | top1 | hours | 304 | -61.9 | 1,026 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Disk space / storage | top1 | tickets | -7.000 | -15.0 | 0.000 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Disk space / storage | top1 | hours | -638 | -1,311 | -164 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Driver reinstall | top1 | tickets | 23.0 | 10.0 | 36.0 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Driver reinstall | top1 | hours | 1,125 | 45.5 | 2,663 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Wi-Fi | top1 | tickets | 1.000 | 0.000 | 3.000 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Wi-Fi | top1 | hours | 0.674 | 0.000 | 2.022 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | all tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | TOTAL | top3 | tickets | -1.000 | -24.0 | 23.0 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | TOTAL | top3 | hours | 2,300 | -2,008 | 6,133 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | tickets | -3.000 | -7.000 | 0.000 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Slow / unresponsive | top3 | hours | -631 | -1,816 | 0.000 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | tickets | 0.000 | -6.000 | 6.000 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Freezing / hanging | top3 | hours | -302 | -1,153 | 285 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | tickets | 5.000 | -7.000 | 16.0 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top3 | hours | 4,224 | 842 | 7,502 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Boot / power | top3 | tickets | -3.000 | -13.0 | 7.000 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Boot / power | top3 | hours | 390 | -348 | 1,197 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Disk space / storage | top3 | tickets | -12.0 | -21.0 | -3.000 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Disk space / storage | top3 | hours | -1,406 | -2,573 | -452 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Driver reinstall | top3 | tickets | 0.000 | -9.000 | 9.025 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Driver reinstall | top3 | hours | -449 | -1,377 | 31.1 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Wi-Fi | top3 | tickets | 9.000 | 3.000 | 16.0 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Wi-Fi | top3 | hours | 472 | 25.4 | 1,142 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Battery / charger | top3 | tickets | 3.000 | 0.000 | 7.000 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Battery / charger | top3 | hours | 0.958 | 0.000 | 2.529 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | TOTAL | top1 | tickets | 4.000 | -22.0 | 31.0 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | TOTAL | top1 | hours | -2,644 | -6,932 | 1,115 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | tickets | -10.0 | -31.0 | 9.025 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Slow / unresponsive | top1 | hours | -574 | -2,237 | 747 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | tickets | -3.000 | -10.0 | 4.000 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Freezing / hanging | top1 | hours | -1,814 | -4,598 | 478 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | tickets | -1.000 | -3.000 | 0.000 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Crash / blue screen / restart | top1 | hours | -1,047 | -3,141 | 0.000 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Boot / power | top1 | tickets | 1.000 | -3.000 | 6.000 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Boot / power | top1 | hours | 304 | -61.9 | 1,026 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Disk space / storage | top1 | tickets | -7.000 | -15.0 | 0.000 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Disk space / storage | top1 | hours | -638 | -1,311 | -164 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Driver reinstall | top1 | tickets | 23.0 | 10.0 | 36.0 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Driver reinstall | top1 | hours | 1,125 | 45.5 | 2,663 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Wi-Fi | top1 | tickets | 1.000 | 0.000 | 3.000 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Wi-Fi | top1 | hours | 0.674 | 0.000 | 2.022 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Battery / charger | top1 | tickets | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Battery / charger | top1 | hours | 0.000 | 0.000 | 0.000 | without the 15 bulk-closed Freezing tickets | CUSUM change point |

### Paired differences against the built choice: alerts
| contrast | flag_share_pct | measure | difference | lo | hi | algorithm |
|---|---|---|---|---|---|---|
| Robust z-score minus built choice: mixed_v2 F3 | 1.000 | tickets | -15.4 | -29.0 | -4.000 | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | 1.000 | hours | -655 | -2,273 | 699 | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | 5.000 | tickets | 4.000 | -12.0 | 20.0 | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | 5.000 | hours | 494 | 16.5 | 1,232 | Robust z-score |
| Isolation Forest minus built choice: mixed_v2 F3 | 1.000 | tickets | -16.0 | -30.0 | -3.000 | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | 1.000 | hours | -909 | -1,955 | -170 | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | 5.000 | tickets | -19.0 | -39.0 | 1.000 | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | 5.000 | hours | -631 | -2,207 | 795 | Isolation Forest |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | 1.000 | tickets | -18.0 | -31.0 | -5.000 | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | 1.000 | hours | -1,268 | -2,864 | 11.4 | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | 5.000 | tickets | -15.0 | -34.0 | 2.000 | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | 5.000 | hours | -384 | -1,734 | 683 | Local Outlier Factor (novelty) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | 1.000 | tickets | -17.0 | -31.0 | -4.000 | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | 1.000 | hours | -1,116 | -2,371 | -139 | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | 5.000 | tickets | -12.0 | -31.0 | 7.000 | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | 5.000 | hours | -554 | -1,969 | 674 | ECOD (PyOD) |
| Autoencoder minus built choice: mixed_v2 F3 | 1.000 | tickets | -11.0 | -26.0 | 3.000 | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | 1.000 | hours | -702 | -1,812 | 273 | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | 5.000 | tickets | -10.0 | -31.0 | 8.000 | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | 5.000 | hours | -275 | -1,677 | 967 | Autoencoder |
| CUSUM change point minus built choice: mixed_v2 F3 | 1.000 | tickets | -10.0 | -23.0 | 2.000 | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | 1.000 | hours | 323 | -440 | 1,375 | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | 5.000 | tickets | 1.000 | -20.0 | 22.0 | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | 5.000 | hours | 849 | -911 | 2,886 | CUSUM change point |

### Paired differences against the built choice: right fix
| contrast | target | right_in_top3_tickets_difference | lo | hi | hours_difference | hours_lo | hours_hi | algorithm |
|---|---|---|---|---|---|---|---|---|
| Robust z-score minus built choice: mixed_v2 F3 | fixtype | 9.000 | 0.000 | 18.0 | 716 | -55.2 | 1,836 | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | team | 2.000 | -10.0 | 14.0 | 55.6 | -1,593 | 1,750 | Robust z-score |
| Isolation Forest minus built choice: mixed_v2 F3 | fixtype | -2.000 | -13.0 | 9.025 | 305 | -1,004 | 1,623 | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | team | -7.000 | -20.0 | 6.000 | -380 | -2,194 | 1,422 | Isolation Forest |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | fixtype | -8.000 | -20.0 | 4.025 | -936 | -2,028 | 61.2 | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | team | -7.000 | -22.0 | 7.000 | -165 | -1,258 | 1,033 | Local Outlier Factor (novelty) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | fixtype | 1.000 | -10.0 | 12.0 | -307 | -1,317 | 700 | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | team | -3.000 | -15.0 | 10.0 | -128 | -1,017 | 767 | ECOD (PyOD) |
| Autoencoder minus built choice: mixed_v2 F3 | fixtype | -3.000 | -12.0 | 7.000 | 56.5 | -662 | 802 | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | team | -5.000 | -17.0 | 8.000 | 520 | -346 | 1,573 | Autoencoder |
| CUSUM change point minus built choice: mixed_v2 F3 | fixtype | 3.000 | -9.025 | 16.0 | -30.1 | -977 | 865 | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | team | 5.000 | -9.000 | 19.0 | 202 | -714 | 1,080 | CUSUM change point |

### Paired differences against the built choice: ROC-AUC
| contrast | issue | roc_auc_diff | lo | hi | algorithm |
|---|---|---|---|---|---|
| Robust z-score minus built choice: mixed_v2 F3 | Slow | 0.003 | 0.001 | 0.005 | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Freezing | 0.010 | -0.009 | 0.030 | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Crash | 0.000 | -0.016 | 0.017 | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Boot | 0.012 | -0.000 | 0.025 | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Disk | -0.001 | -0.012 | 0.010 | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Driver | 0.001 | -0.001 | 0.004 | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Wi-Fi | 0.001 | -0.008 | 0.008 | Robust z-score |
| Robust z-score minus built choice: mixed_v2 F3 | Battery | -0.004 | -0.022 | 0.015 | Robust z-score |
| Isolation Forest minus built choice: mixed_v2 F3 | Slow | 0.002 | -0.001 | 0.006 | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Freezing | -0.006 | -0.037 | 0.028 | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Crash | -0.006 | -0.025 | 0.012 | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Boot | -0.003 | -0.024 | 0.019 | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Disk | 0.003 | -0.013 | 0.020 | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Driver | 0.002 | -0.002 | 0.006 | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Wi-Fi | 0.006 | -0.004 | 0.017 | Isolation Forest |
| Isolation Forest minus built choice: mixed_v2 F3 | Battery | 0.002 | -0.023 | 0.028 | Isolation Forest |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Slow | -0.004 | -0.008 | -0.000 | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Freezing | -0.035 | -0.068 | 0.001 | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Crash | -0.007 | -0.036 | 0.018 | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Boot | -0.001 | -0.019 | 0.018 | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Disk | -0.010 | -0.032 | 0.010 | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Driver | 0.002 | -0.003 | 0.008 | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Wi-Fi | 0.004 | -0.007 | 0.015 | Local Outlier Factor (novelty) |
| Local Outlier Factor (novelty) minus built choice: mixed_v2 F3 | Battery | -0.030 | -0.068 | 0.005 | Local Outlier Factor (novelty) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Slow | -0.002 | -0.005 | 0.001 | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Freezing | -0.005 | -0.037 | 0.031 | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Crash | -0.016 | -0.037 | 0.003 | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Boot | -0.008 | -0.031 | 0.014 | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Disk | 0.007 | -0.011 | 0.023 | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Driver | 0.001 | -0.004 | 0.006 | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Wi-Fi | 0.006 | -0.006 | 0.018 | ECOD (PyOD) |
| ECOD (PyOD) minus built choice: mixed_v2 F3 | Battery | 0.001 | -0.021 | 0.024 | ECOD (PyOD) |
| Autoencoder minus built choice: mixed_v2 F3 | Slow | 0.000 | -0.002 | 0.003 | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Freezing | 0.007 | -0.021 | 0.033 | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Crash | -0.026 | -0.050 | -0.003 | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Boot | -0.009 | -0.030 | 0.012 | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Disk | 0.021 | 0.006 | 0.037 | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Driver | -0.000 | -0.004 | 0.003 | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Wi-Fi | 0.005 | -0.004 | 0.014 | Autoencoder |
| Autoencoder minus built choice: mixed_v2 F3 | Battery | 0.019 | -0.002 | 0.040 | Autoencoder |
| CUSUM change point minus built choice: mixed_v2 F3 | Slow | -0.004 | -0.008 | 0.000 | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Freezing | 0.018 | -0.010 | 0.049 | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Crash | -0.019 | -0.047 | 0.009 | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Boot | -0.010 | -0.034 | 0.013 | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Disk | -0.002 | -0.027 | 0.022 | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Driver | -0.002 | -0.007 | 0.003 | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Wi-Fi | -0.001 | -0.016 | 0.012 | CUSUM change point |
| CUSUM change point minus built choice: mixed_v2 F3 | Battery | 0.013 | -0.013 | 0.041 | CUSUM change point |

### Paired differences between every two algorithms
| a | b | group | measure | a_minus_b | lo | hi |
|---|---|---|---|---|---|---|
| Robust z-score | Isolation Forest | top3 | tickets | 27.0 | 7.000 | 47.0 |
| Robust z-score | Isolation Forest | top3 | hours | 6,196 | 749 | 12,282 |
| Robust z-score | Isolation Forest | top1 | tickets | 12.0 | -13.0 | 36.0 |
| Robust z-score | Isolation Forest | top1 | hours | 5,041 | 85.1 | 10,493 |
| Robust z-score | Isolation Forest | alerts 1% | tickets | 0.631 | -14.0 | 15.3 |
| Robust z-score | Isolation Forest | alerts 1% | hours | 254 | -1,487 | 1,887 |
| Robust z-score | Isolation Forest | alerts 5% | tickets | 23.0 | 3.000 | 41.0 |
| Robust z-score | Isolation Forest | alerts 5% | hours | 1,126 | -516 | 2,740 |
| Robust z-score | Local Outlier Factor (novelty) | top3 | tickets | 23.0 | -1.000 | 44.0 |
| Robust z-score | Local Outlier Factor (novelty) | top3 | hours | 2,079 | -2,674 | 6,793 |
| Robust z-score | Local Outlier Factor (novelty) | top1 | tickets | 24.0 | -2.000 | 49.0 |
| Robust z-score | Local Outlier Factor (novelty) | top1 | hours | 4,500 | -174 | 9,848 |
| Robust z-score | Local Outlier Factor (novelty) | alerts 1% | tickets | 2.631 | -13.7 | 17.6 |
| Robust z-score | Local Outlier Factor (novelty) | alerts 1% | hours | 613 | -1,244 | 2,431 |
| Robust z-score | Local Outlier Factor (novelty) | alerts 5% | tickets | 19.0 | -0.025 | 38.0 |
| Robust z-score | Local Outlier Factor (novelty) | alerts 5% | hours | 878 | -114 | 2,117 |
| Robust z-score | ECOD (PyOD) | top3 | tickets | 10.0 | -12.0 | 31.0 |
| Robust z-score | ECOD (PyOD) | top3 | hours | 5,186 | -540 | 11,006 |
| Robust z-score | ECOD (PyOD) | top1 | tickets | 11.0 | -12.0 | 33.0 |
| Robust z-score | ECOD (PyOD) | top1 | hours | 2,860 | -2,561 | 8,875 |
| Robust z-score | ECOD (PyOD) | alerts 1% | tickets | 1.631 | -12.4 | 15.0 |
| Robust z-score | ECOD (PyOD) | alerts 1% | hours | 462 | -1,389 | 2,254 |
| Robust z-score | ECOD (PyOD) | alerts 5% | tickets | 16.0 | -5.000 | 35.0 |
| Robust z-score | ECOD (PyOD) | alerts 5% | hours | 1,048 | -315 | 2,461 |
| Robust z-score | Autoencoder | top3 | tickets | 27.0 | 3.000 | 48.0 |
| Robust z-score | Autoencoder | top3 | hours | 3,345 | -1,185 | 8,151 |
| Robust z-score | Autoencoder | top1 | tickets | 6.000 | -17.0 | 28.0 |
| Robust z-score | Autoencoder | top1 | hours | -1,119 | -4,737 | 2,779 |
| Robust z-score | Autoencoder | alerts 1% | tickets | -4.369 | -20.7 | 11.3 |
| Robust z-score | Autoencoder | alerts 1% | hours | 47.7 | -1,776 | 1,854 |
| Robust z-score | Autoencoder | alerts 5% | tickets | 14.0 | -6.000 | 33.0 |
| Robust z-score | Autoencoder | alerts 5% | hours | 769 | -621 | 2,262 |
| Robust z-score | CUSUM change point | top3 | tickets | 3.000 | -19.0 | 23.0 |
| Robust z-score | CUSUM change point | top3 | hours | -194 | -4,339 | 4,226 |
| Robust z-score | CUSUM change point | top1 | tickets | -2.000 | -29.0 | 24.0 |
| Robust z-score | CUSUM change point | top1 | hours | 3,901 | -626 | 9,537 |
| Robust z-score | CUSUM change point | alerts 1% | tickets | -5.369 | -18.4 | 8.262 |
| Robust z-score | CUSUM change point | alerts 1% | hours | -978 | -2,505 | 253 |
| Robust z-score | CUSUM change point | alerts 5% | tickets | 3.000 | -20.0 | 24.0 |
| Robust z-score | CUSUM change point | alerts 5% | hours | -355 | -2,515 | 1,601 |
| Isolation Forest | Local Outlier Factor (novelty) | top3 | tickets | -4.000 | -25.0 | 18.0 |
| Isolation Forest | Local Outlier Factor (novelty) | top3 | hours | -4,117 | -9,723 | 1,155 |
| Isolation Forest | Local Outlier Factor (novelty) | top1 | tickets | 12.0 | -14.0 | 36.0 |
| Isolation Forest | Local Outlier Factor (novelty) | top1 | hours | -542 | -5,407 | 4,308 |
| Isolation Forest | Local Outlier Factor (novelty) | alerts 1% | tickets | 2.000 | -12.0 | 14.0 |
| Isolation Forest | Local Outlier Factor (novelty) | alerts 1% | hours | 359 | -620 | 1,624 |
| Isolation Forest | Local Outlier Factor (novelty) | alerts 5% | tickets | -4.000 | -22.0 | 14.0 |
| Isolation Forest | Local Outlier Factor (novelty) | alerts 5% | hours | -247 | -1,781 | 1,219 |
| Isolation Forest | ECOD (PyOD) | top3 | tickets | -17.0 | -35.0 | 0.000 |
| Isolation Forest | ECOD (PyOD) | top3 | hours | -1,010 | -6,029 | 3,530 |
| Isolation Forest | ECOD (PyOD) | top1 | tickets | -1.000 | -23.0 | 20.0 |
| Isolation Forest | ECOD (PyOD) | top1 | hours | -2,181 | -8,416 | 3,856 |
| Isolation Forest | ECOD (PyOD) | alerts 1% | tickets | 1.000 | -11.0 | 14.0 |
| Isolation Forest | ECOD (PyOD) | alerts 1% | hours | 207 | -525 | 978 |
| Isolation Forest | ECOD (PyOD) | alerts 5% | tickets | -7.000 | -22.0 | 9.000 |
| Isolation Forest | ECOD (PyOD) | alerts 5% | hours | -77.8 | -1,405 | 1,296 |
| Isolation Forest | Autoencoder | top3 | tickets | 0.000 | -20.0 | 19.0 |
| Isolation Forest | Autoencoder | top3 | hours | -2,851 | -7,736 | 2,073 |
| Isolation Forest | Autoencoder | top1 | tickets | -6.000 | -30.0 | 16.0 |
| Isolation Forest | Autoencoder | top1 | hours | -6,160 | -11,779 | -1,077 |
| Isolation Forest | Autoencoder | alerts 1% | tickets | -5.000 | -18.0 | 8.000 |
| Isolation Forest | Autoencoder | alerts 1% | hours | -206 | -856 | 335 |
| Isolation Forest | Autoencoder | alerts 5% | tickets | -9.000 | -27.0 | 8.025 |
| Isolation Forest | Autoencoder | alerts 5% | hours | -356 | -1,381 | 642 |
| Isolation Forest | CUSUM change point | top3 | tickets | -24.0 | -47.0 | -2.975 |
| Isolation Forest | CUSUM change point | top3 | hours | -6,390 | -11,698 | -1,298 |
| Isolation Forest | CUSUM change point | top1 | tickets | -14.0 | -42.0 | 12.0 |
| Isolation Forest | CUSUM change point | top1 | hours | -1,141 | -6,790 | 4,586 |
| Isolation Forest | CUSUM change point | alerts 1% | tickets | -6.000 | -20.0 | 8.025 |
| Isolation Forest | CUSUM change point | alerts 1% | hours | -1,232 | -2,584 | -126 |
| Isolation Forest | CUSUM change point | alerts 5% | tickets | -20.0 | -42.0 | 0.025 |
| Isolation Forest | CUSUM change point | alerts 5% | hours | -1,480 | -3,579 | 244 |
| Local Outlier Factor (novelty) | ECOD (PyOD) | top3 | tickets | -13.0 | -37.0 | 8.025 |
| Local Outlier Factor (novelty) | ECOD (PyOD) | top3 | hours | 3,107 | -2,234 | 8,312 |
| Local Outlier Factor (novelty) | ECOD (PyOD) | top1 | tickets | -13.0 | -38.0 | 11.0 |
| Local Outlier Factor (novelty) | ECOD (PyOD) | top1 | hours | -1,640 | -8,162 | 4,672 |
| Local Outlier Factor (novelty) | ECOD (PyOD) | alerts 1% | tickets | -1.000 | -14.0 | 12.0 |
| Local Outlier Factor (novelty) | ECOD (PyOD) | alerts 1% | hours | -151 | -1,649 | 1,091 |
| Local Outlier Factor (novelty) | ECOD (PyOD) | alerts 5% | tickets | -3.000 | -23.0 | 15.0 |
| Local Outlier Factor (novelty) | ECOD (PyOD) | alerts 5% | hours | 170 | -1,111 | 1,405 |
| Local Outlier Factor (novelty) | Autoencoder | top3 | tickets | 4.000 | -17.0 | 25.0 |
| Local Outlier Factor (novelty) | Autoencoder | top3 | hours | 1,266 | -3,032 | 5,860 |
| Local Outlier Factor (novelty) | Autoencoder | top1 | tickets | -18.0 | -43.0 | 6.025 |
| Local Outlier Factor (novelty) | Autoencoder | top1 | hours | -5,618 | -11,618 | -265 |
| Local Outlier Factor (novelty) | Autoencoder | alerts 1% | tickets | -7.000 | -20.0 | 8.000 |
| Local Outlier Factor (novelty) | Autoencoder | alerts 1% | hours | -565 | -1,865 | 475 |
| Local Outlier Factor (novelty) | Autoencoder | alerts 5% | tickets | -5.000 | -26.0 | 14.0 |
| Local Outlier Factor (novelty) | Autoencoder | alerts 5% | hours | -109 | -1,359 | 1,200 |
| Local Outlier Factor (novelty) | CUSUM change point | top3 | tickets | -20.0 | -43.0 | 2.000 |
| Local Outlier Factor (novelty) | CUSUM change point | top3 | hours | -2,273 | -7,586 | 3,099 |
| Local Outlier Factor (novelty) | CUSUM change point | top1 | tickets | -26.0 | -53.0 | 2.025 |
| Local Outlier Factor (novelty) | CUSUM change point | top1 | hours | -599 | -6,346 | 5,407 |
| Local Outlier Factor (novelty) | CUSUM change point | alerts 1% | tickets | -8.000 | -23.0 | 7.000 |
| Local Outlier Factor (novelty) | CUSUM change point | alerts 1% | hours | -1,591 | -3,391 | -73.8 |
| Local Outlier Factor (novelty) | CUSUM change point | alerts 5% | tickets | -16.0 | -37.0 | 6.000 |
| Local Outlier Factor (novelty) | CUSUM change point | alerts 5% | hours | -1,233 | -3,665 | 894 |
| ECOD (PyOD) | Autoencoder | top3 | tickets | 17.0 | -3.000 | 37.0 |
| ECOD (PyOD) | Autoencoder | top3 | hours | -1,841 | -6,461 | 2,538 |
| ECOD (PyOD) | Autoencoder | top1 | tickets | -5.000 | -26.0 | 17.0 |
| ECOD (PyOD) | Autoencoder | top1 | hours | -3,979 | -9,640 | 1,543 |
| ECOD (PyOD) | Autoencoder | alerts 1% | tickets | -6.000 | -19.0 | 7.000 |
| ECOD (PyOD) | Autoencoder | alerts 1% | hours | -414 | -1,312 | 350 |
| ECOD (PyOD) | Autoencoder | alerts 5% | tickets | -2.000 | -21.0 | 16.0 |
| ECOD (PyOD) | Autoencoder | alerts 5% | hours | -279 | -1,685 | 1,104 |
| ECOD (PyOD) | CUSUM change point | top3 | tickets | -7.000 | -30.0 | 15.0 |
| ECOD (PyOD) | CUSUM change point | top3 | hours | -5,380 | -10,155 | -116 |
| ECOD (PyOD) | CUSUM change point | top1 | tickets | -13.0 | -40.0 | 13.0 |
| ECOD (PyOD) | CUSUM change point | top1 | hours | 1,041 | -2,680 | 4,946 |
| ECOD (PyOD) | CUSUM change point | alerts 1% | tickets | -7.000 | -22.0 | 7.000 |
| ECOD (PyOD) | CUSUM change point | alerts 1% | hours | -1,440 | -3,029 | -142 |
| ECOD (PyOD) | CUSUM change point | alerts 5% | tickets | -13.0 | -34.0 | 9.000 |
| ECOD (PyOD) | CUSUM change point | alerts 5% | hours | -1,403 | -3,593 | 639 |
| Autoencoder | CUSUM change point | top3 | tickets | -24.0 | -48.0 | -1.975 |
| Autoencoder | CUSUM change point | top3 | hours | -3,539 | -8,704 | 1,576 |
| Autoencoder | CUSUM change point | top1 | tickets | -8.000 | -35.0 | 20.0 |
| Autoencoder | CUSUM change point | top1 | hours | 5,019 | 283 | 10,500 |
| Autoencoder | CUSUM change point | alerts 1% | tickets | -1.000 | -16.0 | 14.0 |
| Autoencoder | CUSUM change point | alerts 1% | hours | -1,026 | -2,469 | 251 |
| Autoencoder | CUSUM change point | alerts 5% | tickets | -11.0 | -33.0 | 10.0 |
| Autoencoder | CUSUM change point | alerts 5% | hours | -1,124 | -3,339 | 688 |

### Early warning by budget
| algorithm | method | flag_share_pct | pcs_flagged | tickets_caught | tickets_scorable | share_of_tickets | tickets_caught_lo | tickets_caught_hi | hours_caught | hours_total | hours_caught_lo | hours_caught_hi | share_of_hours | lift_tickets | lift_hours | caught_new | tickets_new | caught_followup | tickets_followup | median_warning_days | ranking |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Robust z-score | Robust z-score | 1.000 | 14,442 | 217 | 1,359 | 0.159 | 183 | 251 | 6,105 | 108,181 | 3,881 | 8,594 | 0.056 | 116 | 41.0 | 175 | 1,259 | 42.0 | 100 | 3.808 | probability |
| Robust z-score | Robust z-score | 5.000 | 72,209 | 386 | 1,359 | 0.284 | 346 | 431 | 12,001 | 108,181 | 8,282 | 15,942 | 0.111 | 41.4 | 16.1 | 328 | 1,259 | 58.0 | 100 | 3.901 | probability |
| Isolation Forest | Isolation Forest | 1.000 | 14,442 | 216 | 1,359 | 0.159 | 184 | 249 | 5,851 | 108,181 | 3,620 | 8,619 | 0.054 | 116 | 39.3 | 172 | 1,259 | 44.0 | 100 | 3.814 | probability |
| Isolation Forest | Isolation Forest | 5.000 | 72,209 | 363 | 1,359 | 0.267 | 322 | 406 | 10,876 | 108,181 | 7,590 | 14,661 | 0.101 | 38.9 | 14.6 | 307 | 1,259 | 56.0 | 100 | 3.973 | probability |
| Local Outlier Factor (novelty) | Local Outlier Factor (novelty) | 1.000 | 14,442 | 214 | 1,359 | 0.157 | 182 | 246 | 5,492 | 108,181 | 3,332 | 7,852 | 0.051 | 115 | 36.9 | 172 | 1,259 | 42.0 | 100 | 3.776 | probability |
| Local Outlier Factor (novelty) | Local Outlier Factor (novelty) | 5.000 | 72,209 | 367 | 1,359 | 0.270 | 326 | 413 | 11,123 | 108,181 | 7,535 | 14,814 | 0.103 | 39.4 | 15.0 | 309 | 1,259 | 58.0 | 100 | 3.926 | probability |
| ECOD (PyOD) | ECOD (PyOD) | 1.000 | 14,442 | 215 | 1,359 | 0.158 | 183 | 248 | 5,644 | 108,181 | 3,477 | 8,362 | 0.052 | 115 | 37.9 | 170 | 1,259 | 45.0 | 100 | 3.790 | probability |
| ECOD (PyOD) | ECOD (PyOD) | 5.000 | 72,209 | 370 | 1,359 | 0.272 | 331 | 415 | 10,954 | 108,181 | 7,554 | 14,572 | 0.101 | 39.7 | 14.7 | 313 | 1,259 | 57.0 | 100 | 3.919 | probability |
| Autoencoder | Autoencoder | 1.000 | 14,442 | 221 | 1,359 | 0.163 | 189 | 256 | 6,057 | 108,181 | 3,831 | 8,819 | 0.056 | 118 | 40.7 | 178 | 1,259 | 43.0 | 100 | 3.794 | probability |
| Autoencoder | Autoencoder | 5.000 | 72,209 | 372 | 1,359 | 0.274 | 332 | 417 | 11,232 | 108,181 | 7,823 | 14,965 | 0.104 | 39.9 | 15.1 | 317 | 1,259 | 55.0 | 100 | 3.934 | probability |
| CUSUM change point | CUSUM change point | 1.000 | 14,442 | 222 | 1,359 | 0.163 | 187 | 255 | 7,083 | 108,181 | 4,654 | 10,072 | 0.065 | 119 | 47.6 | 180 | 1,259 | 42.0 | 100 | 3.796 | probability |
| CUSUM change point | CUSUM change point | 5.000 | 72,209 | 383 | 1,359 | 0.282 | 341 | 429 | 12,356 | 108,181 | 8,848 | 16,249 | 0.114 | 41.1 | 16.6 | 325 | 1,259 | 58.0 | 100 | 3.895 | probability |
| built choice: mixed_v2 F3 | built choice: mixed_v2 F3 | 1.000 | 14,442 | 232 | 1,359 | 0.171 | 197 | 266 | 6,760 | 108,181 | 4,285 | 9,635 | 0.062 | 124 | 45.4 | 184 | 1,259 | 48.0 | 100 | 3.793 | probability |
| built choice: mixed_v2 F3 | built choice: mixed_v2 F3 | 5.000 | 72,209 | 382 | 1,359 | 0.281 | 342 | 427 | 11,507 | 108,181 | 7,922 | 15,327 | 0.106 | 41.0 | 15.5 | 321 | 1,259 | 61.0 | 100 | 3.911 | probability |

### ROC-AUC and average precision per issue
| algorithm | method | issue | roc_auc | roc_auc_lo | roc_auc_hi | average_precision | ap_lo | ap_hi | positive_rows |
|---|---|---|---|---|---|---|---|---|---|
| Robust z-score | Robust z-score | Slow / unresponsive | 0.871 | 0.857 | 0.885 | 0.009 | 0.007 | 0.016 | 614 |
| Robust z-score | Robust z-score | Freezing / hanging | 0.685 | 0.645 | 0.725 | 0.007 | 0.000 | 0.024 | 150 |
| Robust z-score | Robust z-score | Crash / blue screen / restart | 0.774 | 0.726 | 0.819 | 0.000 | 0.000 | 0.002 | 106 |
| Robust z-score | Robust z-score | Boot / power | 0.843 | 0.809 | 0.871 | 0.000 | 0.000 | 0.001 | 94 |
| Robust z-score | Robust z-score | Disk space / storage | 0.862 | 0.826 | 0.894 | 0.020 | 0.013 | 0.062 | 169 |
| Robust z-score | Robust z-score | Driver reinstall | 0.924 | 0.906 | 0.941 | 0.019 | 0.007 | 0.043 | 215 |
| Robust z-score | Robust z-score | Wi-Fi | 0.834 | 0.793 | 0.870 | 0.002 | 0.000 | 0.018 | 67 |
| Robust z-score | Robust z-score | Battery / charger | 0.909 | 0.875 | 0.943 | 0.000 | 0.000 | 0.000 | 24 |
| Isolation Forest | Isolation Forest | Slow / unresponsive | 0.870 | 0.856 | 0.884 | 0.010 | 0.007 | 0.016 | 614 |
| Isolation Forest | Isolation Forest | Freezing / hanging | 0.669 | 0.629 | 0.708 | 0.007 | 0.000 | 0.024 | 150 |
| Isolation Forest | Isolation Forest | Crash / blue screen / restart | 0.767 | 0.713 | 0.818 | 0.001 | 0.000 | 0.002 | 106 |
| Isolation Forest | Isolation Forest | Boot / power | 0.828 | 0.790 | 0.862 | 0.001 | 0.000 | 0.015 | 94 |
| Isolation Forest | Isolation Forest | Disk space / storage | 0.865 | 0.827 | 0.898 | 0.018 | 0.011 | 0.049 | 169 |
| Isolation Forest | Isolation Forest | Driver reinstall | 0.924 | 0.906 | 0.941 | 0.018 | 0.006 | 0.046 | 215 |
| Isolation Forest | Isolation Forest | Wi-Fi | 0.839 | 0.800 | 0.875 | 0.002 | 0.000 | 0.033 | 67 |
| Isolation Forest | Isolation Forest | Battery / charger | 0.915 | 0.882 | 0.943 | 0.000 | 0.000 | 0.000 | 24 |
| Local Outlier Factor (novelty) | Local Outlier Factor (novelty) | Slow / unresponsive | 0.864 | 0.849 | 0.878 | 0.008 | 0.006 | 0.013 | 614 |
| Local Outlier Factor (novelty) | Local Outlier Factor (novelty) | Freezing / hanging | 0.640 | 0.597 | 0.676 | 0.007 | 0.000 | 0.025 | 150 |
| Local Outlier Factor (novelty) | Local Outlier Factor (novelty) | Crash / blue screen / restart | 0.766 | 0.716 | 0.810 | 0.000 | 0.000 | 0.001 | 106 |
| Local Outlier Factor (novelty) | Local Outlier Factor (novelty) | Boot / power | 0.829 | 0.794 | 0.861 | 0.000 | 0.000 | 0.001 | 94 |
| Local Outlier Factor (novelty) | Local Outlier Factor (novelty) | Disk space / storage | 0.852 | 0.816 | 0.884 | 0.034 | 0.016 | 0.083 | 169 |
| Local Outlier Factor (novelty) | Local Outlier Factor (novelty) | Driver reinstall | 0.925 | 0.908 | 0.941 | 0.011 | 0.004 | 0.034 | 215 |
| Local Outlier Factor (novelty) | Local Outlier Factor (novelty) | Wi-Fi | 0.837 | 0.799 | 0.870 | 0.002 | 0.000 | 0.046 | 67 |
| Local Outlier Factor (novelty) | Local Outlier Factor (novelty) | Battery / charger | 0.882 | 0.847 | 0.919 | 0.000 | 0.000 | 0.000 | 24 |
| ECOD (PyOD) | ECOD (PyOD) | Slow / unresponsive | 0.866 | 0.851 | 0.881 | 0.009 | 0.007 | 0.015 | 614 |
| ECOD (PyOD) | ECOD (PyOD) | Freezing / hanging | 0.670 | 0.629 | 0.708 | 0.007 | 0.000 | 0.027 | 150 |
| ECOD (PyOD) | ECOD (PyOD) | Crash / blue screen / restart | 0.758 | 0.702 | 0.808 | 0.001 | 0.000 | 0.007 | 106 |
| ECOD (PyOD) | ECOD (PyOD) | Boot / power | 0.822 | 0.785 | 0.854 | 0.000 | 0.000 | 0.001 | 94 |
| ECOD (PyOD) | ECOD (PyOD) | Disk space / storage | 0.869 | 0.831 | 0.901 | 0.018 | 0.011 | 0.048 | 169 |
| ECOD (PyOD) | ECOD (PyOD) | Driver reinstall | 0.924 | 0.905 | 0.940 | 0.022 | 0.007 | 0.044 | 215 |
| ECOD (PyOD) | ECOD (PyOD) | Wi-Fi | 0.839 | 0.802 | 0.875 | 0.001 | 0.000 | 0.006 | 67 |
| ECOD (PyOD) | ECOD (PyOD) | Battery / charger | 0.914 | 0.877 | 0.945 | 0.000 | 0.000 | 0.001 | 24 |
| Autoencoder | Autoencoder | Slow / unresponsive | 0.868 | 0.854 | 0.883 | 0.008 | 0.006 | 0.015 | 614 |
| Autoencoder | Autoencoder | Freezing / hanging | 0.682 | 0.642 | 0.720 | 0.007 | 0.000 | 0.024 | 150 |
| Autoencoder | Autoencoder | Crash / blue screen / restart | 0.748 | 0.689 | 0.798 | 0.001 | 0.000 | 0.020 | 106 |
| Autoencoder | Autoencoder | Boot / power | 0.821 | 0.785 | 0.855 | 0.011 | 0.000 | 0.039 | 94 |
| Autoencoder | Autoencoder | Disk space / storage | 0.884 | 0.851 | 0.911 | 0.020 | 0.012 | 0.072 | 169 |
| Autoencoder | Autoencoder | Driver reinstall | 0.922 | 0.904 | 0.940 | 0.013 | 0.005 | 0.045 | 215 |
| Autoencoder | Autoencoder | Wi-Fi | 0.838 | 0.798 | 0.873 | 0.002 | 0.000 | 0.039 | 67 |
| Autoencoder | Autoencoder | Battery / charger | 0.932 | 0.907 | 0.956 | 0.000 | 0.000 | 0.001 | 24 |
| CUSUM change point | CUSUM change point | Slow / unresponsive | 0.864 | 0.850 | 0.879 | 0.008 | 0.006 | 0.011 | 614 |
| CUSUM change point | CUSUM change point | Freezing / hanging | 0.693 | 0.655 | 0.730 | 0.014 | 0.000 | 0.036 | 150 |
| CUSUM change point | CUSUM change point | Crash / blue screen / restart | 0.755 | 0.706 | 0.799 | 0.000 | 0.000 | 0.001 | 106 |
| CUSUM change point | CUSUM change point | Boot / power | 0.821 | 0.785 | 0.851 | 0.000 | 0.000 | 0.003 | 94 |
| CUSUM change point | CUSUM change point | Disk space / storage | 0.860 | 0.822 | 0.891 | 0.042 | 0.021 | 0.087 | 169 |
| CUSUM change point | CUSUM change point | Driver reinstall | 0.921 | 0.901 | 0.939 | 0.009 | 0.005 | 0.046 | 215 |
| CUSUM change point | CUSUM change point | Wi-Fi | 0.832 | 0.795 | 0.866 | 0.003 | 0.001 | 0.051 | 67 |
| CUSUM change point | CUSUM change point | Battery / charger | 0.925 | 0.894 | 0.954 | 0.000 | 0.000 | 0.001 | 24 |
| built choice: mixed_v2 F3 | built choice: mixed_v2 F3 | Slow / unresponsive | 0.868 | 0.854 | 0.882 | 0.010 | 0.007 | 0.016 | 614 |
| built choice: mixed_v2 F3 | built choice: mixed_v2 F3 | Freezing / hanging | 0.675 | 0.633 | 0.713 | 0.001 | 0.000 | 0.015 | 150 |
| built choice: mixed_v2 F3 | built choice: mixed_v2 F3 | Crash / blue screen / restart | 0.774 | 0.724 | 0.819 | 0.001 | 0.000 | 0.019 | 106 |
| built choice: mixed_v2 F3 | built choice: mixed_v2 F3 | Boot / power | 0.831 | 0.795 | 0.864 | 0.000 | 0.000 | 0.001 | 94 |
| built choice: mixed_v2 F3 | built choice: mixed_v2 F3 | Disk space / storage | 0.862 | 0.824 | 0.894 | 0.031 | 0.017 | 0.089 | 169 |
| built choice: mixed_v2 F3 | built choice: mixed_v2 F3 | Driver reinstall | 0.922 | 0.904 | 0.940 | 0.017 | 0.006 | 0.041 | 215 |
| built choice: mixed_v2 F3 | built choice: mixed_v2 F3 | Wi-Fi | 0.833 | 0.792 | 0.869 | 0.001 | 0.000 | 0.004 | 67 |
| built choice: mixed_v2 F3 | built choice: mixed_v2 F3 | Battery / charger | 0.913 | 0.879 | 0.943 | 0.000 | 0.000 | 0.000 | 24 |
