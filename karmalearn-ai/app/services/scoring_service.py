"""Pure deterministic evaluation for assessments and quizzes.

CRITICAL ARCHITECTURAL RULE:
No LLM is ever used for mathematical calculations, grading, accuracy percentages, or weighted scores.
All arithmetic is executed via deterministic Python business logic.
"""

from typing import Optional
from app.models.assessment import (
    AssessmentEvaluateRequest,
    AssessmentEvaluateResponse,
    AssessmentQuestion,
    QuestionResult,
)
from app.models.quiz import (
    QuizEvaluateRequest,
    QuizEvaluateResponse,
    QuizMCQ,
    QuizQuestionResult,
    AIFeedback,
)
from app.models.competency import CompetencyUpdateResponse


class ScoringService:
    """Deterministic scoring engine for all educational evaluations."""

    @staticmethod
    def evaluate_assessment(
        request: AssessmentEvaluateRequest,
        questions: Optional[list[AssessmentQuestion]] = None,
        cached_questions: Optional[list[AssessmentQuestion]] = None
    ) -> AssessmentEvaluateResponse:
        """Deterministically evaluates an assessment against registered questions and user answers."""
        active_questions = questions or cached_questions or []
        if not active_questions:
            raise ValueError("No questions provided or stored for assessment evaluation.")

        # Validate that all submitted question IDs exist in the stored assessment
        stored_q_ids = {q.question_id for q in active_questions}
        for qid in request.answers.keys():
            if qid not in stored_q_ids:
                raise ValueError(
                    f"Unknown question ID '{qid}' is not part of assessment '{request.assessment_id}'."
                )

        total_questions = len(active_questions)
        answered_count = 0
        correct_count = 0
        total_score = 0.0
        max_score = sum(q.weight for q in active_questions)

        # Competency tracking: {comp: [correct_weights, total_weights]}
        comp_tracker: dict[str, list[float]] = {}
        # Difficulty tracking: {diff: [correct_weights, total_weights]}
        diff_tracker: dict[str, list[float]] = {}

        results: list[QuestionResult] = []

        for q in active_questions:
            user_ans = request.answers.get(q.question_id)
            is_answered = user_ans is not None
            is_correct = (user_ans == q.correct_option) if is_answered else False

            if is_answered:
                answered_count += 1
            if is_correct:
                correct_count += 1
                total_score += q.weight

            # Competency tracker init
            if q.competency not in comp_tracker:
                comp_tracker[q.competency] = [0.0, 0.0]
            comp_tracker[q.competency][1] += q.weight
            if is_correct:
                comp_tracker[q.competency][0] += q.weight

            # Difficulty tracker init
            diff = q.difficulty.lower()
            if diff not in diff_tracker:
                diff_tracker[diff] = [0.0, 0.0]
            diff_tracker[diff][1] += q.weight
            if is_correct:
                diff_tracker[diff][0] += q.weight

            results.append(
                QuestionResult(
                    question_id=q.question_id,
                    question=q.question,
                    options=list(q.options),
                    competency=q.competency,
                    subcompetency=q.subcompetency,
                    difficulty=q.difficulty,
                    weight=q.weight,
                    user_answer=user_ans,
                    correct_option=q.correct_option,
                    is_correct=is_correct,
                    explanation=q.explanation
                )
            )

        incorrect_count = total_questions - correct_count
        unanswered_count = total_questions - answered_count
        accuracy = (correct_count / total_questions * 100.0) if total_questions > 0 else 0.0

        # Competency percentage breakdown
        competency_scores: dict[str, float] = {}
        for comp, (corr, tot) in comp_tracker.items():
            competency_scores[comp] = round((corr / tot * 100.0) if tot > 0 else 0.0, 1)

        # Difficulty percentage breakdown
        difficulty_scores: dict[str, float] = {}
        for diff, (corr, tot) in diff_tracker.items():
            difficulty_scores[diff] = round((corr / tot * 100.0) if tot > 0 else 0.0, 1)

        return AssessmentEvaluateResponse(
            assessment_id=request.assessment_id,
            total_questions=total_questions,
            answered_count=answered_count,
            unanswered_count=unanswered_count,
            correct_count=correct_count,
            incorrect_count=incorrect_count,
            total_score=round(total_score, 2),
            max_score=round(max_score, 2),
            accuracy_percent=round(accuracy, 1),
            competency_scores=competency_scores,
            difficulty_scores=difficulty_scores,
            question_results=results
        )

    @staticmethod
    def evaluate_quiz(
        request: QuizEvaluateRequest,
        cached_questions: Optional[list[QuizMCQ]] = None,
        ai_feedback: Optional[AIFeedback] = None,
        competency_update: Optional[CompetencyUpdateResponse] = None
    ) -> QuizEvaluateResponse:
        """Deterministically evaluates a grounded quiz."""
        questions = request.questions or cached_questions or []
        if not questions:
            raise ValueError("No questions provided or cached for quiz evaluation.")

        total_questions = len(questions)
        correct_count = 0
        breakdown: list[QuizQuestionResult] = []

        comp_tracker: dict[str, list[int]] = {}
        topic_tracker: dict[str, list[int]] = {}
        diff_tracker: dict[str, list[int]] = {}

        for q in questions:
            user_ans = request.answers.get(q.question_id)
            is_correct = (user_ans == q.correct_option) if user_ans is not None else False
            if is_correct:
                correct_count += 1

            # Trackers
            comp = q.competency
            comp_tracker.setdefault(comp, [0, 0])
            comp_tracker[comp][1] += 1
            if is_correct:
                comp_tracker[comp][0] += 1

            topic = q.topic
            topic_tracker.setdefault(topic, [0, 0])
            topic_tracker[topic][1] += 1
            if is_correct:
                topic_tracker[topic][0] += 1

            diff = q.difficulty.lower()
            diff_tracker.setdefault(diff, [0, 0])
            diff_tracker[diff][1] += 1
            if is_correct:
                diff_tracker[diff][0] += 1

            breakdown.append(
                QuizQuestionResult(
                    question_id=q.question_id,
                    question=q.question,
                    user_answer=user_ans,
                    correct_option=q.correct_option,
                    is_correct=is_correct,
                    competency=q.competency,
                    topic=q.topic,
                    difficulty=q.difficulty,
                    explanation=q.explanation,
                    source_chunk_ids=q.source_chunk_ids,
                    page_or_slide=q.page_or_slide
                )
            )

        incorrect_count = total_questions - correct_count
        accuracy = (correct_count / total_questions * 100.0) if total_questions > 0 else 0.0

        comp_scores = {k: round(v[0] / v[1] * 100.0, 1) for k, v in comp_tracker.items()}
        topic_scores = {k: round(v[0] / v[1] * 100.0, 1) for k, v in topic_tracker.items()}
        diff_scores = {k: round(v[0] / v[1] * 100.0, 1) for k, v in diff_tracker.items()}

        default_feedback = AIFeedback(
            strengths=[f"Completed quiz on {questions[0].competency if questions else 'Official Statistics'}"],
            weaknesses=["Review incorrect questions listed below"],
            topics_needing_practice=[t for t, s in topic_scores.items() if s < 100],
            suggested_next_step="Continue with recommended learning path modules.",
            summary=f"Achieved {correct_count}/{total_questions} ({accuracy:.0f}% accuracy)."
        )

        return QuizEvaluateResponse(
            quiz_id=request.quiz_id,
            total_questions=total_questions,
            correct_count=correct_count,
            incorrect_count=incorrect_count,
            score=float(correct_count),
            accuracy_percent=round(accuracy, 1),
            competency_scores=comp_scores,
            topic_scores=topic_scores,
            difficulty_scores=diff_scores,
            feedback=ai_feedback or default_feedback,
            question_breakdown=breakdown,
            competency_update=competency_update
        )
