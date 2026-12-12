"""hybrid-v8: what "For you" temperature costs offline (experiment only).

The served recommender samples picks with Gumbel noise (FOR_YOU_TEMPERATURE); the class default is
0 so the harness is deterministic. These factories turn it on to measure the accuracy price of the
variety. Seeded, so a run repeats.

    python -m eval.experiment run --quick --name temp-0.5 --data eval/data/ml-32m-u3000-s2 \\
        --pool-size 10000 --recommender eval.experiments.temperature:make_t05
"""

from __future__ import annotations

import numpy as np

from app.services.catalog import InMemoryCatalog
from app.services.content_recommender import ContentRecommender


def _factory(t: float):
    def make() -> ContentRecommender:
        return ContentRecommender(InMemoryCatalog([]), temperature=t, rng=np.random.default_rng(0))

    return make


make_t025 = _factory(0.25)
make_t03 = _factory(0.3)
make_t05 = _factory(0.5)
make_t1 = _factory(1.0)
