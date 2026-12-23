
## D. Where the code does something different from, or beyond, the description

1. **Within-week scaling sees days after the window end** (C4): the weekly fleet mean and SD cover Monday to Sunday, so for the last window week they include 4 days after the window end (the reference Saturday among them). Effect: weekly means move by at most 0.095 of a SD, SDs by up to 24% (uptime in W35). It is fleet-level, not PC-level, and carries no ticket information, but it breaks the strict rule "no reading dated after the window end" for the 2 week-standardised variants, which are the best-scoring ones.
2. **Healthy weights do not sum to the number of healthy PCs** (A3): strata without a case get no healthy rows (W32: 280,498 of 288,350).
3. **Lead time cannot be 0-2 days** (C2): the window ends 3 days before the Saturday and a ticket is scored on the latest Saturday on or before its opening, so lead is 3-9 days. The sensitivity "hit tickets with lead >= 3 days" is therefore the same as the reported number.
4. **Tickets with no resolved time count 0 hours** and stay in ticket counts (88 scored tickets).
5. **Rule b's Wi-Fi and Driver-reinstall success is mostly rule a's fill**, not the PC's history (C7b: only 17% of Wi-Fi tickets and 20% of Driver reinstall tickets have an earlier ticket of that issue on the PC).
6. **Hours saved is dominated by a few long tickets** (C3): 154 tickets over 7 days hold 78% of all hours; the 10 longest hold 14.3%, and 9 of those 10 are Freezing / hanging tickets opened 14-19 Aug and all resolved 6-8 Oct (looks like a bulk closure). The ranking of models over rules survives capping at 7 days and removing the 10 longest tickets, but the absolute shares change.
7. **Wi-Fi is named in the top 3 for only 14% of Wi-Fi tickets by the random forest**, below the 44% of random picking (C7), although its Wi-Fi AUC is 0.816. The 8 one-versus-rest scores are not on one scale (class-balanced fits), so Wi-Fi scores are rarely among the 3 highest even when they rank Wi-Fi rows well.
8. **A row can serve two tickets** (127 tickets share a row with another ticket of the same PC and Saturday); each ticket is still counted once.
9. **Purge applies to training rows only** (as stated in ISSUE_B.md), so validation rows whose label window reaches into the test weeks are kept.
