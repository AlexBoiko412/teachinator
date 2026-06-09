import pytest
from services.adaptation_service import AdaptationService, WEIGHT_INCREMENT, WEIGHT_DECREMENT

class TestAdaptationService:

    def test_update_weights_wrong_answer_increases_weight(self):
        wm = AdaptationService.update_weights({}, "Civil War", is_correct=False)
        assert wm["Civil War"] == round(WEIGHT_INCREMENT, 3)

    def test_update_weights_correct_answer_decreases_weight(self):
        wm = {"Civil War": 0.6}
        wm = AdaptationService.update_weights(wm, "Civil War", is_correct=True)
        assert wm["Civil War"] == round(0.6 - WEIGHT_DECREMENT, 3)

    def test_update_weights_floor_at_zero(self):
        wm = {"Subtopic": 0.05}
        wm = AdaptationService.update_weights(wm, "Subtopic", is_correct=True)
        assert wm["Subtopic"] == 0.0

    def test_get_adaptive_hint_returns_top_n_by_weight(self):
        wm = {"A": 0.3, "B": 1.2, "C": 0.6, "D": 0.0}
        hints = AdaptationService.get_adaptive_hint(wm, top_n=2)
        assert hints == ["B", "C"]
        assert "D" not in hints
