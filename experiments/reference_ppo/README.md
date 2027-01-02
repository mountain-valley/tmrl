# Reference PPO and evaluation

The local reference sanity check uses Stable-Baselines3 2.7.1 on
`Pendulum-v1`. Install it in the project venv with
`../.venv/bin/pip install stable-baselines3==2.7.1`, then run:

```bash
../.venv/bin/python experiments/reference_ppo/pendulum.py --output ../tmrl-runtime/ppo-pendulum
```

It evaluates the untrained and trained deterministic policies on the same 20
seeds, saves and reloads the model, and checks for improvement and matching
reload returns. The default training seed is 42 and the requested budget is
100,000 steps; SB3 rounds this to its 1,024-step rollout length. This is a
sanity check, not a Trackmania comparison.

## Proposed Trackmania evaluation protocol

These conditions must be recorded and verified in actual runs before calling a
learning curve reproducible:

* Train on `tmrl-train` with the upstream image SAC preset and its matching
  reward trajectory. Preserve the exact map, reward file and configuration
  hashes, package versions, source revision and any local diff per run.
* Use four 64x64 grayscale frames, the same telemetry and action history,
  50 ms step and 1,000-step limit. Save checkpoints at a fixed environment-step
  budget; record actual collected steps and elapsed wall time for each one.
* Evaluate each frozen checkpoint without exploration for 20 episodes on
  `tmrl-test`, with the same camera, reset procedure and game settings. Record
  each episode's return, steps, termination/truncation, progress, finish and
  finish time where available. State explicitly if a metric is unavailable;
  do not infer a finish or lap time from reward alone. The held-out map needs
  a matching evaluation reward trajectory, separately hashed and kept fixed;
  the training map's trajectory is not automatically valid for it.
* Run at least three independent training seeds and report each seed's curve
  and aggregate uncertainty at common collected-step budgets. Record Python,
  NumPy, PyTorch and environment seeds and determinism settings. Trackmania's
  interface currently ignores its reset seed, so seed values do not establish
  identical game states; document reset conditions and nondeterminism.
* Compare PPO and SAC at equal collected training steps and report elapsed
  time separately, including update pauses. Record the checkpoint identity
  and evaluation timestamp. Evaluation episodes do not enter training.

The existing section 2 SAC run was a short checkpoint and throughput smoke
test; it did not produce this learning curve. A 512-step Trackmania PPO smoke
trial completed two updates on `tmrl-train`; the logged losses were finite and
the update pauses took 2.82 and 2.74 seconds including the reset. The adapter
in `trackmania.py` was also checked with a synthetic environment. It resets the
race at each PPO update, so its partial episodes are logged separately and
must not be treated as complete evaluation episodes. The proposed evaluation
protocol remains to be verified.

## Fresh SAC run on the simulator host

The `sac-learning-seed42` runtime directory contains an isolated copy of the
section 2 training config and reward. The trainer uses RNG seed 42 and runs at
most 10 epochs, with 400 updates per epoch; the worker is bounded to 60
episodes. The relay is loopback-only. The trainer, worker and relay logs and
completed checkpoint copies are in that directory. A supervisor stops the
remaining processes if either the trainer or worker exits. The worker policy
RNG was not explicitly seeded, so this run alone does not establish full
reproducibility. The game reset seed is also ignored.

To inspect progress on the simulator host:

```bash
tail -f ~/TMRL/tmrl-runtime/sac-learning-seed42/trainer.log
```

To stop the trial, send Ctrl+C to its trainer; the supervisor will stop the
worker and relay. Updates since the last completed checkpoint may be lost.

```bash
tmux send-keys -t '=tmrl-curve-trainer' C-c
```
