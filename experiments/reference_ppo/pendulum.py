"""Reproducible SB3 PPO sanity check on Pendulum-v1."""
import argparse
import json
from pathlib import Path

import gymnasium as gym
import numpy as np
import torch
from stable_baselines3 import PPO


def evaluate(model, seeds):
    returns = []
    env = gym.make('Pendulum-v1')
    try:
        for seed in seeds:
            obs, _ = env.reset(seed=seed)
            total = 0.0
            while True:
                action, _ = model.predict(obs, deterministic=True)
                obs, reward, terminated, truncated, _ = env.step(action)
                total += reward
                if terminated or truncated:
                    returns.append(float(total))
                    break
    finally:
        env.close()
    return returns


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--steps', type=int, default=100000)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(1)
    env = gym.make('Pendulum-v1')
    model = PPO('MlpPolicy', env, seed=args.seed, device='cpu', n_steps=1024,
                batch_size=64, verbose=0)
    seeds = list(range(1000, 1020))
    before = evaluate(model, seeds)
    model.learn(total_timesteps=args.steps)
    after = evaluate(model, seeds)
    model.save(args.output / 'ppo_pendulum')
    reloaded = PPO.load(args.output / 'ppo_pendulum', device='cpu')
    reload_returns = evaluate(reloaded, seeds)
    result = {'env': 'Pendulum-v1', 'seed': args.seed, 'evaluation_seeds': seeds,
              'steps': model.num_timesteps, 'before': before, 'after': after,
              'before_mean': float(np.mean(before)), 'after_mean': float(np.mean(after)),
              'reload_matches': bool(np.allclose(after, reload_returns)),
              'gymnasium': gym.__version__}
    (args.output / 'results.json').write_text(json.dumps(result, indent=2) + '\n')
    env.close()
    print(json.dumps(result, indent=2))
    if result['after_mean'] <= result['before_mean'] or not result['reload_matches']:
        raise SystemExit('PPO validation failed')


if __name__ == '__main__':
    main()
