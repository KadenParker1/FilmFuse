from pathlib import Path

import pytest

from app.services import content_recommender as cr
from eval.data import Dataset
from eval.experiments import cal_deck


@pytest.fixture(autouse=True)
def no_database(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ML_DATABASE_URL", raising=False)
    monkeypatch.setattr(cal_deck, "DECK_SIZE", 8)


def test_run_reports_every_variant_and_restores_the_share(tiny_dataset: Dataset) -> None:
    before = cr.CALIBRATION_EXPLORE_SHARE
    out = cal_deck.run(tiny_dataset, shares=["0", "0.4"], n_users=50, seed=1, test_fraction=0.2)
    assert list(out) == ["current", "0", "0.4"]
    for m in out.values():
        assert 0.0 <= m["seen_rate"] <= 1.0
        assert 0.0 <= m["outside_share"] <= 1.0
        assert m["answered_genres"] >= 0 and m["users"] > 0
    assert cr.CALIBRATION_EXPLORE_SHARE == before


def test_deck_metrics() -> None:
    ob = cal_deck.Onboarding(
        user=1,
        uuid=cal_deck.user_uuid(1),
        genre_prefs={28: 9, 35: 4},
        favourites=[],
        rated={1: 8, 2: 5, 3: 9},
        train_scores={},
        relevant=set(),
    )
    genres = {1: (28,), 2: (35,), 3: (18, 28), 4: (28,)}
    m = cal_deck.deck_metrics(ob, [1, 2, 3, 4], genres)
    assert m["seen_rate"] == 0.75
    assert m["answered_genres"] == 3.0  # first genres 28, 35, 18
    assert m["outside_share"] == pytest.approx(2 / 3)  # 35 and 18 aren't liked (>= 7)


def test_main_prints_a_table(tiny_data_dir: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cal_deck.main(["--data", str(tiny_data_dir), "--quick", "--shares", "0.4"]) == 0
    out = capsys.readouterr().out
    assert "variant" in out and "current" in out and "0.4" in out
