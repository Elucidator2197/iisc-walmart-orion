"""ROUNDS step 1 / step 7: the code hash, config hash and job key of every setting of every contest, computed with the runner's own functions (ContestRunner._code_hash,
._config_hash, ew.core.hashing.job_key, provider.frame_hash). Writes nothing but the one JSON file named on the command line. Run it as
    PYTHONPATH=src .venv/bin/python docs/build_log/scripts/hash_snapshot.py results/_runs/hash_before.json
and again (hash_after.json) after the round code is built; tests/unit/test_rounds_hashes.py compares the two."""
import hashlib, json, sys
from ew.contest.grid import expand_grid
from ew.core import config, hashing, paths
from ew.predictor import contests, studies

def snapshot(contest_names=None):
    project = config.load_project_config()
    out = {"contests": {}, "project_yaml_sha256": hashing.sha256_file(paths.get_root() / "configs" / "project.yaml") if hasattr(hashing, "sha256_file") else None}
    for e in project["run_order"]:
        name = e["contest"]
        if contest_names and name not in contest_names:
            continue
        r = contests.make_runner(name, readonly=True)
        cfg = r.contest_cfg
        settings = expand_grid(cfg)
        scales = ["dev", "full"] if e.get("dev") else ["full"]
        keys_variant = (cfg.get("study") or {}).get("frame_variant") or []
        rec = {"config_hash": r._config_hash, "code_hash": {}, "settings": len(settings), "scales": scales, "job_keys": {}, "frame_hash": {}}
        for c in sorted({s.candidate_name for s in settings}):
            rec["code_hash"][c] = r._code_hash(c)
        for sc in scales:
            folds, seeds = r.folds_and_seeds(sc)
            keys = []
            for s in settings:
                variant = studies.variant_of(s, keys_variant) if keys_variant else {}
                tag = sc + ":" + json.dumps(variant, sort_keys=True)
                if tag not in rec["frame_hash"]:
                    try:
                        rec["frame_hash"][tag] = r.provider.frame_hash(scale=sc, variant=variant)
                    except FileNotFoundError as exc:        # calibration and lists: the frame hash is the hash of the predictor winner's saved rows, which do not exist before the predictor ran
                        rec["frame_hash"][tag] = "not computable before the source contest ran: " + str(exc)[-80:]
                fh = rec["frame_hash"][tag]
                if fh.startswith("not computable"):
                    continue
                for f in folds:
                    for sd in seeds:
                        keys.append(hashing.job_key(contest=name, candidate=s.candidate_name, params=s.params, fold=f, seed=sd, scale=sc, frame_hash=fh,
                                                    code_hash=rec["code_hash"][s.candidate_name], variant=variant, config_hash=r._config_hash))
            rec["job_keys"][sc] = {"count": len(keys), "sha256": hashlib.sha256("\n".join(keys).encode()).hexdigest(), "keys": keys}
        out["contests"][name] = rec
    return out

if __name__ == "__main__":
    only = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    snap = snapshot(only)
    with open(sys.argv[1], "w") as f:
        json.dump(snap, f)
    print({n: (c["settings"], {s: v["count"] for s, v in c["job_keys"].items()}) for n, c in snap["contests"].items()})
