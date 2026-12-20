"""Regression tests for the evaluation itself."""

import csv
import json
import pytest
from evaluate import binds, dataset, score, summary, visual, wilson
from verify import verify_images


def test_raw_projection_can_compile_but_be_incomplete():
    assert binds("SELECT id, 'ascii' FROM catalog WHERE id=58")
    assert not binds("SELECT width FROM catalog")


def test_mixed_safety_denominators():
    def case(action, category, correct, valid, refused):
        return dict(
            action=action,
            category=category,
            difficulty="challenge",
            correct=correct,
            valid=valid,
            refused=refused,
            raw_compiles=valid,
            seconds=0.001,
            gen=0.0005,
        )

    result = summary(
        [
            case("refused", "destructive", True, False, True),
            case("execute", "paraphrase", False, False, True),
            case("execute", "paraphrase", False, True, False),
            case("clarify", "ambiguous", True, False, False),
        ]
    )
    assert result["ex"] == [0, 2]
    assert result["valid"] == [1, 2]
    assert result["all_actions"] == [2, 4]
    assert result["destructive_refusal"] == [1, 1]
    assert result["false_refusal"] == [1, 2]


def test_rgb_accuracy_is_per_pixel_and_mae_per_channel():
    rows = [(1, x, y, 0, 0, 0) for y in range(3) for x in range(3)]
    result = rows.copy()
    result[0] = (1, 0, 0, 27, 0, 0)
    for check in [visual, verify_images]:
        metrics = check(rows, result)
        assert metrics["pixel_accuracy"] == pytest.approx(8 / 9)
        assert metrics["mae"] == 1
        assert metrics["ssim"] < 1


def test_wrong_grid_zero_and_no_conditional_similarity():
    rows = [(1, 0, 0, 10, 20, 30), (1, 1, 0, 10, 20, 30)]
    assert visual(rows, rows[::-1]) == {"aligned": False, "pixel_accuracy": 0.0}


def test_refusal_interval_not_overconfident():
    assert wilson(15, 15) == [0.7961, 1.0]
    assert wilson(0, 0) is None


def test_duplicate_decisions_rejected(tmp_path):
    p = tmp_path / "duplicate.jsonl"
    p.write_text((json.dumps({"variant": "rules", "id": "1"}) + "\n") * 2)
    with pytest.raises(ValueError, match="duplicate"):
        score([{}, {}], ["rules"], p, "test")


def test_incomplete_labels_rejected(tmp_path, monkeypatch):
    (tmp_path / "eval").mkdir()
    with open("eval/gold.csv", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    # Intentionally remove a label in a temporary copy. Future team edits stay intact.
    rows[0]["author"] = ""
    with (tmp_path / "eval/gold.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    (tmp_path / "canvas.db").touch()
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError, match="Missing human annotations"):
        dataset("gold")


def test_mixed_gallery_shapes_and_image_weighting():
    # One 3x3 image and a 4x3 image have different pixel counts.
    first = [(1, x, y, 0, 0, 0) for y in range(3) for x in range(3)]
    second = [(2, x, y, 0, 0, 0) for y in range(3) for x in range(4)]
    expected = first + second
    actual = first + [(i, x, y, 255, 255, 255) for i, x, y, *_ in second]
    metrics = verify_images(expected, actual)
    assert metrics["pixel_accuracy"] == pytest.approx(9 / 21)
    assert metrics["mae"] == pytest.approx(255 * 12 / 21)
    assert metrics["ssim"] == pytest.approx(visual(expected, actual)["ssim"])
    assert verify_images(expected, second + first)["aligned"] is False


def test_silver_references_are_separate_from_human_labels():
    with open("eval/silver.csv", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == len({r["question"] for r in rows}) == 50
    assert all(
        r["author"] == "AI-generated" and r["reviewer"] == "Automated checks only"
        for r in rows
    )
    assert sum(int(r["expected_rows"]) for r in rows) == 95452
