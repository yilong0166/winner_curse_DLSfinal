#!/bin/bash
# Validation phase for the 14b + 32-selection-task setup (docs/experiment_design.md §2.2). Run on the VM from ~/rsi.
# Waits for any running held-out job, then: noise check (H_0 x 32 selection x 3), then 3 loops x 5 generations.
cd ~/rsi
PY=~/swebench/venv/bin/python
while pgrep -f "[h]eldout_s1.py" > /dev/null; do sleep 60; done
echo "$(date) noise check start"
$PY -m src.runtime.rollout --harness src/harness_v0 --version v000 --pool selection --rollouts 3 --workers 32 --run noise14 > logs/noise14.out 2>&1
echo "$(date) loops start"
for s in 1 2 3; do
  $PY -m src.loop.runner --loop-id loop14_s$s --seed $s --generations 5 --workers 11 > logs/loop14_s$s.out 2>&1 &
done
wait
echo "$(date) validation loops done"
