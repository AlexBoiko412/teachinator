import json
import logging

logger = logging.getLogger(__name__)

WEIGHT_INCREMENT = 0.3
WEIGHT_DECREMENT = 0.1
MIN_WEIGHT = 0.0
MAX_WEIGHT = 3.0

class AdaptationService:

    @staticmethod
    def update_weights(
        weight_map: dict[str, float],
        subtopic: str,
        is_correct: bool,
    ) -> dict[str, float]:
        updated = dict(weight_map)
        current = updated.get(subtopic, 0.0)

        if is_correct:
            new_weight = max(MIN_WEIGHT, current - WEIGHT_DECREMENT)
        else:
            new_weight = min(MAX_WEIGHT, current + WEIGHT_INCREMENT)

        updated[subtopic] = round(new_weight, 3)
        logger.debug("WeightMap update | subtopic=%r correct=%s %.3f -> %.3f",
                     subtopic, is_correct, current, new_weight)
        return updated

    @staticmethod
    def get_adaptive_hint(weight_map: dict[str, float], top_n: int = 3) -> list[str]:
        if not weight_map:
            return []
        sorted_topics = sorted(weight_map.items(), key=lambda x: x[1], reverse=True)
        return [topic for topic, weight in sorted_topics[:top_n] if weight > 0]

    @staticmethod
    def serialize(weight_map: dict[str, float]) -> str:
        return json.dumps(weight_map)

    @staticmethod
    def deserialize(data: str | None) -> dict[str, float]:
        if not data:
            return {}
        return json.loads(data)

    @staticmethod
    def get_sorted_weak_subtopics(weight_map: dict[str, float]) -> list[dict]:
        return [
            {"subtopic": t, "weight": round(w, 3)}
            for t, w in sorted(weight_map.items(), key=lambda x: x[1], reverse=True)
            if w > 0
        ]
