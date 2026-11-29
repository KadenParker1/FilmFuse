"""Rating-deck experiment (cal-deck): fit the onboarding deck to stated genres and favourites,
with an explore lane (owner direction 2026-11-29).

Simulated onboarding for each sampled MovieLens user (TRAIN data only defines what they "say"):
  * stated genre scores = `derive_genre_prefs` over their train ratings; favourites = their top
    `N_FAVOURITES` train movies (rated >= 8), sent as already seen, like core-api does;
  * a `DECK_SIZE`-card deck from `calibration_candidates`, answered from their real history:
    a movie they rated anywhere (train or test) counts as seen.

Metrics per variant (mean over users):
  seen_rate        share of cards the user had rated - the main goal (cards they can answer)
  answered_genres  distinct first genres among the answered cards (breadth of what we learn)
  outside_share    share of answered cards whose first genre is not one they scored >= 7
                   (are we learning beyond what they told us?)
  ndcg@10          the live recommender after onboarding = stated genres + favourites + the deck
                   answers they gave from TRAIN ratings; scored on their test ratings >= 8, with
                   every deck card left out of candidates and relevant items (no leak)

Variants: `current` (the old plain genre spread, i.e. no taste used) and the two-lane deck at
each explore share in `--shares` (0 = likely-seen lane only).

    python -m eval.experiments.cal_deck                      # ml-latest-small, seed 42
    python -m eval.experiments.cal_deck --seed 7 --test-fraction 0.25
    python -m eval.experiments.cal_deck --data eval/data/ml-32m-u3000-s1 --quick

With ML_DATABASE_URL set, movies get the live TMDB features (genres, keywords, votes) like
production; the deck is drawn only from MovieLens movies so "seen" can be checked.
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from app.models.contract import (
    CalibrationCandidatesRequest,
    Favorite,
    GenrePref,
    Rating,
    UserVectorRequest,
)
from app.services import content_recommender as cr
from app.services.catalog import InMemoryCatalog, InMemoryTasteStore, UserTaste
from eval import metrics
from eval.builders import derive_genre_prefs, user_uuid
from eval.data import Dataset, RatingEvent
from eval.split import Split, eligible_users, relevant_items, sample_users, temporal_split

DECK_SIZE = 30
N_FAVOURITES = 3
FAVOURITE_MIN = 8
POOL_SIZE = 1000  # downstream candidates: most-rated train movies, like core-api's pool
K = 10


@dataclass
class Onboarding:
    user: int
    uuid: UUID
    genre_prefs: dict[int, int]
    favourites: list[RatingEvent]
    rated: dict[int, int]  # train + test: what the user has seen
    train_scores: dict[int, RatingEvent]
    relevant: set[int]


def onboarding(user: int, split: Split, dataset: Dataset) -> Onboarding:
    train = split.train[user]
    prefs = {p.genre_id: p.score for p in derive_genre_prefs(train, dataset.movies)}
    favs = sorted(
        (r for r in train if r.score >= FAVOURITE_MIN),
        key=lambda r: (-r.score, -r.timestamp, r.movie_id),
    )[:N_FAVOURITES]
    rated = {r.movie_id: r.score for r in train + split.test[user]}
    return Onboarding(
        user=user,
        uuid=user_uuid(user),
        genre_prefs=prefs,
        favourites=favs,
        rated=rated,
        train_scores={r.movie_id: r for r in train},
        relevant=relevant_items(split.test[user]),
    )


def build_recommender(dataset: Dataset, split: Split) -> cr.ContentRecommender:
    from eval.harness import EvalTrainingData

    rec = cr.ContentRecommender(InMemoryCatalog([]))
    url = os.environ.get("ML_DATABASE_URL")
    if url:
        from app.services.catalog import PostgresCatalog

        tmdb = PostgresCatalog(url, background_refresh=False)
        rec.metadata_catalog = InMemoryCatalog(tmdb.get_many(dataset.movies).values())
    rec.prepare_for_eval(
        EvalTrainingData(
            movies=dataset.movies,
            train={user_uuid(u): ev for u, ev in split.train.items()},
        )
    )
    return rec


def deal(rec: cr.ContentRecommender, ob: Onboarding, variant: str) -> list[int]:
    """The deck for one user. `current` = no taste (the plain genre spread); otherwise the explore
    share as a string."""
    if variant == "current":
        taste = UserTaste()
    else:
        cr.CALIBRATION_EXPLORE_SHARE = float(variant)
        taste = UserTaste(
            loved=[r.movie_id for r in ob.favourites],
            genre_prefs=ob.genre_prefs,
            n_signals=len(ob.favourites),
        )
    store = rec.tastes
    rec.tastes = InMemoryTasteStore({ob.uuid: taste})
    try:
        req = CalibrationCandidatesRequest(
            user_id=ob.uuid, seen_movie_ids=[r.movie_id for r in ob.favourites], k=DECK_SIZE
        )
        return rec.calibration_candidates(req).movie_ids
    finally:
        rec.tastes = store


def downstream_ndcg(
    rec: cr.ContentRecommender, ob: Onboarding, deck: list[int], pool: list[int]
) -> float | None:
    """NDCG@10 after onboarding with this deck's TRAIN answers; None without a relevant item."""
    answers = [ob.train_scores[m] for m in deck if m in ob.train_scores]
    fav_ids = {f.movie_id for f in ob.favourites}
    events = ob.favourites + [a for a in answers if a.movie_id not in fav_ids]
    shown = set(deck) | fav_ids
    relevant = ob.relevant - shown
    if not relevant:
        return None
    vector = rec.build_user_vector(
        UserVectorRequest(
            user_id=ob.uuid,
            genre_prefs=[GenrePref(genre_id=g, score=s) for g, s in sorted(ob.genre_prefs.items())],
            favorites=[
                Favorite(movie_id=f.movie_id, rank=i + 1) for i, f in enumerate(ob.favourites)
            ],
            ratings=[
                Rating(
                    movie_id=r.movie_id,
                    score=r.score,
                    source="onboarding_swipe",
                    created_at=datetime.fromtimestamp(r.timestamp, tz=UTC),
                )
                for r in answers
            ],
        )
    ).vector
    ordered = sorted(events, key=lambda r: -r.score)
    store = rec.tastes
    rec.tastes = InMemoryTasteStore(
        {
            ob.uuid: UserTaste(
                loved=[r.movie_id for r in ordered if r.score >= cr.LOVED_MIN_SCORE],
                disliked={r.movie_id for r in events if r.score <= cr.DISLIKED_MAX_SCORE},
                n_signals=len(events),
                ratings={r.movie_id: float(r.score) for r in answers},
                genre_prefs=ob.genre_prefs,
            )
        }
    )
    try:
        from app.models.contract import UserRecommendationRequest

        recs = rec.recommend_for_user(
            UserRecommendationRequest(
                user_id=ob.uuid,
                vector=vector,
                candidate_movie_ids=[m for m in pool if m not in shown],
                exclude_movie_ids=sorted(shown),
                k=K,
            )
        )
    finally:
        rec.tastes = store
    return metrics.ndcg_at_k([r.movie_id for r in recs.results], relevant, K)


