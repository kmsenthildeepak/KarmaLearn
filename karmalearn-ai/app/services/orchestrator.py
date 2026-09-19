import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.core.config import BASE_DIR, settings
from app.core.logging import logger, log_stage

from app.models.assessment import (
    AssessmentEvaluateRequest,
    AssessmentEvaluateResponse,
    AssessmentGenerateRequest,
    AssessmentGenerateResponse,
    AssessmentQuestion,
    StoredAssessment,
)
from app.models.competency import (
    CompetencyAnalyzeRequest,
    CompetencyAnalyzeResponse,
    CompetencyUpdateRequest,
    CompetencyUpdateResponse,
)
from app.models.cycle import (
    ContinuousLearningCycleRequest,
    ContinuousLearningCycleResponse,
    LearnerProfile,
    RAGRetrievalItem,
    StageExecutionRecord,
)
from app.models.document import DocumentAnalysisResponse
from app.models.learning import LearningRecommendRequest, LearningRecommendResponse
from app.models.quiz import (
    QuizEvaluateRequest,
    QuizEvaluateResponse,
    QuizGenerateRequest,
    QuizGenerateResponse,
    QuizMCQ,
)
from app.services.assessment_service import AssessmentService
from app.services.competency_service import CompetencyService
from app.services.document_service import DocumentService
from app.services.feedback_service import FeedbackService
from app.services.rag_service import RAGService, rag_service
from app.services.recommendation_service import RecommendationService
from app.services.scoring_service import ScoringService
from app.services.quiz_service import QuizService


