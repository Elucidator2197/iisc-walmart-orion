#!/bin/bash
# allpc_compare_v1: all remaining drivers in order, one at a time. A driver that fails is retried (up to 6 times, every setting is saved, a rerun skips saved work); only the free-disk stop (exit 3) ends the chain.
cd <path>
PY=.venv/bin/python
S=docs/build_log/ALLPC_COMPARE_V1_scripts
L=results/allpc_compare_v1
rm -f $L/chain_main.failed $L/chain_main.done
step() { name=$1; shift; n=0
  while true; do n=$((n+1)); echo "$(date '+%F %T') start $name (attempt $n)" >> $L/chain_main.log
    "$@" >> $L/$name.log 2>&1; rc=$?
    [ $rc -eq 0 ] && return 0
    echo "$(date '+%F %T') $name exit $rc" >> $L/chain_main.log
    if [ $rc -eq 3 ] || [ $n -ge 6 ]; then echo "FAILED $name rc=$rc $(date '+%F %T')" > $L/chain_main.failed; exit 1; fi
    sleep 30
  done; }
step drive_e_detect $PY -I $S/drive_e.py detect
step drive_e_fuse $PY -I $S/drive_e.py fuse F3
step drive_f $PY -I $S/drive_f.py
step drive_g $PY -I $S/drive_g.py
echo "$(date '+%F %T') all drivers done" >> $L/chain_main.log
echo DONE > $L/chain_main.done