def deck_metrics(ob: Onboarding, deck: list[int], genres: dict[int, tuple[int, ...]]) -> dict:
    answered = [m for m in deck if m in ob.rated]
    liked = {g for g, s in ob.genre_prefs.items() if s >= cr.CALIBRATION_LIKED_MIN}
    firsts = [genres[m][0] for m in answered if genres.get(m)]
    return {
        "seen_rate": len(answered) / len(deck) if deck else 0.0,
        "answered_genres": float(len(set(firsts))),
        "outside_share": (sum(g not in liked for g in firsts) / len(firsts)) if firsts else 0.0,
    }


def run(
    dataset: Dataset,
    *,
    shares: list[str],
    n_users: int,
    seed: int,
    test_fraction: float,
) -> dict[str, dict[str, float]]:
    split = temporal_split(dataset.ratings, test_fraction, 20)
    users = sample_users(eligible_users(split), n_users, seed)
    rec = build_recommender(dataset, split)
    genre_of = {m: f.genre_ids for m, f in rec.catalog.get_many(dataset.movies).items()}
    counts: dict[int, int] = {}
    for ev in split.train.values():
        for r in ev:
            counts[r.movie_id] = counts.get(r.movie_id, 0) + 1
    pool = sorted(counts, key=lambda m: (-counts[m], m))[:POOL_SIZE]
    obs = [onboarding(u, split, dataset) for u in users]
    obs = [ob for ob in obs if ob.favourites]  # onboarding needs favourites
    original = cr.CALIBRATION_EXPLORE_SHARE
    out: dict[str, dict[str, float]] = {}
    try:
        for variant in ["current", *shares]:
            rows = []
            ndcgs = []
            for ob in obs:
                deck = deal(rec, ob, variant)
                rows.append(deck_metrics(ob, deck, genre_of))
                score = downstream_ndcg(rec, ob, deck, pool)
                if score is not None:
                    ndcgs.append(score)
            out[variant] = {key: metrics.mean([r[key] for r in rows]) for key in rows[0]} | {
                "ndcg@10": metrics.mean(ndcgs),
                "users": float(len(obs)),
            }
    finally:
        cr.CALIBRATION_EXPLORE_SHARE = original
    return out


def main(argv: list[str] | None = None) -> int:
    from eval.data import DEFAULT_DATA_DIR, load_movielens

    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--data", default=None)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--test-fraction", type=float, default=0.2)
    p.add_argument("--quick", action="store_true", help="200 users")
    p.add_argument("--shares", default="0,0.2,0.4,0.6")
    args = p.parse_args(argv)
    dataset = load_movielens(args.data or DEFAULT_DATA_DIR)
    result = run(
        dataset,
        shares=[s.strip() for s in args.shares.split(",") if s.strip()],
        n_users=200 if args.quick else 10_000,
        seed=args.seed,
        test_fraction=args.test_fraction,
    )
    print(f"{'variant':>8} {'seen':>6} {'genres':>7} {'outside':>8} {'ndcg@10':>8} users")
    for name, m in result.items():
        print(
            f"{name:>8} {m['seen_rate']:6.3f} {m['answered_genres']:7.2f}"
            f" {m['outside_share']:8.3f} {m['ndcg@10']:8.4f} {int(m['users'])}"
        )
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
