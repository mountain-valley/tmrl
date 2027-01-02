"""Single-process SB3 PPO experiment for TMRL's image environment."""
import argparse
import json
import time
from pathlib import Path

import gymnasium as gym
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback

from tmrl.config import config_constants as cfg
from tmrl.config import config_objects as cfg_obj
from tmrl.envs import GenericGymEnv


class ImageTelemetry(gym.ObservationWrapper):
    """Convert TMRL's tuple to SB3's image and scalar dictionary."""
    def __init__(self, env):
        super().__init__(env)
        spaces = env.observation_space.spaces
        if len(spaces) != 6 or spaces[3].shape != (4, 64, 64):
            raise ValueError(f'Expected four grayscale frames and two previous actions: {env.observation_space}')
        self.observation_space = gym.spaces.Dict({
            'image': gym.spaces.Box(0, 255, shape=(4, 64, 64), dtype=np.uint8),
            'telemetry': gym.spaces.Box(-np.inf, np.inf, shape=(9,), dtype=np.float32),
        })

    def observation(self, observation):
        image = np.asarray(observation[3], dtype=np.uint8)
        telemetry = np.concatenate([np.asarray(x, dtype=np.float32).reshape(-1)
                                    for i, x in enumerate(observation) if i != 3])
        return {'image': image, 'telemetry': telemetry}

    def pause_for_update(self):
        self.env.unwrapped.wait()


class PausedPPO(PPO):
    def train(self):
        # rtgym is real-time: neutralize and reset the race for every update.
        # Its wait() resets Trackmania, so resume with a fresh observation.
        start = time.monotonic()
        self.env.env_method('pause_for_update')
        super().train()
        self._last_obs = self.env.reset()
        self._last_episode_starts = np.ones(self.env.num_envs, dtype=bool)
        print(json.dumps({'event': 'update_pause', 'steps': self.num_timesteps,
                          'seconds': time.monotonic() - start}), flush=True)


class Record(BaseCallback):
    def __init__(self):
        super().__init__()
        self.started = time.monotonic()
        self.last = self.started
        self.ret = 0.0
        self.steps = 0

    def _on_step(self):
        self.ret += float(self.locals['rewards'][0])
        self.steps += 1
        if self.locals['dones'][0]:
            now = time.monotonic()
            print(json.dumps({'event': 'episode', 'total_steps': self.num_timesteps,
                              'steps': self.steps, 'return': self.ret,
                              'elapsed_s': now - self.last,
                              'truncated': bool(self.locals['infos'][0].get('TimeLimit.truncated', False))}), flush=True)
            self.ret = 0.0
            self.steps = 0
            self.last = now
        return True

    def _on_rollout_end(self):
        # Any unfinished episode is cut by PausedPPO.train().
        if self.steps:
            print(json.dumps({'event': 'update_boundary_partial_episode', 'total_steps': self.num_timesteps,
                              'steps': self.steps, 'return': self.ret}), flush=True)
            self.steps = 0
            self.ret = 0.0
            self.last = time.monotonic()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--steps', type=int, default=1024)
    p.add_argument('--rollout', type=int, default=256)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(1)
    env = ImageTelemetry(GenericGymEnv(id=cfg.RTGYM_VERSION, gym_kwargs={'config': cfg_obj.CONFIG_DICT}))
    model = PausedPPO('MultiInputPolicy', env, seed=args.seed, device='cpu',
                      n_steps=args.rollout, batch_size=64, n_epochs=4, verbose=1)
    try:
        model.learn(total_timesteps=args.steps, callback=Record())
        model.save(args.output / 'ppo_trackmania')
    finally:
        env.close()


if __name__ == '__main__':
    main()
