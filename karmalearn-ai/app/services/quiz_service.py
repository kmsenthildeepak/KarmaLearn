"""Quiz generation service producing strictly grounded MCQs with chunk attribution."""

import json
import re
import uuid
from typing import Any, Optional
from app.core.logging import logger, log_stage
from app.models.quiz import QuizGenerateRequest, QuizGenerateResponse, QuizMCQ
from app.services.llm_service import LLMProvider, get_llm_provider
from app.services.rag_service import RAGService, rag_service
from app.utils.validators import validate_quiz_mcq


class QuizService:
    """Generates and validates grounded MCQs retrieved from indexed document chunks."""

    def __init__(self, llm_provider: Optional[LLMProvider] = None, rag: Optional[RAGService] = None):
        self.llm = llm_provider or get_llm_provider()
        self.rag = rag or rag_service
        self._served_history: dict[str, list[str]] = {}

    def reset_history(self, document_id: Optional[str] = None, learner_id: Optional[str] = None):
        """Clears served question history for a document/learner or entirely."""
        if not document_id and not learner_id:
            self._served_history.clear()
            return
        keys_to_remove = [
            k for k in self._served_history
            if (not document_id or k.startswith(f"{document_id}:"))
            and (not learner_id or f":{learner_id}:" in k)
        ]
        for k in keys_to_remove:
            self._served_history.pop(k, None)

    def generate_quiz(self, request: QuizGenerateRequest) -> QuizGenerateResponse:
        """
        Retrieves relevant document chunks and prompts LLM to formulate strictly grounded MCQs
        with source chunk IDs and page citations.
        """
        quiz_id = f"QUIZ-{uuid.uuid4().hex[:8].upper()}"
        target_topic = request.topic or "Data Visualization"
        target_comp = request.competency or "Data Visualization"

        session_key = f"{request.document_id}:{request.learner_id or 'default'}:{target_topic}"
        served_so_far = self._served_history.get(session_key, [])
        excluded_list = list(dict.fromkeys(served_so_far + (request.excluded_questions or [])))

        log_stage("QUIZ_GENERATION", "started", {
            "doc_id": request.document_id,
            "topic": target_topic,
            "excluded_count": len(excluded_list)
        })

        # 1. Retrieve grounded context chunks via RAG
        # Strip any course codes (e.g., U21Cs303) from target topic for search query
        clean_topic = re.sub(r"\b[A-Z]{1,4}\d{2,4}[A-Z0-9]*\b", "", target_topic, flags=re.IGNORECASE).strip()
        query_parts = [p for p in [clean_topic, target_comp] if p]
        clean_query = " ".join(query_parts) if query_parts else "data visualization"

        retrieved_chunks = self.rag.retrieve_relevant_chunks(
            document_id=request.document_id,
            query=clean_query,
            top_k=max(50, request.question_count * 8)
        )

        if not retrieved_chunks:
            # Fallback to all document chunks if query-specific search yielded empty
            retrieved_chunks = self.rag.get_all_chunks(request.document_id)

        if not retrieved_chunks:
            raise ValueError(f"No indexed content available for document '{request.document_id}'. Please upload/analyze first.")

        available_chunk_ids = {c.chunk_id for c in retrieved_chunks}
        chunk_text_map = {c.chunk_id: c.text for c in retrieved_chunks}

        context_blocks = []
        for ch in retrieved_chunks:
            context_blocks.append(
                f"[Chunk ID: {ch.chunk_id} | Page/Slide: {ch.page_or_slide} | Topic: {', '.join(ch.topics)}]\n"
                f"{ch.text}\n"
            )
        combined_context = "\n---\n".join(context_blocks)

        excluded_section = ""
        if excluded_list:
            excluded_section = f"\n\nEXCLUDED PREVIOUS QUESTIONS:\n{json.dumps(excluded_list)}"

        # 2. Formulate grounded prompt
        prompt = (
            f"You are the MoSPI KarmaLearn Grounded Quiz Generator.\n"
            f"Generate exactly {request.question_count} Multiple Choice Questions (MCQs) for competency '{target_comp}' and topic '{target_topic}'.\n\n"
            f"STRICT GROUNDING INSTRUCTIONS:\n"
            f"1. Use ONLY the supplied source context below.\n"
            f"2. Do NOT introduce external facts, concepts, or terms not supported by the source material.\n"
            f"3. Every question must have exactly 4 options with exactly one correct answer (index 0 to 3).\n"
            f"4. You MUST cite the exact 'source_chunk_ids' (e.g. ['{retrieved_chunks[0].chunk_id}']) and 'page_or_slide' number.\n"
            f"5. Include 'source_quote' containing the verbatim sentence from the chunk supporting the correct answer.\n"
            f"6. Difficulty must be: '{request.difficulty}'.\n"
            f"7. Do NOT generate questions that test the same concepts or have similar wording to any in the EXCLUDED PREVIOUS QUESTIONS list.\n\n"
            f"SOURCE CONTEXT:\n{combined_context}"
            f"{excluded_section}\n\n"
            f"Output strictly valid JSON with key 'questions': list of question objects matching schema."
        )

        validated_fresh: list[QuizMCQ] = []
        validated_recycled: list[QuizMCQ] = []
        seen_in_quiz: set[str] = set()
        excluded_set: set[str] = {q.strip().lower() for q in excluded_list}
        max_retries = 3

        def process_raw_candidates(raw_items: list[dict[str, Any]]) -> None:
            for item in raw_items:
                if len(validated_fresh) >= request.question_count:
                    break
                try:
                    q_raw = item.get("question", "").strip().lower()
                    if not q_raw or q_raw in seen_in_quiz:
                        continue

                    idx = len(seen_in_quiz)
                    fallback_ch = retrieved_chunks[idx % len(retrieved_chunks)]
                    if "source_chunk_ids" not in item or not item["source_chunk_ids"]:
                        item["source_chunk_ids"] = [fallback_ch.chunk_id]
                    if "page_or_slide" not in item:
                        item["page_or_slide"] = fallback_ch.page_or_slide
                    if "competency" not in item:
                        item["competency"] = target_comp
                    if "topic" not in item:
                        item["topic"] = target_topic
                    item["question_id"] = f"{quiz_id}-Q{idx + 1:02d}"

                    mcq_obj = QuizMCQ(**item)
                    val = validate_quiz_mcq(
                        mcq_obj,
                        existing_questions=seen_in_quiz,
                        available_chunk_ids=available_chunk_ids,
                        chunk_text_map=chunk_text_map
                    )
                    if val.is_valid:
                        seen_in_quiz.add(q_raw)
                        q_norm = re.sub(r"[^\w\s]", "", q_raw).strip()
                        norm_excluded = {re.sub(r"[^\w\s]", "", ex).strip() for ex in excluded_set}
                        if q_raw in excluded_set or q_norm in norm_excluded:
                            validated_recycled.append(mcq_obj)
                        else:
                            validated_fresh.append(mcq_obj)
                    else:
                        logger.warning(f"MCQ validation failed: {val.errors} | Q: '{mcq_obj.question}' | Ans: '{mcq_obj.options[mcq_obj.correct_option]}' | Quote: '{mcq_obj.source_quote}'")
                except Exception as e:
                    logger.warning(f"Error parsing generated MCQ: {e}")

        for attempt in range(1, max_retries + 1):
            try:
                data = self.llm.generate_json(prompt)
                raw_items = data.get("questions", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
                process_raw_candidates(raw_items)
                if len(validated_fresh) >= request.question_count:
                    break
            except Exception as e:
                logger.error(f"Quiz generation attempt {attempt} failed: {e}")

        # Fallback to mock provider if needed
        if (len(validated_fresh) + len(validated_recycled)) < request.question_count:
            from app.services.llm_service import MockLLMProvider
            mock_provider = MockLLMProvider()
            mock_data = mock_provider.generate_json(prompt)
            process_raw_candidates(mock_data.get("questions", []))

        # Assemble: All fresh candidates first; only recycle previously served questions if pool is exhausted
        final_questions = (validated_fresh + validated_recycled)[:request.question_count]

        if len(final_questions) < request.question_count:
            raise ValueError(f"Insufficient grounded material in document '{request.document_id}' to generate {request.question_count} valid MCQs.")

        # Re-index question IDs cleanly
        for idx, q in enumerate(final_questions, start=1):
            q.question_id = f"{quiz_id}-Q{idx:02d}"

        # Update history with newly served questions
        if session_key not in self._served_history:
            self._served_history[session_key] = []
        for q in final_questions:
            q_text = q.question.strip()
            if q_text not in self._served_history[session_key]:
                self._served_history[session_key].append(q_text)

        logger.info(
            f"[QUIZ_SERVICE_DIAGNOSTIC] document_id='{request.document_id}' | "
            f"learner_id='{request.learner_id}' | "
            f"topic='{target_topic}' | "
            f"frontend_excluded_count={len(request.excluded_questions or [])} | "
            f"server_history_count={len(served_so_far)} | "
            f"validated_fresh={len(validated_fresh)} | "
            f"validated_recycled={len(validated_recycled)} | "
            f"selected_count={len(final_questions)}"
        )

        return QuizGenerateResponse(
            quiz_id=quiz_id,
            document_id=request.document_id,
            competency=target_comp,
            topic=target_topic,
            total_questions=len(final_questions),
            questions=final_questions
        )


quiz_service = QuizService()
