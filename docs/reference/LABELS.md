# Ticket labels: v4 and v5

*Code: `src/orion_ew/labels/labels.py` (v4), `src/orion_ew/labels/labels_v5.py` (v5); rules in `configs/labels.yaml`.
Built by `python3 scripts/build_labels_v5.py` (2026-10-22; counts in `runs/2026-10-22_label/counts.json`). **v4 is the label
the pipeline reads** (`LABEL_VERSION: v4`) until v5 is approved; nothing was retrained and no example was rebuilt.*

## Where the labels are

`data/tickets/labels/<week>.parquet`: one row per ticket and label version - `number`, `label_version` (v4 / v5),
`issue_type`, `is_device_health`, `label_rule` (the v5 rule that changed the v4 label, empty otherwise),
`physical_damage` and `ticket_side_hardware` (device health or physical damage: hardware for the text model and the
likely fix; the ticket-side models are not retrained here). The v4 rows
equal the `issue_type` / `is_device_health` columns of `data/tickets/<week>.parquet` (checked for every ticket).
`store.tickets_v5(labels=...)` reads a version (argument, else env `ORION_LABEL_VERSION`, else `LABEL_VERSION`); the
v4 path is the code as before.

**Work notes decide labels only.** v5 may read the work notes, the close notes and the close code; models never do:
every model reads ticket text only through `labels.model_text` (title + description, config `MODEL_TEXT_FIELDS`), which
refuses the label-only fields (`LABEL_ONLY_FIELDS`: work notes, close notes, close code, comments); `tickets_v5` does
not even return the work notes. The text model's inputs are unchanged.

## v4 rules (unchanged)

- Issue type = the class with the most keyword hits over title, description, category and subcategory (8 classes).
  Product names and app restarts are removed first ("Power BI", "restart Outlook"); a peripheral word makes the ticket
  Peripheral / Accessory; "live caption" tickets are Software / Application.
- **Tie rule (V1):** on a tie between a device-health class and another class, the other class wins.
- Device health = issue type in Disk / Storage, Performance / Slowness, Crash / Freeze, Boot / Power, Hardware Fault.
  The fix (resolution) is used only for the text model's target, never for the label.

## v5 rules

Applied on top of v4, in this order (the first rule that fires names the change; decisions of 2026-10-15 included):

0. **Physical damage.** Liquid spill, water damage, cracked / broken / damaged screen or display, dropped device,
   "physical damage" (in the ticket text or the fix section; not for peripherals) -> issue type **Physical damage**,
   flag `physical_damage`. **Prediction model:** neither device health nor healthy - the PC is left out of any example
   whose label window holds the ticket (`v5_dataset.assign`, active only with v5 labels; training: opened by the
   cut-off; locked test: 28 Sep - 10 Oct). **Ticket side** (text model target, likely fix): counts as hardware
   (`ticket_side_hardware`).
