"""Run the stock image policy and log completed rollouts for a VNC reconnect test."""

import itertools
import logging
from functools import partial
from pathlib import Path

from tmrl.config import config_constants as cfg
from tmrl.config import config_objects as cfg_obj
from tmrl.envs import GenericGymEnv
from tmrl.networking import RolloutWorker


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", force=True)
    weights = Path(cfg.WEIGHTS_FOLDER) / "SAC_4_imgs_pretrained.tmod"
    if not weights.is_file():
        raise FileNotFoundError(weights)

    worker = RolloutWorker(
        env_cls=partial(
            GenericGymEnv, id=cfg.RTGYM_VERSION, gym_kwargs={"config": cfg_obj.CONFIG_DICT}
        ),
        actor_module_cls=cfg_obj.POLICY,
        device="cpu",
        model_path=str(weights),
        obs_preprocessor=cfg_obj.OBS_PREPROCESSOR,
        standalone=True,
    )
    for episode in itertools.count(1):
        worker.run_episode(max_samples=300)
        logging.info(
            "Episode %d: %d steps, return %.3f",
            episode,
            worker.buffer.stat_test_steps,
            worker.buffer.stat_test_return,
        )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logging.info("Stopped rollout smoke test")
