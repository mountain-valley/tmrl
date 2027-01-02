"""Run bounded TMRL rollouts and log comparable timing on the two maps."""

import argparse
import json
import time
from functools import partial
from pathlib import Path

import numpy as np

from tmrl.config import config_constants as cfg
from tmrl.config import config_objects as cfg_obj
from tmrl.custom.tm.utils.window import WindowInterface
from tmrl.envs import GenericGymEnv
from tmrl.networking import RolloutWorker


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodes", type=int, default=3)
    parser.add_argument("--connected", action="store_true", help="Send training episodes and receive weights")
    args = parser.parse_args()
    if args.episodes < 1:
        parser.error("--episodes must be positive")
    if not args.connected and not Path(cfg.MODEL_PATH_WORKER).is_file():
        parser.error(f"Missing pretrained weights: {cfg.MODEL_PATH_WORKER}")

    capture_times = []
    screenshot = WindowInterface.screenshot

    def timed_screenshot(window):
        start = time.perf_counter()
        frame = screenshot(window)
        capture_times.append((time.perf_counter() - start) * 1000)
        return frame

    WindowInterface.screenshot = timed_screenshot
    config = {**cfg_obj.CONFIG_DICT, "benchmark": True}
    worker = RolloutWorker(
        env_cls=partial(GenericGymEnv, id=cfg.RTGYM_VERSION, gym_kwargs={"config": config}),
        actor_module_cls=cfg_obj.POLICY,
        sample_compressor=cfg_obj.SAMPLE_COMPRESSOR,
        obs_preprocessor=cfg_obj.OBS_PREPROCESSOR,
        device="cpu",
        standalone=not args.connected,
        max_samples_per_episode=cfg.RW_MAX_SAMPLES_PER_EPISODE,
    )
    for episode in range(1, args.episodes + 1):
        capture_times.clear()
        start = time.perf_counter()
        if args.connected:
            worker.collect_train_episode()
            steps = worker.buffer.stat_train_steps
            reward = worker.buffer.stat_train_return
            worker.send_and_clear_buffer()
            updates = worker.update_actor_weights()
        else:
            worker.run_episode()
            steps = worker.buffer.stat_test_steps
            reward = worker.buffer.stat_test_return
            updates = 0
        elapsed = time.perf_counter() - start
        benchmark = worker.env.unwrapped.benchmarks()
        print(json.dumps({
            "episode": episode,
            "steps": steps,
            "return": float(reward),
            "elapsed_s": elapsed,
            "actor_updates_received": updates,
            "capture_count": len(capture_times),
            "capture_median_ms": float(np.median(capture_times)),
            "capture_p95_ms": float(np.percentile(capture_times, 95)),
            "rtgym_seconds": benchmark,
        }), flush=True)


if __name__ == "__main__":
    main()