1. **Not the PC.** A ticket v4 calls device health that is about a charger, self-checkout, cash recycler, POS card
   reader (card / debit reader, ICC slot, PIN pad), phone, security camera or video recorder is not device health in v5
   (this includes v4's self-checkout cash-recycler tickets). POS registers in general are not on this list.
2. **Replacement / request tickets (6).** Titles or text such as whole-unit replacement, hardware replacement, loaner
   replacement, new PC / laptop set-up, refresh - unless the title names a peripheral (printer whole-unit replacements
   stay peripheral). A **routine** refresh, end-of-life or under-spec swap, new-starter set-up, asset request,
   relocation or remodel is **not device health**, whatever the fix (age / spec reasons count as routine only when no
   failure symptom is named). One that names a **failure** symptom (does not power on or boot, slow, freezing, crash,
   blue screen, overheating, noise, damaged, disk / storage, battery, boot loop, ...) **is device health**. Neither:
   left to the rules below.
3. **Tie rule (7).** When v4's keyword hits tie between a device-health class and Network (v4 gives it to Network) and
   the fix section shows hardware work, the ticket is device health - unless it is about network infrastructure or
   access (as rule c).
4. **Hardware work (c).** The fix section, else the work notes, says the hardware was replaced or repaired, the PC was
   reimaged, the BIOS / firmware or a device driver was updated, or the disk was cleaned up -> device health, unless
   the ticket is about a peripheral or another store device (printer, monitor, dock, mouse, keyboard, scanner, headset,
   charger, self-checkout, POS, phone, camera / NVR) or about network infrastructure or access (rule b). Only
   completed work counts: a sentence that advises, requests, plans or reports failing the work is skipped, and work
   whose object (40 characters around) is a peripheral, cable, switch, app or account is not hardware work on the PC.
   **(d)** A restart or a Windows / app update is not hardware work and changes nothing.
5. **Network fault on the PC (a).** The ticket names the PC's own network hardware: network adapter, NIC, Ethernet
   port, Wi-Fi card or wireless adapter (incl. "Wi-Fi icon / option missing", "no Wi-Fi adapter"), network driver ->
   device health, issue type **Network adapter (PC)**. **(b)** Not when the ticket is about network infrastructure or
   access: VPN, outages, DNS, DHCP, access points, store / site network, passwords, access requests, mapped network
   drives (not the "DNS: <name>" field of store ticket templates, nor "AP" = asset protection).

The rules were chosen and checked on **W35-W39 tickets only**; review examples and hand-check samples come only from
W35-W39. W40-W41 counts below are for the record, computed once after the rules were fixed.

## Counts per week

Linked = tickets on a usable PC (v5 link: exactly one non-virtual, non-ambiguous machine) - the ones that make labels.

**Linked tickets**

| week | tickets | device health v4 | device health v5 | added by v5 | removed by v5 |
|---|---:|---:|---:|---:|---:|
| 2026-W35 | 2,808 | 307 | 258 | 0 | 49 |
| 2026-W36 | 3,076 | 260 | 215 | 0 | 45 |
| 2026-W37 | 2,468 | 272 | 229 | 0 | 43 |
| 2026-W38 | 2,653 | 247 | 214 | 0 | 33 |
| 2026-W39 | 3,141 | 249 | 223 | 0 | 26 |
| **W35-W39** | 14,146 | 1,335 | 1,139 | 0 | 196 |
| 2026-W40 | 2,798 | 254 | 219 | 0 | 35 |
| 2026-W41 | 2,684 | 268 | 222 | 0 | 46 |
| **W40-W41** | 5,482 | 522 | 441 | 0 | 81 |

**All tickets**

| week | tickets | device health v4 | device health v5 | added by v5 | removed by v5 |
|---|---:|---:|---:|---:|---:|
| 2026-W35 | 98,661 | 21,007 | 11,198 | 0 | 9,809 |
| 2026-W36 | 107,192 | 21,466 | 11,068 | 0 | 10,398 |
| 2026-W37 | 101,143 | 20,725 | 11,845 | 0 | 8,880 |
| 2026-W38 | 105,263 | 19,218 | 10,162 | 0 | 9,056 |
| 2026-W39 | 104,564 | 19,258 | 10,865 | 0 | 8,393 |
| **W35-W39** | 516,823 | 101,674 | 55,138 | 0 | 46,536 |
| 2026-W40 | 100,725 | 19,576 | 11,278 | 0 | 8,298 |
| 2026-W41 | 110,185 | 19,758 | 11,283 | 0 | 8,475 |
| **W40-W41** | 210,910 | 39,334 | 22,561 | 0 | 16,773 |

## What each new rule adds (W35-W39)

| v5 rule (first that fires) | linked: added | linked: removed | all tickets: added | all tickets: removed |
|---|---:|---:|---:|---:|
| physical damage | 0 | 63 | 0 | 798 |
| not the PC: store device | 0 | 133 | 0 | 45,738 |
| replacement: routine request | 0 | 0 | 0 | 0 |
| replacement: failure | 0 | 0 | 0 | 0 |
| tie: hardware fix | 0 | 0 | 0 | 0 |
| fix: hardware work | 0 | 0 | 0 | 0 |
| work notes: hardware work | 0 | 0 | 0 | 0 |
| network fault on the PC | 0 | 0 | 0 | 0 |

v5 adds **0** linked device-health tickets in W35-W39 (v4 1,335 -> v5
1,139) and removes 196 (store devices, routine requests and physical damage v4
called device health); over all tickets 0 added and 46,536 removed. Each ticket is
counted under the first rule that fires.

**Physical damage:** 147 linked W35-W39 tickets
(63 of them device health in v4) on
135 PCs; 1,777 over all
tickets. W40-W41 (record): 72 linked,
860 over all tickets. Under v5 the PCs with such a ticket by the
cut-off (135) would be left out of training.

W40-W41, for the record:

| v5 rule (first that fires) | linked: added | linked: removed | all tickets: added | all tickets: removed |
|---|---:|---:|---:|---:|
| physical damage | 0 | 35 | 0 | 396 |
| not the PC: store device | 0 | 46 | 0 | 16,377 |
| replacement: routine request | 0 | 0 | 0 | 0 |
| replacement: failure | 0 | 0 | 0 | 0 |
| tie: hardware fix | 0 | 0 | 0 | 0 |
| fix: hardware work | 0 | 0 | 0 | 0 |
| work notes: hardware work | 0 | 0 | 0 | 0 |
| network fault on the PC | 0 | 0 | 0 | 0 |

## Counts per issue type (linked tickets)

**W35-W39**

| issue type | v4 tickets | v4 device health | v5 tickets | v5 device health |
|---|---:|---:|---:|---:|
| Access / Account | 4,565 | 0 | 4,560 | 0 |
| Software / Application | 4,175 | 0 | 4,105 | 0 |
| Peripheral / Accessory | 2,111 | 0 | 2,111 | 0 |
| Network | 1,833 | 0 | 1,826 | 0 |
| Hardware Fault (DH type) | 858 | 858 | 678 | 678 |
| Performance / Slowness (DH type) | 172 | 172 | 167 | 167 |
| Boot / Power (DH type) | 153 | 153 | 147 | 147 |
| Physical damage | 0 | 0 | 147 | 0 |
| Not the PC (store device) | 0 | 0 | 133 | 0 |
| Other | 127 | 0 | 125 | 0 |
| Disk / Storage (DH type) | 87 | 87 | 87 | 87 |
| Crash / Freeze (DH type) | 65 | 65 | 60 | 60 |

DH types: v4 Boot / Power, Crash / Freeze, Disk / Storage, Hardware Fault, Performance / Slowness; v5 adds Network adapter (PC). In v5 a ticket of another type can be device health through rules c, 6 and 7 (its v5 type is then its best device-health keyword class, else Hardware Fault).

**W40-W41 (record)**

| issue type | v4 tickets | v4 device health | v5 tickets | v5 device health |
|---|---:|---:|---:|---:|
| Access / Account | 1,655 | 0 | 1,653 | 0 |
| Software / Application | 1,648 | 0 | 1,613 | 0 |
| Peripheral / Accessory | 871 | 0 | 871 | 0 |
| Network | 729 | 0 | 729 | 0 |
| Hardware Fault (DH type) | 331 | 331 | 257 | 257 |
| Physical damage | 0 | 0 | 72 | 0 |
| Performance / Slowness (DH type) | 72 | 72 | 70 | 70 |
| Other | 57 | 0 | 57 | 0 |
| Disk / Storage (DH type) | 47 | 47 | 47 | 47 |
| Not the PC (store device) | 0 | 0 | 46 | 0 |
| Boot / Power (DH type) | 47 | 47 | 44 | 44 |
| Crash / Freeze (DH type) | 25 | 25 | 23 | 23 |

DH types: v4 Boot / Power, Crash / Freeze, Disk / Storage, Hardware Fault, Performance / Slowness; v5 adds Network adapter (PC). In v5 a ticket of another type can be device health through rules c, 6 and 7 (its v5 type is then its best device-health keyword class, else Hardware Fault).

## Whole-unit replacements and similar requests (rule 6, W35-W39)

"ncr - windows hardware - whole unit replacement" has 636 linked W35-W39 tickets
(761 over all tickets; the 543 in DATA_INVENTORY.md were counted
with v4's link on the data that inventory covered). Split (printer whole-unit replacements are left out as peripherals):

| pattern | class | linked tickets | device health v4 | device health v5 | all tickets |
|---|---|---:|---:|---:|---:|
| whole-unit | failure | 404 | 76 | 76 | 449 |
| whole-unit | routine | 32 | 1 | 1 | 36 |
| whole-unit | unclear | 193 | 5 | 5 | 264 |
| other replacement / request | failure | 167 | 95 | 95 | 324 |
| other replacement / request | routine | 67 | 19 | 19 | 116 |
| other replacement / request | unclear | 51 | 16 | 16 | 187 |

**v4's tie rule sent 773 linked W35-W39 tickets to Network** (a device-health
class tied with Network; 5,977 over all tickets), **510
of them whole-unit replacements**. Under v5, 0 of the 773
are device health (0 of the whole-unit ones); by rule:
unchanged 767, physical damage 6.

## PCs whose label changes (W35-W39)

Of 10,348 PCs with a linked ticket opened in W35-W39, 9,334
had only non-device-health tickets under v4 (other-ticket PCs). **0 of them
become device-health PCs under v5.** 61 PCs lose their only device-health ticket
(store devices, routine requests or physical damage). Device-health PCs: v4 1,014, v5 953. These
are other-ticket PCs - the group the pull check found busier (CPU) than clean PCs. Examples were not rebuilt.

## Review and hand check

- Anonymised W35-W39 examples of every v5 rule and of the replacement split: `runs/2026-10-22_label/review_examples.md`
  (120 rows, hashed IDs, masked text, privacy-scanned).
- Blind label check (decides v4 vs v5 and which v5 rules stay): `scripts/build_label_check.py` ->
  `runs/<date>_label_check/` (label sheet, second-rater sheet, guide, draft gold-protocol amendment); scored by
  `scripts/score_label_check.py` after the sheets are filled.
