# Trackmania RL project plan

The first milestone is to run the shipped image based SAC policy and start a fresh SAC training run on the simulator host. Then repeat the worker checks on the Steam Deck with the simulator host as the learner. Compare the two setups before allocating supercomputer time or changing the training stack.

Use `~/TMRL/tmrl` on the simulator host as the active checkout and `~/TMRL/.venv/bin/python` for TMRL. Upstream `master` is the baseline (v0.7.1, `10266a7` at the time of setup). `original-experiment` preserves commit `fd9bb6f`, and `ppo-experiment` contains the separate experimental actor at `tmrl/tuto/competition/experimental_ppo_actor.py`. Trackmania, OpenPlanet, the maps, and pretrained weights are present on disk. The previous configuration and checkpoint are in `~/TmrlData`.

## Progress checklist

Mark a step complete when its result is verified. Keep brief results here and put operating commands in the [the simulator host display runbook](simulator-display/README.md).

**Next:** Set up the Steam Deck worker using the [Deck guide](simulator-display/STEAM_DECK.md), then compare a split trial with the completed simulator baseline.

### 1. Graphical session and game I/O

- [x] Pass TMRL's install check and confirm PyTorch sees the RTX 3090 with CUDA.
- [x] Prototype a separate Xorg display on `:1` and verify direct RTX 3090 rendering. After reboot, the loaded NVIDIA driver and installed libraries matched at `580.196.11`.
- [x] Connect macOS Screen Sharing through the approved network or VPN, SSH forwarding, and loopback-only VNC. Tune VNC input and refresh. The user confirmed that clicks stayed more responsive after closing and reopening the viewer.
- [x] Launch Steam and Trackmania on `:1` and confirm the game is windowed.
- [x] Find and capture the live Trackmania window with TMRL on the simulator host. A 30-capture spot check with VNC connected measured a 2.04 ms median and a 5.03 ms maximum. This measured image capture alone.
- [x] Confirm the desktop, VNC listener, and game window survive a Mac Wi-Fi disconnect. The runbook documents how to test and rebuild the tunnel. A later deliberate closure of Mac Screen Sharing and its SSH tunnel confirmed a successful viewer reconnect.
- [x] Verify OpenPlanet telemetry in a loaded track. OpenPlanet 1.29.20 loaded the upstream signed `TMRL_GrabData` v0.3, and the stock TMRL client decoded three complete 11-float frames from `127.0.0.1:9000`. The old v0.2 plugin stalled at its deprecated readiness call.
- [x] Verify virtual gamepad input in Trackmania. The device rule grants the worker access to the virtual Xbox 360 controller's input event node. In-game telemetry confirmed acceleration, analog steering, and braking on `tmrl-test`.
- [x] Confirm a live rollout worker survives a Mac disconnect and reconnect. Mac Screen Sharing and its SSH tunnel were closed and rebuilt. VNC reconnected after 69 seconds, and the same worker logged 11 episodes during the gap. Those episodes ran before the worker's controller was recreated with the new permissions. The retained log is `~/TMRL/tmrl-runtime/rollout-smoke.log`.
- [x] Make the separate display and VNC setup persistent across host reboots. Xorg, Openbox, and loopback VNC started automatically after reboot. Confirmed direct RTX 3090 rendering, the VNC protocol greeting, and fresh virtual-controller access. Trackmania relaunched, TMRL captured its window, and the signed telemetry plugin reopened its listener.

The reboot exposed a path typo in the render-node ACL rule. After reinstalling
the corrected rule, the worker user could read and write the RTX 3090 render
node and a newly created virtual gamepad event node.

### 2. Baseline and hardware trials

- [x] Load `tmrl-test` with the documented camera view and pass `--check-environment`. The bounded check logged 162 steps with four image frames and finite rewards. Gymnasium warned about the image dtype and the checker's `None` action.
- [x] Drive with `SAC_4_imgs_pretrained` on CPU and record the worker-only timing benchmark. Three episodes collected 2,131 transitions at 18.66/s including resets. The stock benchmark reported a 50.00 ms cadence, 1.85 ms inference, 0.37 ms control, and 2.42 ms observation retrieval as running averages. Window capture medians were 0.27–0.43 ms and p95s were 0.62–1.06 ms. Three FPS samples were near 150 at the configured cap.
- [x] Start fresh local SAC training on the simulator host using `tmrl-train` and CUDA. The run started with empty replay, saved after 800 updates, then resumed at epoch 2 and completed epoch 3. The final checkpoint held 1,937 samples and 1,200 CUDA updates. All six round-level actor and critic losses were finite. The worker received six weight broadcasts, and its final weights matched the trainer's.
- [x] Record training throughput and compare rollout timing with the worker-only benchmark. The trainer averaged 20.8 updates/s outside its measured waits. Rollout cadence stayed near 50 ms with zero logged timeouts in both trials. Local logs and the preserved checkpoint are in `~/TMRL/tmrl-runtime/baseline-section2`.
- [ ] Verify the Steam Deck worker and approved network route, then repeat and compare the baseline with the simulator host as learner. The [Steam Deck setup guide](simulator-display/STEAM_DECK.md) covers the local checks and the split trial.
- [ ] Decide from the hardware trials whether to run a short supercomputer job.

