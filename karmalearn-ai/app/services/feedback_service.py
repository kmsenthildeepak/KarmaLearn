"""AI Feedback service generating pedagogical analysis strictly from learner performance data."""

import json
from typing import Any, Optional
from app.core.logging import logger
from app.models.quiz import AIFeedback
from app.services.llm_service import LLMProvider, get_llm_provider


class FeedbackService:
    """Generates strengths, weaknesses, revision priorities, and next steps from quiz results."""

    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        self.llm = llm_provider or get_llm_provider()

    def generate_feedback(
        self,
        score: float,
        total_questions: int,
        accuracy_percent: float,
        competency_scores: dict[str, float],
        topic_scores: dict[str, float],
        difficulty_scores: dict[str, float],
        incorrect_questions_summary: list[dict[str, Any]],
        correct_questions_summary: Optional[list[dict[str, Any]]] = None
    ) -> AIFeedback:
        """
        Synthesizes objective learner performance data into actionable educational guidance.
        PROMPT PRINCIPLE:
        Feedback is constrained strictly to the provided score metrics and topic performance.
        """
        performance_data = {
            "score": f"{score}/{total_questions}",
            "accuracy_percent": accuracy_percent,
            "competency_scores": competency_scores,
            "topic_scores": topic_scores,
            "difficulty_scores": difficulty_scores,
            "correct_questions": correct_questions_summary or [],
            "incorrect_questions": incorrect_questions_summary
        }

        prompt = (
            f"You are the MoSPI KarmaLearn AI Pedagogical Tutor.\n"
            f"Generate constructive learning feedback based ONLY on this objective assessment performance:\n"
            f"{json.dumps(performance_data, indent=2)}\n\n"
            f"Requirements:\n"
            f"1. Strengths MUST be derived strictly from correct answers or mastered topics (accuracy >= 70%). Never claim mastery of a failed topic.\n"
            f"2. Weaknesses MUST be derived strictly from missed questions in incorrect_questions.\n"
            f"3. List specific topics needing immediate revision practice from missed questions.\n"
            f"4. Propose a concrete, actionable next learning step.\n"
            f"5. Provide an honest 2-sentence summary reflecting the actual score ({score}/{total_questions}) and accuracy ({accuracy_percent:.0f}%).\n"
            f"Output strictly valid JSON with keys: 'strengths' (list), 'weaknesses' (list), "
            f"'topics_needing_practice' (list), 'suggested_next_step' (string), 'summary' (string)."
        )

        try:
            res = self.llm.generate_json(prompt)
            if isinstance(res, dict) and "strengths" in res:
                return AIFeedback(
                    strengths=res.get("strengths", []),
                    weaknesses=res.get("weaknesses", []),
                    topics_needing_practice=res.get("topics_needing_practice", []),
                    suggested_next_step=res.get("suggested_next_step", "Continue with the next learning path module."),
                    summary=res.get("summary", f"Completed with {accuracy_percent:.0f}% accuracy.")
                )
        except Exception as e:
            logger.warning(f"LLM feedback generation error: {e}")

        # Deterministic rule-based feedback fallback
        strengths = [
            f"Demonstrated solid mastery in {topic} ({acc:.0f}% accuracy)."
            for topic, acc in topic_scores.items() if acc >= 70.0
        ]
        if not strengths:
            if correct_questions_summary:
                strengths = [f"Correctly answered foundational questions in {correct_questions_summary[0].get('topic', 'the assessment')}."]
            else:
                strengths = ["Completed the diagnostic evaluation and identified priority areas for foundational study."]

        weaknesses = [
            f"Identified conceptual gaps in {topic} ({acc:.0f}% accuracy)."
            for topic, acc in topic_scores.items() if acc < 70.0
        ]
        if not weaknesses:
            weaknesses = ["No critical concept gaps identified on this assessment; ready for advanced coursework."]

        needing_practice = [t for t, acc in topic_scores.items() if acc < 100.0]

        if accuracy_percent < 50.0:
            summary = (
                f"You scored {score}/{total_questions} ({accuracy_percent:.0f}% accuracy). "
                f"Key foundational concepts in {', '.join(needing_practice[:2]) if needing_practice else 'the curriculum'} require immediate reinforcement before advancing."
            )
        elif accuracy_percent < 80.0:
            summary = (
                f"You achieved {score}/{total_questions} ({accuracy_percent:.0f}% accuracy). "
                f"Solid comprehension shown in mastered topics, with targeted review recommended in {', '.join(needing_practice[:2])}."
            )
        else:
            summary = (
                f"Outstanding performance: {score}/{total_questions} ({accuracy_percent:.0f}% accuracy). "
                f"You demonstrated strong mastery of the evaluated visualization principles."
            )

        return AIFeedback(
            strengths=strengths,
            weaknesses=weaknesses,
            topics_needing_practice=needing_practice or ["Advanced practical exercises"],
            suggested_next_step="Proceed to the next module in the personalized learning path.",
            summary=summary
        )
