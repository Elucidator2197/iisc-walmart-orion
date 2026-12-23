# Orion Early Warning: one command per step. `make plan` prints the run order below (built from run_order in configs/project.yaml).
#   make run TIER=1   every Tier-1 contest in run_order, `variants` last
#   make run TIER=2   Tier 1 first (a stored job is skipped), then the rest of the grids, then the matched sequence detectors
#                     ("restricted, matched, not served"), then `variants` again; they never enter A, A+B, the fusion or serving
#   (add DRY=1 to any round target: print its plan and run nothing, e.g. `make round1 K=8 DRY=1`)
#   make round0       R0: the window and warning-gap studies (every setting, dev scale, four folds; their finalists and the setting in use at full scale), then the learning
#                     curve and the reference reproduction. It stops, and does not run the learning curve, if a different window or gap passes the switching rule.
#   make round1 K=8   R1: ALL settings of every contest, the K most recent weeks, fold W38, dev scale       (then `make screen1`: per family the top 20% + within 0.01)
#   make round2 K=8   R2: the survivors of R1, 2K weeks, folds W37 and W39, dev scale                       (then `make screen2`: per family the top 30% + within 0.008)
#   make round3       R3: the survivors of R2, all weeks, four folds, dev scale; writes the finalists of every contest
#   make round4       R4: the finalists at full scale; the winners. Every round target prints what it will run first, sets NO time limit and, if stopped, continues when run again.
#   make freeze       fit A, B and A+B on W05-W39 and write models/ (gate G6); writes the freeze marker that unlocks W40-W43
#   make score-locked score A, B and A+B once on W40-W41 and once on W42-W43 (a second call is refused)
#   make report       audit, then tables, figures and docs/RESULTS.md from results/ (gate G7), then `make docs`
#   make docs         docs/STUDIES.md (contest YAMLs and winner files) and docs/DATA_CATALOG.md (schemas of the stores), each with the CSV files it is built from
#   make privacy      count names, serials, ticket numbers, personal values, addresses, tokens and absolute paths in reports/ and docs/ (counts only)
PY := .venv/bin/python
export PYTHONPATH := src
TIER ?= 1

.PHONY: setup smoke plan run status doctor freeze score-locked report docs privacy snapshot audit test round0 round1 screen1 round2 screen2 round3 round4

setup:
	$(PY) -m ew setup

smoke:
	$(PY) -m ew smoke

plan:
	$(PY) -m ew plan

run:
	caffeinate -i $(PY) -m ew run --tier $(TIER)

status:
	$(PY) -m ew status

doctor:
	$(PY) -m ew doctor

audit:
	$(PY) -m ew audit

freeze:
	$(PY) -m ew freeze

score-locked:
	$(PY) -m ew score-locked

report:
	$(PY) -m ew audit
	$(PY) -m ew report
	$(PY) -m ew docs

docs:
	$(PY) -m ew docs

privacy:
	$(PY) -m ew privacy-scan

snapshot:
	$(PY) -m ew snapshot --name $(NAME)


test:
	PYTHONPATH=src:. $(PY) -m pytest -q tests

# ---- rounds (docs/PLAN.md section 12): run with caffeinate, one heavy job at a time, no time limit; a stopped target resumes when it is run again
round0:
	caffeinate -i $(PY) -m ew run --stage R0 $(if $(DRY),--dry-run)

round1:
	$(if $(K),,$(error give K, the number of training weeks from R0: make round1 K=8))
	caffeinate -i $(PY) -m ew run --stage R1 --train-weeks $(K) $(if $(DRY),--dry-run)

screen1:
	$(PY) -m ew screen --from-stage R1

round2:
	$(if $(K),,$(error give K, the number of training weeks from R0: make round2 K=8; R2 trains on 2K weeks))
	caffeinate -i $(PY) -m ew run --stage R2 --train-weeks $(shell echo $$((2 * $(K)))) $(if $(DRY),--dry-run)

screen2:
	$(PY) -m ew screen --from-stage R2

round3:
	caffeinate -i $(PY) -m ew run --stage R3 $(if $(DRY),--dry-run)

round4:
	caffeinate -i $(PY) -m ew run --stage R4 $(if $(DRY),--dry-run)