class AIOrchestrator:
    """End-to-end coordinator for the continuous capacity building loop."""

    def __init__(self):
        self.assessment_svc = AssessmentService()
        self.scoring_svc = ScoringService()
        self.competency_svc = CompetencyService()
        self.recommender_svc = RecommendationService()
        self.document_svc = DocumentService()
        self.rag_svc = rag_service
        self.quiz_svc = QuizService(rag=self.rag_svc)
        self.feedback_svc = FeedbackService()

    def generate_assessment(self, request: AssessmentGenerateRequest) -> AssessmentGenerateResponse:
        """Generates role blueprint, validated questions, and stores the assessment session."""
        return self.assessment_svc.generate_assessment(request)

    def run_initial_assessment(self, request: AssessmentGenerateRequest) -> AssessmentGenerateResponse:
        """Generates role blueprint and assessment questions."""
        return self.generate_assessment(request)

    def get_assessment(self, assessment_id: str) -> Optional[StoredAssessment]:
        """Retrieves stored assessment session by ID."""
        return self.assessment_svc.get_assessment(assessment_id)

    def evaluate_assessment(
        self,
        request: AssessmentEvaluateRequest,
        questions: Optional[list[AssessmentQuestion]] = None,
        cached_questions: Optional[list[AssessmentQuestion]] = None
    ) -> AssessmentEvaluateResponse:
        """Deterministically calculates assessment scores using stored or provided questions."""
        active_questions = questions or cached_questions
        if not active_questions:
            stored = self.get_assessment(request.assessment_id)
            if not stored:
                raise ValueError(f"Assessment '{request.assessment_id}' not found.")
            active_questions = stored.questions

        return self.scoring_svc.evaluate_assessment(request, questions=active_questions)

    def analyze_competencies(self, request: CompetencyAnalyzeRequest) -> CompetencyAnalyzeResponse:
        """Calculates exact gaps, sets HIGH/MEDIUM/LOW priorities, and provides AI summary."""
        return self.competency_svc.analyze_gaps(request)

    def run_competency_analysis(self, request: CompetencyAnalyzeRequest) -> CompetencyAnalyzeResponse:
        """Alias for analyze_competencies."""
        return self.analyze_competencies(request)

    def run_assessment_to_competency_pipeline(
        self,
        generate_request: Optional[AssessmentGenerateRequest] = None,
        answers: Optional[dict[str, int]] = None,
        **kwargs
    ) -> dict[str, Any]:
        """
        Executes the complete Assessment Intelligence pipeline:
        generate_assessment() -> evaluate_assessment() -> analyze_competencies()
        """
        if generate_request is None:
            generate_request = AssessmentGenerateRequest(**kwargs)

        log_stage("PIPELINE_START", "assessment_to_competency", {"role": generate_request.role})

        # Step 1: generate_assessment() or reuse matching stored assessment if answers were already provided
        target_stored = None
        if answers:
            for stored in reversed(list(self.assessment_svc.get_all_stored().values())):
                stored_qids = {q.question_id for q in stored.questions}
                if set(answers.keys()) == stored_qids:
                    target_stored = stored
                    break

        if target_stored:
            gen_res = AssessmentGenerateResponse(
                assessment_id=target_stored.assessment_id,
                role=target_stored.role,
                department=target_stored.department,
                blueprint=target_stored.blueprint,
                total_questions=len(target_stored.questions),
                questions=target_stored.questions
            )
        else:
            gen_res = self.generate_assessment(generate_request)

        # Step 2: evaluate_assessment()
        # Default to correct answers if none provided
        if answers is None:
            answers = {q.question_id: q.correct_option for q in gen_res.questions}

        eval_req = AssessmentEvaluateRequest(
            assessment_id=gen_res.assessment_id,
            answers=answers
        )
        eval_res = self.evaluate_assessment(eval_req, questions=gen_res.questions)

        # Step 3: analyze_competencies()
        # Merge learner baseline competencies with newly evaluated competency scores
        updated_scores = dict(generate_request.current_competencies)
        updated_scores.update(eval_res.competency_scores)

        comp_req = CompetencyAnalyzeRequest(
            role=gen_res.role,
            current_scores=updated_scores
        )
        comp_res = self.analyze_competencies(comp_req)

        log_stage("PIPELINE_COMPLETE", "assessment_to_competency", {
            "assessment_id": gen_res.assessment_id,
            "accuracy": eval_res.accuracy_percent
        })

        return {
            "assessment_id": gen_res.assessment_id,
            "blueprint": gen_res.blueprint,
            "question_count": gen_res.total_questions,
            "assessment": gen_res,
            "evaluation": eval_res,
            "competency_scores": eval_res.competency_scores,
            "competency_analysis": comp_res,
            "gaps": comp_res.gaps,
            "priority_summary": comp_res.priority_summary
        }

    def generate_learning_path(self, request: LearningRecommendRequest) -> LearningRecommendResponse:
        """Ranks iGOT/TPAC learning resources using the hybrid recommendation algorithm."""
        return self.recommender_svc.recommend(request)

    def analyze_document(self, file_path: Path, document_id: Optional[str] = None) -> DocumentAnalysisResponse:
        """Extracts text, chunks, topics, and indexes vectors in FAISS."""
        analysis_res, chunks = self.document_svc.process_document(file_path, document_id=document_id)
        self.rag_svc.index_chunks(analysis_res.document_id, chunks)
        return analysis_res

    def generate_quiz(self, request: QuizGenerateRequest) -> QuizGenerateResponse:
        """Generates grounded MCQs with chunk citations via RAG."""
        return self.quiz_svc.generate_quiz(request)

    def evaluate_quiz(
        self,
        request: QuizEvaluateRequest,
        cached_questions: Optional[list[QuizMCQ]] = None
    ) -> QuizEvaluateResponse:
        """Scores quiz deterministically and generates tailored AI feedback."""
        # First evaluate deterministic scores
        preliminary_eval = self.scoring_svc.evaluate_quiz(request, cached_questions=cached_questions)

        # Collect incorrect and correct questions for targeted feedback
        incorrect_summaries = [
            {"question": q.question, "topic": q.topic, "explanation": q.explanation}
            for q in preliminary_eval.question_breakdown if not q.is_correct
        ]
        correct_summaries = [
            {"question": q.question, "topic": q.topic}
            for q in preliminary_eval.question_breakdown if q.is_correct
        ]

        # Generate qualitative AI feedback based strictly on scores
        ai_feedback = self.feedback_svc.generate_feedback(
            score=preliminary_eval.score,
            total_questions=preliminary_eval.total_questions,
            accuracy_percent=preliminary_eval.accuracy_percent,
            competency_scores=preliminary_eval.competency_scores,
            topic_scores=preliminary_eval.topic_scores,
            difficulty_scores=preliminary_eval.difficulty_scores,
            incorrect_questions_summary=incorrect_summaries,
            correct_questions_summary=correct_summaries
        )

        # Evidence-based competency update calculation
        competency_update = None
        target_comp = None
        if preliminary_eval.question_breakdown:
            target_comp = preliminary_eval.question_breakdown[0].competency
        elif preliminary_eval.competency_scores:
            target_comp = next(iter(preliminary_eval.competency_scores.keys()))
        else:
            target_comp = "Data Visualization"

        if target_comp and (request.previous_score is not None or request.learner_id is not None):
            prev_score = request.previous_score if request.previous_score is not None else 45.0
            from app.models.competency import CompetencyUpdateRequest
            update_req = CompetencyUpdateRequest(
                learner_id=request.learner_id or "LEARNER-ARUN-001",
                competency=target_comp,
                previous_score=prev_score,
                quiz_accuracy=preliminary_eval.accuracy_percent,
                question_difficulty="medium",
                topic_coverage=1.0,
                question_count=preliminary_eval.total_questions,
                learning_activity=f"Completed Grounded Quiz: {request.quiz_id}"
            )
            try:
                competency_update = self.competency_svc.update_competency_from_evidence(update_req)
            except Exception as ce:
                logger.warning(f"Failed to calculate evidence-based competency update: {ce}")

        return self.scoring_svc.evaluate_quiz(
            request,
            cached_questions=cached_questions,
            ai_feedback=ai_feedback,
            competency_update=competency_update
        )

    def update_competency(self, request: CompetencyUpdateRequest) -> CompetencyUpdateResponse:
        """Updates competency score using the evidence-based formula."""
        return self.competency_svc.update_competency_from_evidence(request)

    def run_continuous_learning_cycle(
        self,
        request: Optional[ContinuousLearningCycleRequest] = None,
        **kwargs
    ) -> ContinuousLearningCycleResponse:
        """
        Executes the complete production-grade 12-stage Continuous Capacity Building Cycle:
        1. ASSESSMENT_GENERATION (AI)
        2. ASSESSMENT_EVALUATION (DETERMINISTIC)
        3. COMPETENCY_ANALYSIS (HYBRID)
        4. LEARNING_RECOMMENDATION (HYBRID)
        5. DOCUMENT_ANALYSIS (HYBRID)
        6. RAG_RETRIEVAL (AI/SEMANTIC)
        7. QUIZ_GENERATION (AI)
        8. QUIZ_EVALUATION (DETERMINISTIC)
        9. AI_FEEDBACK (AI)
        10. COMPETENCY_UPDATE (DETERMINISTIC / MODEL-BASED)
        11. FINAL_GAP_ANALYSIS (HYBRID)
        12. FINAL_RECOMMENDATION (HYBRID)

        Ensures outputs from earlier stages strictly feed into subsequent stages.
        """
        if request is None:
            # Reconstruct from kwargs supporting legacy or partial callers
            comp_dict = kwargs.get("current_competencies") or {
                "Statistical Analysis": 72.0,
                "Data Visualization": 45.0,
                "Python": 38.0,
                "Data Management": 65.0,
                "Communication": 78.0
            }
            request = ContinuousLearningCycleRequest(
                learner_id=kwargs.get("learner_id", "LEARNER-ARUN-001"),
                learner_name=kwargs.get("learner_name", "Arun Kumar"),
                role=kwargs.get("role", "Statistical Officer"),
                department=kwargs.get("department", "Official Statistics"),
                experience_years=kwargs.get("experience_years", 4),
                current_competencies=comp_dict,
                assessment_question_count=kwargs.get("assessment_question_count", 10),
                quiz_question_count=kwargs.get("quiz_question_count", 5),
                demo_document=kwargs.get("demo_document", "sample_docs/Introduction_to_Data_Visualization.pdf"),
                answer_strategy=kwargs.get("answer_strategy", "mixed"),
                quiz_answer_strategy=kwargs.get("quiz_answer_strategy", "perfect")
            )

        cycle_id = f"CYCLE-{uuid.uuid4().hex[:8].upper()}"
        start_time = time.time()
        stage_records: list[StageExecutionRecord] = []
        timings: dict[str, float] = {}

        profile = LearnerProfile(
            learner_id=request.learner_id,
            name=request.learner_name,
            role=request.role,
            department=request.department,
            experience_years=request.experience_years,
            current_competencies=request.current_competencies
        )

        def record_stage(
            stage_name: str,
            execution_type: str,
            stage_start_t: float,
            status: str = "completed",
            details: Optional[dict[str, Any]] = None
        ):
            dur_ms = round((time.time() - stage_start_t) * 1000.0, 2)
            timings[stage_name] = dur_ms
            stage_records.append(StageExecutionRecord(
                stage_name=stage_name,
                execution_type=execution_type,
                status=status,
                started_at=datetime.fromtimestamp(stage_start_t, tz=timezone.utc).isoformat(),
                completed_at=datetime.now(timezone.utc).isoformat(),
                duration_ms=dur_ms,
                details=details
            ))

        log_stage("CONTINUOUS_CYCLE_START", "initiated", {"cycle_id": cycle_id, "learner": request.learner_name})

        # --- STAGE 1: ASSESSMENT_GENERATION (AI) ---
        s_start = time.time()
        try:
            gen_req = AssessmentGenerateRequest(
                role=request.role,
                department=request.department,
                experience_years=request.experience_years,
                current_competencies=request.current_competencies,
                question_count=request.assessment_question_count
            )
            assessment = self.generate_assessment(gen_req)
            record_stage("ASSESSMENT_GENERATION", "AI", s_start, "completed", {
                "assessment_id": assessment.assessment_id,
                "total_questions": assessment.total_questions,
                "blueprint": assessment.blueprint
            })
        except Exception as e:
            logger.error(f"Stage ASSESSMENT_GENERATION failed: {e}")
            record_stage("ASSESSMENT_GENERATION", "AI", s_start, "failed", {"error": str(e)})
            timings["total_duration_ms"] = round((time.time() - start_time) * 1000.0, 2)
            return ContinuousLearningCycleResponse(
                cycle_id=cycle_id,
                learner_profile=profile,
                cycle_status="failed",
                failed_stage="ASSESSMENT_GENERATION",
                error_message=str(e),
                cycle_summary=f"Cycle failed during assessment generation: {str(e)}",
                stage_records=stage_records,
                timings=timings
            )

        # --- STAGE 2: ASSESSMENT_EVALUATION (DETERMINISTIC) ---
        s_start = time.time()
        try:
            answers = {}
            for i, q in enumerate(assessment.questions):
                if request.answer_strategy.lower() == "perfect":
                    answers[q.question_id] = q.correct_option
                else:
                    # Mixed realistic answers: Mastered in Comm/Stats/Data Mgmt, developing in Viz/Python
                    if q.competency in ["Communication", "Statistical Analysis", "Data Management"]:
                        answers[q.question_id] = q.correct_option
                    else:
                        answers[q.question_id] = q.correct_option if (i % 2 == 0) else ((q.correct_option + 1) % 4)

            eval_req = AssessmentEvaluateRequest(
                assessment_id=assessment.assessment_id,
                answers=answers
            )
            assessment_result = self.evaluate_assessment(eval_req, questions=assessment.questions)
            record_stage("ASSESSMENT_EVALUATION", "DETERMINISTIC", s_start, "completed", {
                "score": assessment_result.total_score,
                "max_score": assessment_result.max_score,
                "accuracy_percent": assessment_result.accuracy_percent,
                "strategy": request.answer_strategy
            })
        except Exception as e:
            logger.error(f"Stage ASSESSMENT_EVALUATION failed: {e}")
            record_stage("ASSESSMENT_EVALUATION", "DETERMINISTIC", s_start, "failed", {"error": str(e)})
            timings["total_duration_ms"] = round((time.time() - start_time) * 1000.0, 2)
            return ContinuousLearningCycleResponse(
                cycle_id=cycle_id,
                learner_profile=profile,
                assessment=assessment,
                cycle_status="failed",
                failed_stage="ASSESSMENT_EVALUATION",
                error_message=str(e),
                cycle_summary=f"Cycle failed during assessment evaluation: {str(e)}",
                stage_records=stage_records,
                timings=timings
            )

        # --- STAGE 3: COMPETENCY_ANALYSIS (HYBRID) ---
        s_start = time.time()
        try:
            effective_scores = dict(request.current_competencies) if request.current_competencies else assessment_result.competency_scores
            comp_req = CompetencyAnalyzeRequest(
                role=request.role,
                current_scores=effective_scores
            )
            initial_competency_analysis = self.analyze_competencies(comp_req)
            record_stage("COMPETENCY_ANALYSIS", "HYBRID", s_start, "completed", {
                "gaps_count": len(initial_competency_analysis.gaps),
                "top_gap": initial_competency_analysis.gaps[0].competency if initial_competency_analysis.gaps else None,
                "assessment_accuracy": assessment_result.accuracy_percent
            })
        except Exception as e:
            logger.error(f"Stage COMPETENCY_ANALYSIS failed: {e}")
            record_stage("COMPETENCY_ANALYSIS", "HYBRID", s_start, "failed", {"error": str(e)})
            timings["total_duration_ms"] = round((time.time() - start_time) * 1000.0, 2)
            return ContinuousLearningCycleResponse(
                cycle_id=cycle_id,
                learner_profile=profile,
                assessment=assessment,
                assessment_result=assessment_result,
                cycle_status="failed",
                failed_stage="COMPETENCY_ANALYSIS",
                error_message=str(e),
                cycle_summary=f"Cycle failed during competency analysis: {str(e)}",
                stage_records=stage_records,
                timings=timings
            )

        # --- STAGE 4: LEARNING_RECOMMENDATION (HYBRID) ---
        s_start = time.time()
        try:
            initial_gaps = {g.competency: g.gap for g in initial_competency_analysis.gaps}
            rec_req = LearningRecommendRequest(
                role=request.role,
                department=request.department,
                gaps=initial_gaps,
                current_scores=effective_scores
            )
            initial_learning_path = self.generate_learning_path(rec_req)
            record_stage("LEARNING_RECOMMENDATION", "HYBRID", s_start, "completed", {
                "total_recommended_hours": initial_learning_path.total_recommended_hours,
                "top_track": initial_learning_path.learning_paths[0].competency if initial_learning_path.learning_paths else None
            })
        except Exception as e:
            logger.error(f"Stage LEARNING_RECOMMENDATION failed: {e}")
            record_stage("LEARNING_RECOMMENDATION", "HYBRID", s_start, "failed", {"error": str(e)})
            timings["total_duration_ms"] = round((time.time() - start_time) * 1000.0, 2)
            return ContinuousLearningCycleResponse(
                cycle_id=cycle_id,
                learner_profile=profile,
                assessment=assessment,
                assessment_result=assessment_result,
                initial_competency_analysis=initial_competency_analysis,
                cycle_status="failed",
                failed_stage="LEARNING_RECOMMENDATION",
                error_message=str(e),
                cycle_summary=f"Cycle failed during learning recommendation: {str(e)}",
                stage_records=stage_records,
                timings=timings
            )

        # --- STAGE 5: DOCUMENT_ANALYSIS (HYBRID) ---
        s_start = time.time()
        try:
            top_gap_item = initial_competency_analysis.gaps[0] if initial_competency_analysis.gaps else None
            target_competency = kwargs.get("target_competency") or (top_gap_item.competency if top_gap_item else "Data Visualization")

            candidate_paths = []
            if request.demo_document:
                req_doc = Path(request.demo_document)
                candidate_paths.append(req_doc)
                candidate_paths.append(BASE_DIR / request.demo_document)
                candidate_paths.append(settings.SAMPLE_DOCS_DIR / req_doc.name)
            else:
                candidate_paths.append(settings.SAMPLE_DOCS_DIR / "Introduction_to_Data_Visualization.pdf")


            doc_path = next((p for p in candidate_paths if p.exists() and p.is_file()), None)
            if not doc_path:
                raise FileNotFoundError(f"Document not found for RAG processing: {request.demo_document}")

            document_analysis = self.analyze_document(doc_path)
            selected_document = doc_path.name
            record_stage("DOCUMENT_ANALYSIS", "HYBRID", s_start, "completed", {
                "document_id": document_analysis.document_id,
                "file_name": doc_path.name,
                "total_chunks": document_analysis.total_chunks,
                "topics_detected": document_analysis.topics_detected
            })
        except Exception as e:
            logger.error(f"Stage DOCUMENT_ANALYSIS failed: {e}")
            record_stage("DOCUMENT_ANALYSIS", "HYBRID", s_start, "failed", {"error": str(e)})
            timings["total_duration_ms"] = round((time.time() - start_time) * 1000.0, 2)
            return ContinuousLearningCycleResponse(
                cycle_id=cycle_id,
                learner_profile=profile,
                assessment=assessment,
                assessment_result=assessment_result,
                initial_competency_analysis=initial_competency_analysis,
                initial_learning_path=initial_learning_path,
                cycle_status="failed",
                failed_stage="DOCUMENT_ANALYSIS",
                error_message=str(e),
                cycle_summary=f"Cycle failed during document analysis: {str(e)}",
                stage_records=stage_records,
                timings=timings
            )

        # --- STAGE 6: RAG_RETRIEVAL (AI/SEMANTIC) ---
        s_start = time.time()
        try:
            search_terms = [target_competency]
            if document_analysis.topics_detected:
                search_terms.extend(document_analysis.topics_detected[:3])
            retrieval_query = " ".join(search_terms)

            retrieved_scored = self.rag_svc.retrieve_chunks_with_scores(
                document_analysis.document_id,
                retrieval_query,
                top_k=3
            )
            rag_retrieval = [
                RAGRetrievalItem(
                    chunk_id=c.chunk_id,
                    page_or_slide=c.page_or_slide,
                    similarity_score=round(float(s), 3),
                    text_snippet=c.text[:120].strip()
                )
                for c, s in retrieved_scored
            ]
            record_stage("RAG_RETRIEVAL", "AI/SEMANTIC", s_start, "completed", {
                "query": retrieval_query,
                "retrieved_count": len(rag_retrieval),
                "top_score": rag_retrieval[0].similarity_score if rag_retrieval else 0.0
            })
        except Exception as e:
            logger.error(f"Stage RAG_RETRIEVAL failed: {e}")
            record_stage("RAG_RETRIEVAL", "AI/SEMANTIC", s_start, "failed", {"error": str(e)})
            timings["total_duration_ms"] = round((time.time() - start_time) * 1000.0, 2)
            return ContinuousLearningCycleResponse(
                cycle_id=cycle_id,
                learner_profile=profile,
                assessment=assessment,
                assessment_result=assessment_result,
                initial_competency_analysis=initial_competency_analysis,
                initial_learning_path=initial_learning_path,
                selected_document=selected_document,
                document_analysis=document_analysis,
                cycle_status="failed",
                failed_stage="RAG_RETRIEVAL",
                error_message=str(e),
                cycle_summary=f"Cycle failed during RAG retrieval: {str(e)}",
                stage_records=stage_records,
                timings=timings
            )

        # --- STAGE 7: QUIZ_GENERATION (AI) ---
        s_start = time.time()
        try:
            target_topic = document_analysis.topics_detected[0] if document_analysis.topics_detected else target_competency
            quiz_req = QuizGenerateRequest(
                document_id=document_analysis.document_id,
                topic=target_topic,
                competency=target_competency,
                difficulty="medium",
                question_count=request.quiz_question_count
            )
            quiz = self.generate_quiz(quiz_req)
            record_stage("QUIZ_GENERATION", "AI", s_start, "completed", {
                "quiz_id": quiz.quiz_id,
                "total_questions": quiz.total_questions,
                "competency": quiz.competency,
                "topic": quiz.topic
            })
        except Exception as e:
            logger.error(f"Stage QUIZ_GENERATION failed: {e}")
            record_stage("QUIZ_GENERATION", "AI", s_start, "failed", {"error": str(e)})
            timings["total_duration_ms"] = round((time.time() - start_time) * 1000.0, 2)
            return ContinuousLearningCycleResponse(
                cycle_id=cycle_id,
                learner_profile=profile,
                assessment=assessment,
                assessment_result=assessment_result,
                initial_competency_analysis=initial_competency_analysis,
                initial_learning_path=initial_learning_path,
                selected_document=selected_document,
                document_analysis=document_analysis,
                rag_retrieval=rag_retrieval,
                cycle_status="failed",
                failed_stage="QUIZ_GENERATION",
                error_message=str(e),
                cycle_summary=f"Cycle failed during quiz generation: {str(e)}",
                stage_records=stage_records,
                timings=timings
            )

        # --- STAGE 8: QUIZ_EVALUATION (DETERMINISTIC) ---
        s_start = time.time()
        try:
            quiz_answers = {}
            for i, q in enumerate(quiz.questions):
                if request.quiz_answer_strategy.lower() == "perfect":
                    quiz_answers[q.question_id] = q.correct_option
                else:
                    quiz_answers[q.question_id] = q.correct_option if (i % 2 == 0) else ((q.correct_option + 1) % 4)

            q_eval_req = QuizEvaluateRequest(
                quiz_id=quiz.quiz_id,
                answers=quiz_answers,
                questions=quiz.questions
            )
            quiz_result = self.evaluate_quiz(q_eval_req, cached_questions=quiz.questions)
            record_stage("QUIZ_EVALUATION", "DETERMINISTIC", s_start, "completed", {
                "score": quiz_result.score,
                "total_questions": quiz_result.total_questions,
                "accuracy_percent": quiz_result.accuracy_percent
            })
        except Exception as e:
            logger.error(f"Stage QUIZ_EVALUATION failed: {e}")
            record_stage("QUIZ_EVALUATION", "DETERMINISTIC", s_start, "failed", {"error": str(e)})
            timings["total_duration_ms"] = round((time.time() - start_time) * 1000.0, 2)
            return ContinuousLearningCycleResponse(
                cycle_id=cycle_id,
                learner_profile=profile,
                assessment=assessment,
                assessment_result=assessment_result,
                initial_competency_analysis=initial_competency_analysis,
                initial_learning_path=initial_learning_path,
                selected_document=selected_document,
                document_analysis=document_analysis,
                rag_retrieval=rag_retrieval,
                quiz=quiz,
                cycle_status="failed",
                failed_stage="QUIZ_EVALUATION",
                error_message=str(e),
                cycle_summary=f"Cycle failed during quiz evaluation: {str(e)}",
                stage_records=stage_records,
                timings=timings
            )

        # --- STAGE 9: AI_FEEDBACK (AI) ---
        s_start = time.time()
        try:
            ai_feedback = quiz_result.feedback
            record_stage("AI_FEEDBACK", "AI", s_start, "completed", {
                "strengths_count": len(ai_feedback.strengths),
                "weaknesses_count": len(ai_feedback.weaknesses),
                "suggested_next_step": ai_feedback.suggested_next_step[:80] if ai_feedback.suggested_next_step else ""
            })
        except Exception as e:
            logger.error(f"Stage AI_FEEDBACK failed: {e}")
            record_stage("AI_FEEDBACK", "AI", s_start, "failed", {"error": str(e)})
            timings["total_duration_ms"] = round((time.time() - start_time) * 1000.0, 2)
            return ContinuousLearningCycleResponse(
                cycle_id=cycle_id,
                learner_profile=profile,
                assessment=assessment,
                assessment_result=assessment_result,
                initial_competency_analysis=initial_competency_analysis,
                initial_learning_path=initial_learning_path,
                selected_document=selected_document,
                document_analysis=document_analysis,
                rag_retrieval=rag_retrieval,
                quiz=quiz,
                quiz_result=quiz_result,
                cycle_status="failed",
                failed_stage="AI_FEEDBACK",
                error_message=str(e),
                cycle_summary=f"Cycle failed during AI feedback: {str(e)}",
                stage_records=stage_records,
                timings=timings
            )

        # --- STAGE 10: COMPETENCY_UPDATE (DETERMINISTIC / MODEL-BASED) ---
        s_start = time.time()
        try:
            old_score = effective_scores.get(target_competency, 50.0)
            update_req = CompetencyUpdateRequest(
                learner_id=request.learner_id,
                competency=target_competency,
                previous_score=old_score,
                quiz_accuracy=quiz_result.accuracy_percent,
                question_difficulty="medium",
                topic_coverage=1.0,
                question_count=quiz_result.total_questions,
                learning_activity=f"Completed Grounded RAG Quiz on {selected_document}"
            )
            competency_update = self.update_competency(update_req)
            updated_competency_profile = dict(effective_scores)
            updated_competency_profile[target_competency] = competency_update.new_score

            record_stage("COMPETENCY_UPDATE", "DETERMINISTIC / MODEL-BASED", s_start, "completed", {
                "competency": target_competency,
                "before": old_score,
                "gain": competency_update.learning_gain,
                "after": competency_update.new_score,
                "model": competency_update.model_name
            })
        except Exception as e:
            logger.error(f"Stage COMPETENCY_UPDATE failed: {e}")
            record_stage("COMPETENCY_UPDATE", "DETERMINISTIC / MODEL-BASED", s_start, "failed", {"error": str(e)})
            timings["total_duration_ms"] = round((time.time() - start_time) * 1000.0, 2)
            return ContinuousLearningCycleResponse(
                cycle_id=cycle_id,
                learner_profile=profile,
                assessment=assessment,
                assessment_result=assessment_result,
                initial_competency_analysis=initial_competency_analysis,
                initial_learning_path=initial_learning_path,
                selected_document=selected_document,
                document_analysis=document_analysis,
                rag_retrieval=rag_retrieval,
                quiz=quiz,
                quiz_result=quiz_result,
                ai_feedback=ai_feedback,
                cycle_status="failed",
                failed_stage="COMPETENCY_UPDATE",
                error_message=str(e),
                cycle_summary=f"Cycle failed during competency update: {str(e)}",
                stage_records=stage_records,
                timings=timings
            )

        # --- STAGE 11: FINAL_GAP_ANALYSIS (HYBRID) ---
        s_start = time.time()
        try:
            final_comp_req = CompetencyAnalyzeRequest(
                role=request.role,
                current_scores=updated_competency_profile
            )
            final_competency_analysis = self.run_competency_analysis(final_comp_req)
            record_stage("FINAL_GAP_ANALYSIS", "HYBRID", s_start, "completed", {
                "gaps_count": len(final_competency_analysis.gaps),
                "new_top_gap": final_competency_analysis.gaps[0].competency if final_competency_analysis.gaps else None
            })
        except Exception as e:
            logger.error(f"Stage FINAL_GAP_ANALYSIS failed: {e}")
            record_stage("FINAL_GAP_ANALYSIS", "HYBRID", s_start, "failed", {"error": str(e)})
            timings["total_duration_ms"] = round((time.time() - start_time) * 1000.0, 2)
            return ContinuousLearningCycleResponse(
                cycle_id=cycle_id,
                learner_profile=profile,
                assessment=assessment,
                assessment_result=assessment_result,
                initial_competency_analysis=initial_competency_analysis,
                initial_learning_path=initial_learning_path,
                selected_document=selected_document,
                document_analysis=document_analysis,
                rag_retrieval=rag_retrieval,
                quiz=quiz,
                quiz_result=quiz_result,
                ai_feedback=ai_feedback,
                competency_update=competency_update,
                updated_competency_profile=updated_competency_profile,
                cycle_status="failed",
                failed_stage="FINAL_GAP_ANALYSIS",
                error_message=str(e),
                cycle_summary=f"Cycle failed during final gap analysis: {str(e)}",
                stage_records=stage_records,
                timings=timings
            )

        # --- STAGE 12: FINAL_RECOMMENDATION (HYBRID) ---
        s_start = time.time()
        try:
            new_gaps = {g.competency: g.gap for g in final_competency_analysis.gaps}
            final_rec_req = LearningRecommendRequest(
                role=request.role,
                department=request.department,
                gaps=new_gaps,
                current_scores=updated_competency_profile
            )
            updated_learning_path = self.generate_learning_path(final_rec_req)
            record_stage("FINAL_RECOMMENDATION", "HYBRID", s_start, "completed", {
                "total_recommended_hours": updated_learning_path.total_recommended_hours,
                "new_top_track": updated_learning_path.learning_paths[0].competency if updated_learning_path.learning_paths else None
            })
        except Exception as e:
            logger.error(f"Stage FINAL_RECOMMENDATION failed: {e}")
            record_stage("FINAL_RECOMMENDATION", "HYBRID", s_start, "failed", {"error": str(e)})
            timings["total_duration_ms"] = round((time.time() - start_time) * 1000.0, 2)
            return ContinuousLearningCycleResponse(
                cycle_id=cycle_id,
                learner_profile=profile,
                assessment=assessment,
                assessment_result=assessment_result,
                initial_competency_analysis=initial_competency_analysis,
                initial_learning_path=initial_learning_path,
                selected_document=selected_document,
                document_analysis=document_analysis,
                rag_retrieval=rag_retrieval,
                quiz=quiz,
                quiz_result=quiz_result,
                ai_feedback=ai_feedback,
                competency_update=competency_update,
                updated_competency_profile=updated_competency_profile,
                final_competency_analysis=final_competency_analysis,
                cycle_status="failed",
                failed_stage="FINAL_RECOMMENDATION",
                error_message=str(e),
                cycle_summary=f"Cycle failed during final recommendation: {str(e)}",
                stage_records=stage_records,
                timings=timings
            )

        # --- CYCLE COMPLETE ---
        timings["total_duration_ms"] = round((time.time() - start_time) * 1000.0, 2)

        new_gap_item = next((g for g in final_competency_analysis.gaps if g.competency == target_competency), None)
        new_gap_val = new_gap_item.gap if new_gap_item else (80.0 - competency_update.new_score)
        new_priority = new_gap_item.priority.value if new_gap_item else "MEDIUM"
        initial_gap_val = top_gap_item.gap if top_gap_item else 35.0

        cycle_summary = (
            f"Continuous learning cycle completed successfully for {request.learner_name} ({request.role}). "
            f"Target competency '{target_competency}' increased from {old_score:.0f}% to {competency_update.new_score:.0f}% "
            f"(+{competency_update.learning_gain:.0f}% gain). Gap reduced from {initial_gap_val:.0f} to {new_gap_val:.0f} ({new_priority}). "
            f"Updated learning path reprioritized '{final_competency_analysis.gaps[0].competency}' as the top development area."
        )

        log_stage("CONTINUOUS_CYCLE_COMPLETE", "completed", {
            "cycle_id": cycle_id,
            "duration_ms": timings["total_duration_ms"],
            "target_competency": target_competency,
            "before": old_score,
            "after": competency_update.new_score
        })

        return ContinuousLearningCycleResponse(
            cycle_id=cycle_id,
            learner_profile=profile,
            assessment=assessment,
            assessment_result=assessment_result,
            initial_competency_analysis=initial_competency_analysis,
            initial_learning_path=initial_learning_path,
            selected_document=selected_document,
            document_analysis=document_analysis,
            rag_retrieval=rag_retrieval,
            quiz=quiz,
            quiz_result=quiz_result,
            ai_feedback=ai_feedback,
            competency_update=competency_update,
            updated_competency_profile=updated_competency_profile,
            final_competency_analysis=final_competency_analysis,
            updated_learning_path=updated_learning_path,
            cycle_summary=cycle_summary,
            cycle_status="completed",
            stage_records=stage_records,
            timings=timings
        )



# Global orchestrator singleton
orchestrator = AIOrchestrator()