| Simulator host measurement | Pretrained on `tmrl-test` | CUDA training on `tmrl-train` |
| --- | ---: | ---: |
| Transitions per second, including resets | 18.66 | 15.43 |
| Median of episode capture medians | 0.36 ms | 0.68 ms |
| Median of episode capture p95s | 0.99 ms | 3.17 ms |
| Game FPS, three spot readings | ~150 | 150 |
| Median GPU utilization / used memory | 37% / 2,848 MiB | 76% / 3,783 MiB |

The training rollout comparison covers eight post-warm-up episodes spanning
the trainer restart. GPU readings in that phase span first updates through
the resumed checkpoint. Episode lengths, maps, and policies differed, so the
wall-clock transition rates include different amounts of reset time. The Deck
split trial should use the same training-map settings on both setups before
making a supercomputer decision.

### 3. Algorithm progression and evaluation

- [ ] Establish a reproducible upstream SAC learning curve and record the evaluation protocol. A proposed protocol is in [reference PPO and evaluation](experiments/reference_ppo/README.md). A fresh SAC run is collecting on the simulator host in `~/TMRL/tmrl-runtime/sac-learning-seed42`; held-out evaluation and independent seeds remain outstanding.
- [x] Validate reference PPO on a small continuous control task, then run it with one Trackmania worker. SB3 2.7.1 improved mean deterministic Pendulum-v1 return from -1260.0 to -1001.3 over 20 fixed seeds after 100,352 steps; save/reload matched. A 512-step Trackmania smoke trial completed two PPO updates with finite logged losses; update pauses reset the race. This smoke trial is not a learning curve.
- [ ] Compare the custom PPO agent with reference PPO under the same evaluation conditions.

### 4. Custom PPO implementation

- [ ] Isolate PPO configuration and launch logic.
- [ ] Fix the Normal actor and action scoring.
- [ ] Add a scalar value network and wire up both optimizers.
- [ ] Collect ordered rollouts with policy versions and final observations.
- [ ] Compute advantages and return targets with correct episode boundaries.
- [ ] Replace the replay loop with PPO updates on fresh rollouts.
- [ ] Validate the agent on a small control task and then in Trackmania.
- [ ] Try VGG or ResNet encoders after the baseline is reproducible.

## 1. Get a graphical session on the simulator host

- **Preferred.** Set up a separate, persistent X11 display backed by the RTX 3090. Prototype it without changing the existing login display. Share this session with the Mac using a loopback only VNC listener and SSH forwarding over the approved network or VPN. Use the Mac for initial Steam and Ubisoft sign-in, game setup, and observation.
- **Fallback.** Share the simulator host's existing Xorg desktop using its installed `x11vnc` over the same SSH route. Connect to the login screen, sign in, and reattach to the user's display if GNOME switches displays. The physical monitor may show the shared desktop. Check what happens when the monitor sleeps and when the session locks.
- **Acceptance checks.** Confirm NVIDIA rendering in the chosen display, open Trackmania in windowed mode, and verify that TMRL can find and capture the game window, receive OpenPlanet telemetry, and inject virtual gamepad controls. Verify that the desktop, game, and worker remain usable after closing the Mac viewer and SSH tunnel, then reconnect. Start long running processes in a persistent session and keep logs on the simulator host.

## 2. Run the baseline and compare hardware

| Order | Game and rollout worker | TMRL server | Trainer | What the trial answers |
| --- | --- | --- | --- | --- |
| 1 | the simulator host | the simulator host | the simulator host | Can one machine sustain both game rendering and updates with stable rollout timing? |
| 2 | Steam Deck | the simulator host | the simulator host | Does splitting the workload improve collection enough to justify Deck setup and networking? |
| 3, if needed | the simulator host | the simulator host | Supercomputer | Does dedicated learner compute help when the simulator host is the better simulator? |
| 3, alternative | Steam Deck | A host reachable by both; the simulator host is a candidate | Supercomputer | Does the Deck remain a reliable simulator when experiments require more learner compute? |

