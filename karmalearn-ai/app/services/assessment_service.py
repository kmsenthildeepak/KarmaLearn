"""Assessment generation service with question blueprints, role intelligence, and validation retries."""

from datetime import datetime, timezone
import json
import uuid
from typing import Any, Optional
from app.core.config import settings
from app.core.logging import logger, log_stage
from app.models.assessment import (
    AssessmentGenerateRequest,
    AssessmentGenerateResponse,
    AssessmentQuestion,
    StoredAssessment,
)
from app.services.llm_service import LLMProvider, MockLLMProvider, get_llm_provider
from app.utils.validators import validate_assessment_diversity, validate_assessment_question, validate_blueprint_distribution

# In-memory storage for generated assessments
_ASSESSMENT_STORE: dict[str, StoredAssessment] = {}


class AssessmentService:
    """Orchestrates role intelligence, question blueprinting, LLM generation, and validation."""

    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        self.llm = llm_provider or get_llm_provider()
        self.roles_data = self._load_roles()
        self.framework_data = self._load_framework()

    def _load_framework(self) -> dict[str, dict[str, Any]]:
        """Loads competency descriptions and subcompetencies from competency framework."""
        if settings.FRAMEWORK_FILE.exists():
            try:
                with open(settings.FRAMEWORK_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    comps = {}
                    for domain in data.get("domains", {}).values():
                        for comp in domain.get("competencies", []):
                            comps[comp["name"]] = comp
                    return comps
            except Exception as e:
                logger.error(f"Error loading framework file: {e}")
        return {}

    def store_assessment(self, record: StoredAssessment) -> None:
        """Stores a generated assessment session after verifying blueprint and diversity integrity."""
        bp_val = validate_blueprint_distribution(
            record.questions,
            record.blueprint,
            expected_count=len(record.questions)
        )
        if not bp_val.is_valid:
            raise ValueError(
                f"Cannot store invalid assessment '{record.assessment_id}': blueprint validation failed: {bp_val.errors}"
            )
        div_val = validate_assessment_diversity(record.questions)
        if not div_val.is_valid:
            raise ValueError(
                f"Cannot store invalid assessment '{record.assessment_id}': diversity validation failed: {div_val.errors}"
            )
        _ASSESSMENT_STORE[record.assessment_id] = record
        log_stage("ASSESSMENT_STORED", record.assessment_id, {"question_count": len(record.questions)})

    def get_assessment(self, assessment_id: str) -> Optional[StoredAssessment]:
        """Retrieves a stored assessment session by ID."""
        return _ASSESSMENT_STORE.get(assessment_id)

    def get_all_stored(self) -> dict[str, StoredAssessment]:
        """Returns all stored assessment sessions."""
        return _ASSESSMENT_STORE

    def _load_roles(self) -> dict[str, Any]:
        """Loads available roles and their benchmark competencies."""
        if settings.ROLES_FILE.exists():
            try:
                with open(settings.ROLES_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    roles = {}
                    for r in data.get("roles", []):
                        roles[r["role_name"]] = r
                        if "role_id" in r:
                            roles[r["role_id"]] = r
                    return roles
            except Exception as e:
                logger.error(f"Error reading roles file: {e}")
        return {}

    def get_role_benchmarks(self, role_name: str) -> dict[str, float]:
        """Returns required benchmark competencies for a given role."""
        if role_name in self.roles_data:
            return self.roles_data[role_name].get("required_competencies", {})
        # Case-insensitive check
        for k, v in self.roles_data.items():
            if k.lower() == role_name.lower():
                return v.get("required_competencies", {})
        # Fallback default demo thresholds
        return {
            "Statistical Analysis": 80.0,
            "Data Visualization": 80.0,
            "Python": 70.0,
            "Data Management": 75.0,
            "Communication": 70.0
        }

    def generate_blueprint(
        self,
        current_competencies: dict[str, float],
        required_competencies: dict[str, float],
        total_questions: int = 10,
        experience_years: int = 4
    ) -> dict[str, dict[str, int]]:
        """
        Generates a question blueprint allocating questions and difficulty per competency.
        Grounded in deterministic gap weighting:
        1. Only competencies with positive gaps (required > current) receive questions.
        2. Zero or negative gap competencies receive exactly 0 questions.
        3. Total allocated questions strictly equals total_questions.
        4. Question difficulties (easy, medium, hard) are deterministically allocated.
        """
        gaps: dict[str, float] = {}
        for comp, req in required_competencies.items():
            curr = current_competencies.get(comp, 50.0)
            gap = max(0.0, req - curr)
            gaps[comp] = gap

        positive_gaps = {comp: gap for comp, gap in gaps.items() if gap > 0}
        zero_gaps = {comp: gap for comp, gap in gaps.items() if gap <= 0}

        allocated: dict[str, int] = {}
        for comp in zero_gaps:
            allocated[comp] = 0

        total_pos_gap = sum(positive_gaps.values())
        if total_pos_gap == 0:
            # If all gaps are zero, distribute equally among all competencies
            equal_weight = 1.0 / len(gaps) if gaps else 1.0
            weight_per_comp = {comp: equal_weight for comp in gaps}
            target_comps = list(gaps.keys())
        else:
            weight_per_comp = {comp: (gap / total_pos_gap) for comp, gap in positive_gaps.items()}
            target_comps = list(positive_gaps.keys())

        # Sort target competencies by gap size descending
        sorted_comps = sorted(
            [(c, weight_per_comp[c]) for c in target_comps],
            key=lambda x: x[1],
            reverse=True
        )

        remaining = total_questions
        for comp, wt in sorted_comps:
            count = max(1, round(wt * total_questions))
            count = min(count, remaining)
            allocated[comp] = count
            remaining -= count

        # Balance leftover or deficit strictly within positive gap competencies
        if remaining > 0:
            top_comp = sorted_comps[0][0]
            allocated[top_comp] += remaining
        elif remaining < 0:
            for comp, _ in reversed(sorted_comps):
                if allocated[comp] > 1:
                    deficit = min(-remaining, allocated[comp] - 1)
                    allocated[comp] -= deficit
                    remaining += deficit
                    if remaining == 0:
                        break

        # Compute difficulty distribution per competency based on current score and experience
        blueprint: dict[str, dict[str, int]] = {}
        for comp, count in allocated.items():
            if count == 0:
                blueprint[comp] = {"easy": 0, "medium": 0, "hard": 0}
                continue

            curr_score = current_competencies.get(comp, 50.0)

            if count == 1:
                # Single question: higher mastery or experienced role receives hard question
                if curr_score >= 50.0 or experience_years >= 3:
                    blueprint[comp] = {"easy": 0, "medium": 0, "hard": 1}
                else:
                    blueprint[comp] = {"easy": 1, "medium": 0, "hard": 0}
                continue

            if curr_score < 50:
                # Foundational gap: e.g. 50% easy, 25% medium, 25% hard
                easy = max(1, round(0.5 * count))
                hard = 1 if (count >= 4 and experience_years >= 3) else 0
                medium = count - easy - hard
                if medium < 0:
                    medium = 0
                    easy = count - hard
            elif curr_score < 75:
                # Intermediate gap
                hard = max(1, round(0.3 * count))
                easy = max(1, round(0.2 * count))
                medium = count - easy - hard
                if medium < 0:
                    medium = 0
                    easy = count - hard
            else:
                # Advanced gap
                easy = 1 if count >= 3 else 0
                hard = max(1, round(0.5 * count))
                medium = count - easy - hard
                if medium < 0:
                    medium = 0
                    hard = count - easy

            blueprint[comp] = {
                "easy": easy,
                "medium": medium,
                "hard": hard
            }

        return blueprint

    def generate_assessment(self, request: AssessmentGenerateRequest) -> AssessmentGenerateResponse:
        """
        Executes the assessment generation architecture:
        Learner Profile -> Gap Calculation -> Blueprint Generation -> LLM Generation ->
        Blueprint Distribution Validation -> Schema Validation -> Regenerate if invalid -> Return.
        """
        assessment_id = f"ASSESS-{uuid.uuid4().hex[:8].upper()}"
        required_competencies = self.get_role_benchmarks(request.role)

        # 1. Blueprint Generation
        blueprint = self.generate_blueprint(
            current_competencies=request.current_competencies,
            required_competencies=required_competencies,
            total_questions=request.question_count,
            experience_years=request.experience_years
        )
        log_stage("ASSESSMENT_BLUEPRINT", "generated", {"blueprint": blueprint})

        # 2. Build structured competency details from framework for the blueprint
        competency_details = []
        for comp, diffs in blueprint.items():
            comp_q_count = sum(diffs.values())
            if comp_q_count > 0:
                meta = self.framework_data.get(comp, {})
                subcomps = meta.get("subcompetencies", [])
                desc = meta.get("description", "")
                competency_details.append({
                    "competency": comp,
                    "description": desc,
                    "subcompetencies": subcomps,
                    "required_difficulty_counts": {k: v for k, v in diffs.items() if v > 0},
                    "total_questions": comp_q_count
                })

        system_prompt = (
            "You are an expert psychometrician and curriculum specialist for India's Official Statistical System (MoSPI).\n"
            "Your role is to generate rigorous, competency-tagged multiple choice questions (MCQs) for capacity building.\n"
            "You must strictly output valid JSON matching the requested blueprint and schema."
        )

        base_prompt = (
            f"Generate an official capacity building assessment for:\n"
            f"- Assessment Session: {assessment_id}\n"
            f"- Cadre Role: {request.role}\n"
            f"- Department: {request.department}\n"
            f"- Experience: {request.experience_years} years\n"
            f"- Total Questions Required: {request.question_count}\n\n"
            f"LEARNER CONTEXT:\n"
            f"- Current Assessed Competency Levels: {json.dumps(request.current_competencies)}\n"
            f"- Required Benchmark Levels: {json.dumps(required_competencies)}\n\n"
            f"Question Blueprint:\n"
            f"{json.dumps(blueprint, indent=2)}\n\n"
            f"TARGET COMPETENCY FRAMEWORK & SUBCOMPETENCIES:\n"
            f"{json.dumps(competency_details, indent=2)}\n\n"
            f"QUALITY & CONTEXTUALIZATION GUIDELINES:\n"
            f"1. Contextualize questions to Official Statistics in India where appropriate (e.g. sample surveys, NSSO/CSO methodologies, survey microdata, statistical reports, official dashboards, National Accounts, PLFS, data quality, GSBPM).\n"
            f"2. Avoid generic interview or trivia questions. Focus on practical, role-aligned competence.\n"
            f"3. Explanations must be thorough and educational, explaining why the correct choice is right.\n\n"
            f"STRICT RULES (ANY VIOLATION WILL RESULT IN IMMEDIATE REJECTION):\n"
            f"1. Follow the exact blueprint: generate exactly the specified count for each (competency, difficulty) combination.\n"
            f"2. Generate only requested competencies. Competencies with 0 allocation must receive NO questions.\n"
            f"3. Generate only requested difficulty levels.\n"
            f"4. Exactly {request.question_count} questions in total.\n"
            f"5. Each question must have exactly 4 distinct options with correct_option index 0, 1, 2, or 3.\n"
            f"6. No duplicate options within any question.\n"
            f"7. No duplicate questions across the assessment.\n"
            f"8. Each question must include: question_id (e.g. 'Q-DV-E01'), question, options, correct_option, competency, subcompetency, difficulty (easy/medium/hard), weight (1.0), and explanation.\n"
            f"9. Output strictly valid JSON with root key 'questions': list of question objects."
        )

        max_retries = settings.LLM_MAX_RETRIES
        current_prompt = base_prompt
        validated_questions: list[AssessmentQuestion] = []
        all_errors: list[str] = []

        for attempt in range(1, max_retries + 1):
            log_stage("ASSESSMENT_GENERATION", f"attempt_{attempt}", {"provider": self.llm.provider_name})
            try:
                data = self.llm.generate_json(current_prompt, system_prompt=system_prompt)
                raw_questions = data.get("questions", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])

                candidate_questions: list[AssessmentQuestion] = []
                schema_errors: list[str] = []
                seen_ids: set[str] = set()
                seen_questions: set[str] = set()

                # Schema & Quality Validation
                for item in raw_questions:
                    try:
                        q_obj = AssessmentQuestion(**item)
                        val = validate_assessment_question(q_obj, existing_ids=seen_ids)
                        if val.is_valid:
                            # Quality check: duplicate question text
                            q_norm = q_obj.question.strip().lower()
                            if q_norm in seen_questions:
                                schema_errors.append(f"Duplicate question text found: '{q_obj.question[:40]}...'")
                            else:
                                candidate_questions.append(q_obj)
                                seen_ids.add(q_obj.question_id)
                                seen_questions.add(q_norm)
                        else:
                            schema_errors.extend(val.errors)
                    except Exception as parse_err:
                        schema_errors.append(f"Failed to parse question: {parse_err}")

                # Blueprint Distribution & Diversity Validation
                bp_val = validate_blueprint_distribution(
                    candidate_questions,
                    blueprint,
                    expected_count=request.question_count
                )
                div_val = validate_assessment_diversity(candidate_questions)

                if bp_val.is_valid and div_val.is_valid and len(candidate_questions) == request.question_count and not schema_errors:
                    validated_questions = candidate_questions
                    log_stage(
                        "ASSESSMENT_VALIDATION",
                        "passed",
                        {"attempt": attempt, "question_count": len(validated_questions)}
                    )
                    break
                else:
                    all_errors = schema_errors + bp_val.errors + div_val.errors
                    logger.warning(f"Assessment generation attempt {attempt} failed blueprint validation: {all_errors}")
                    if attempt < max_retries:
                        # Construct targeted regeneration feedback comparing Expected vs Received counts
                        actual_dist: dict[str, dict[str, int]] = {}
                        for q in candidate_questions:
                            c = q.competency
                            d = q.difficulty.lower().strip()
                            if c not in actual_dist:
                                actual_dist[c] = {"easy": 0, "medium": 0, "hard": 0}
                            actual_dist[c][d] = actual_dist[c].get(d, 0) + 1

                        comp_feedback = []
                        for comp, exp_diffs in blueprint.items():
                            exp_str = f"easy={exp_diffs.get('easy', 0)} medium={exp_diffs.get('medium', 0)} hard={exp_diffs.get('hard', 0)}"
                            act_diffs = actual_dist.get(comp, {"easy": 0, "medium": 0, "hard": 0})
                            act_str = f"easy={act_diffs.get('easy', 0)} medium={act_diffs.get('medium', 0)} hard={act_diffs.get('hard', 0)}"
                            if exp_str != act_str:
                                comp_feedback.append(f"  {comp}:\n    Expected: {exp_str}\n    Received: {act_str}")

                        feedback_msg = (
                            f"CRITICAL REGENERATION FEEDBACK (Attempt {attempt} REJECTED):\n"
                            f"Your previous output violated the blueprint distribution with these errors:\n"
                            + "\n".join(f"- {e}" for e in all_errors[:6])
                            + "\n\nDistribution Discrepancies:\n"
                            + ("\n".join(comp_feedback) if comp_feedback else "Question count or schema mismatch.")
                            + f"\n\nYou MUST regenerate the questions so that the distribution EXACTLY matches the blueprint: {json.dumps(blueprint)}."
                        )
                        current_prompt = f"{base_prompt}\n\n{feedback_msg}"
            except Exception as e:
                logger.error(f"Error during assessment generation attempt {attempt}: {e}")
                if attempt == max_retries:
                    if self.llm.provider_name == "mock" or settings.LLM_FALLBACK_TO_MOCK:
                        logger.warning(f"Real LLM call failed on attempt {attempt}: {e}. Falling back to mock generator.")
                        break
                    else:
                        raise RuntimeError(f"Real LLM generation failed ({type(e).__name__}): {e}") from e

        # Fallback handling if questions were not produced or validated
        if not validated_questions or len(validated_questions) != request.question_count:
            if self.llm.provider_name == "mock" or settings.LLM_FALLBACK_TO_MOCK:
                logger.info("Fulfilling blueprint slots via deterministic mock generator.")
                mock_provider = MockLLMProvider()
                mock_data = mock_provider.generate_json(base_prompt)
                fallback_candidates = [AssessmentQuestion(**item) for item in mock_data.get("questions", [])]
                # Validate that fallback questions strictly satisfy the blueprint and diversity
                fb_val = validate_blueprint_distribution(
                    fallback_candidates,
                    blueprint,
                    expected_count=request.question_count
                )
                fb_div_val = validate_assessment_diversity(fallback_candidates)
                if fb_val.is_valid and fb_div_val.is_valid and len(fallback_candidates) == request.question_count:
                    validated_questions = fallback_candidates
                else:
                    err_msg = fb_val.errors + fb_div_val.errors
                    raise RuntimeError(
                        f"Fallback mock generator failed to produce a valid blueprint distribution or diverse questions: {err_msg}"
                    )
            else:
                err_summary = "; ".join(all_errors[:4]) if all_errors else "Failed to generate valid assessment questions."
                raise RuntimeError(
                    f"Assessment question generation failed validation after {max_retries} attempts: {err_summary}"
                )

        # Final Strict Validation Guard:
        # Every assessment MUST strictly pass blueprint validation and exact question count before storage.
        if not validated_questions or len(validated_questions) != request.question_count:
            raise RuntimeError(
                f"Assessment generation failed: expected {request.question_count} validated questions, got {len(validated_questions)}."
            )

        final_bp_val = validate_blueprint_distribution(
            validated_questions,
            blueprint,
            expected_count=request.question_count
        )
        final_div_val = validate_assessment_diversity(validated_questions)
        if not final_bp_val.is_valid:
            raise RuntimeError(
                f"Assessment failed final blueprint validation before storage: {final_bp_val.errors}"
            )
        if not final_div_val.is_valid:
            raise RuntimeError(
                f"Assessment failed final diversity validation before storage: {final_div_val.errors}"
            )

        # Store generated assessment session with metadata
        created_at = datetime.now(timezone.utc).isoformat()
        learner_context = {
            "experience_years": request.experience_years,
            "current_competencies": request.current_competencies,
            "question_count": request.question_count,
        }
        stored_record = StoredAssessment(
            assessment_id=assessment_id,
            role=request.role,
            department=request.department,
            learner_context=learner_context,
            blueprint=blueprint,
            questions=validated_questions,
            created_at=created_at
        )
        self.store_assessment(stored_record)

        return AssessmentGenerateResponse(
            assessment_id=assessment_id,
            role=request.role,
            department=request.department,
            blueprint=blueprint,
            total_questions=len(validated_questions),
            questions=validated_questions
        )
