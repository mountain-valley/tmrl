"""Seed process RNGs before launching the upstream TMRL CLI."""
import os
import random
import runpy
import sys

import numpy as np
import torch

seed = int(os.environ.get('TMRL_EXPERIMENT_SEED', '42'))
random.seed(seed)
np.random.seed(seed)
torch.manual_seed(seed)
if torch.cuda.is_available():
    torch.cuda.manual_seed_all(seed)
print(f'TMRL_EXPERIMENT_SEED={seed}; PYTHONHASHSEED={os.environ.get("PYTHONHASHSEED", "unset")}', flush=True)
sys.argv[0] = 'tmrl'
runpy.run_module('tmrl', run_name='__main__')