1. On the simulator host, start with the shipped `SAC_4_imgs_pretrained` configuration, CPU policy inference, and the `tmrl-test` map in the documented camera view. Use `python -m tmrl --check-environment` to check observations and rewards and `python -m tmrl --test` to verify autonomous driving. Use the baseline environment's benchmark setting and `python -m tmrl --benchmark` to measure inference, control, capture, and timestep timing. See [getting started](readme/get_started.md).
2. Set a distinct run name for fresh SAC training, use `tmrl-train` with its matching reward, and start `python -m tmrl --server`, `--trainer`, and `--worker` with local networking and CUDA training. Check that samples reach the trainer, losses are finite, updated weights reach the worker, and a checkpoint can be saved and resumed. Compare timestep timeouts and capture latency against the worker only run. Record game FPS, GPU utilization and memory, transitions per second, and updates per second. Frequent delays relative to the preset's 50 ms step or stalled updates are reasons to move workloads apart.
3. Try the Deck as the worker after the simulator host trial. Use a desktop session with working capture, install or verify OpenPlanet and the TMRL plugin, copy the matching maps, and repeat the pretrained driving and timing checks. Verify a department-approved network route from the Deck to the simulator host before attempting a distributed run. VPN support and access to the TMRL service from SteamOS are unverified. Keep the worker and trainer on compatible TMRL versions and observation settings. Repeat the short SAC run and compare it with the simulator host alone.
4. Consider a supercomputer job when learner throughput is the measured bottleneck, or when larger models or parallel experiments justify it. Confirm that allocated compute nodes can reach the TMRL server through an approved route. Test a short GPU job, checkpoint on persistent storage, and verify resume across allocations before scheduling a long run. Compare end to end learning time, including waits for game samples and scheduler time.

## 3. Progression of algorithms and evaluation

1. **Pretrained SAC first.** Use the shipped image policy to validate the game pipeline. The shipped LIDAR policy is an optional lighter diagnostic with its own settings and camera view. Keep results for the two observation types separate.
2. **Train upstream SAC.** Start with the shipped image preset and a short smoke run, then establish a reproducible learning curve. REDQ-SAC is a later upstream comparison where the chosen observation interface supports it.
3. **Run a reference PPO implementation.** Use Stable-Baselines3 with TMRL's Gymnasium environment. Verify it on a small continuous control environment first, then use an observation adapter for Trackmania's images and telemetry. Start with one local worker and check how real time game state behaves across PPO update pauses. Consider RLlib if distributed PPO becomes a priority after the local baseline works.
4. **Compare the custom PPO implementation with the reference.** Start with a small CNN and continuous Normal policy. Try larger encoders and alternative distributions one at a time after the baseline works.

For Trackmania comparisons, pin the track, reward, observation mode, timestep, and evaluation policy. Record seeds, environment steps, wall time, episode return, progress or finish rate, and lap time for completed runs. Evaluate on the same held out test track with fixed conditions. Use a shared driving data budget to compare sample efficiency and report wall time separately.

## 4. Finish the custom PPO implementation

1. Put PPO configuration and launch logic in the experiment module or an experiment entry point. Supply defaults for the clip coefficient and model options, and validate observation and action shapes. Keep the original commit available as a reference.
2. Fix the Normal actor so it computes a valid standard deviation before creating the distribution. Return bounded actions for the game and expose a separate way to score the recorded actions during training. Keep the batch dimension intact. Use consistent log probabilities for the action transform, including the tanh correction if using squashed actions.
3. Replace the action conditioned critic with a scalar state value `V(obs)`. Wire optimizers and `get_actor()` to the actual policy and value objects. Update both networks and remove leftover SAC target network and entropy tuning code that the PPO implementation does not use.
4. Build an ordered rollout collector and buffer around TMRL. Record observations, applied actions, rewards, ending flags, old log probabilities, value estimates, and the identity of the policy that generated them. Retain each rollout's final observation for bootstrapping. For distributed collection, keep per-worker trajectory boundaries and gather each update's data under a fixed policy version.
5. Calculate generalized advantage estimates and return targets before shuffling. Stop bootstrapping at true termination. Bootstrap a time-limit truncation from its final observation while ending the advantage recursion there, so it cannot flow across a reset.
6. Replace the SAC replay loop for this experiment with a PPO cycle that collects fresh data, computes targets, runs a limited number of shuffled minibatch updates, and publishes the new weights. Score the same recorded action under old and new policies and compute the ratio as `exp(new_log_prob - old_log_prob)` before clipping. Keep the agent interface consistent with the chosen training loop. Stock `TrainingOffline` calls `train(batch)` and supplies replay batches, so adding an epoch argument alone will not provide PPO rollouts.
7. Verify ratio and log probability consistency, advantage handling at episode boundaries, finite losses, gradients and updates for both networks, and checkpoint and actor reload. Run the custom agent on the same small continuous control task as the reference before testing one local Trackmania worker. Check policy version handoffs before trying a split worker and trainer.
8. Add VGG or ResNet only after that baseline is reproducible. Correct VGG initialization and its undefined dropout setting. Pass image tensors into the encoders, adapt the stacked grayscale channels to the chosen backbone, and concatenate telemetry and past actions after encoding. Wire architecture selection into the policy, then measure inference latency and memory use before comparing learning curves.
