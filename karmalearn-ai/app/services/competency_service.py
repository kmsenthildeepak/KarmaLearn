"""Competency gap analysis, priority classification, and evidence-based competency updating."""

import json
from typing import Any, Optional
from app.core.config import settings
from app.core.logging import logger, log_stage
from app.models.competency import (
    CompetencyAnalyzeRequest,
    CompetencyAnalyzeResponse,
    CompetencyGapItem,
    CompetencyUpdateRequest,
    CompetencyUpdateResponse,
    PriorityLevel,
)
from app.services.llm_service import LLMProvider, get_llm_provider


class CompetencyService:
    """Handles deterministic competency calculations, gap ranking, and evidence-based updates."""

    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        self.llm = llm_provider or get_llm_provider()
        self.roles_data = self._load_roles()

    def _load_roles(self) -> dict[str, Any]:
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
                logger.error(f"Failed to load roles: {e}")
        return {}

    def analyze_gaps(self, request: CompetencyAnalyzeRequest) -> CompetencyAnalyzeResponse:
        """
        Deterministically computes gaps = (required - current), assigns categorical priorities
        (HIGH: >=25, MEDIUM: >=10, LOW: <10), and invokes LLM for a qualitative summary.
        """
        # Determine required benchmark scores
        role_name = request.role or "Statistical Officer"
        matched_role = self.roles_data.get(role_name)
        if not matched_role:
            r_lower = role_name.lower().strip()
            for k, v in self.roles_data.items():
                k_lower = k.lower().strip()
                if (k_lower == r_lower or
                    ("sss" in r_lower and ("subordinate" in k_lower or "junior statistical" in k_lower)) or
                    ("iss" in r_lower and "indian statistical" in k_lower) or
                    ("state des" in r_lower and "state directorate" in k_lower) or
                    ("data scientist" in r_lower and "data scientist" in k_lower) or
                    (len(r_lower) > 4 and (r_lower in k_lower or k_lower in r_lower))):
                    matched_role = v
                    break

        if request.required_scores:
            required = request.required_scores
            disclaimer = "Custom provided benchmark competency scores."
        elif matched_role:
            required = matched_role.get("required_competencies", {})
            disclaimer = matched_role.get(
                "disclaimer",
                "PROTOTYPE / DEMO THRESHOLDS: Demonstration benchmarks for SIH26101 prototype validation."
            )
        else:
            required = {
                "Statistical Analysis": 80.0,
                "Data Visualization": 80.0,
                "Python": 70.0,
                "Data Management": 75.0,
                "Communication": 70.0
            }
            disclaimer = "Default demo benchmarks (not official MoSPI thresholds)."

        # Determine target competencies to evaluate
        if request.current_scores and len(request.current_scores) > 0:
            eval_competencies = list(request.current_scores.keys())
        else:
            eval_competencies = list(required.keys())

        # Deterministic Gap Calculation
        gaps_list: list[CompetencyGapItem] = []
        priority_map: dict[PriorityLevel, list[str]] = {
            PriorityLevel.HIGH: [],
            PriorityLevel.MEDIUM: [],
            PriorityLevel.LOW: []
        }

        for comp in eval_competencies:
            req_val = float(required.get(comp, 75.0))
            curr_val = float(request.current_scores.get(comp, 50.0) if request.current_scores else 50.0)
            gap_val = round(req_val - curr_val, 1)

            # Strict architectural priority rule:
            # gap >= 25 -> HIGH
            # gap >= 10 -> MEDIUM
            # gap < 10 -> LOW
            if gap_val >= 25.0:
                priority = PriorityLevel.HIGH
            elif gap_val >= 10.0:
                priority = PriorityLevel.MEDIUM
            else:
                priority = PriorityLevel.LOW

            priority_map[priority].append(comp)

            gaps_list.append(
                CompetencyGapItem(
                    competency=comp,
                    current_score=curr_val,
                    required_score=req_val,
                    gap=gap_val,
                    priority=priority,
                    role_importance=1.0
                )
            )

        # Sort order: 1. Priority (HIGH then MEDIUM then LOW), 2. Gap size descending
        priority_weight = {PriorityLevel.HIGH: 3, PriorityLevel.MEDIUM: 2, PriorityLevel.LOW: 1}
        gaps_list.sort(key=lambda item: (priority_weight[item.priority], item.gap), reverse=True)

        # Generate qualitative LLM explanation
        prompt = (
            f"You are the MoSPI KarmaLearn AI Competency Advisor.\n"
            f"Analyze these competency gap results for role: '{role_name}':\n"
            f"{json.dumps([{ 'competency': g.competency, 'current': g.current_score, 'required': g.required_score, 'gap': g.gap, 'priority': g.priority.value } for g in gaps_list], indent=2)}\n\n"
            f"Provide a concise, professional 3-sentence summary highlighting the learner's strengths and prioritizing the most urgent development areas.\n"
            f"Output JSON with key 'summary': string."
        )

        try:
            llm_result = self.llm.generate_json(prompt)
            ai_summary = llm_result.get("summary") if isinstance(llm_result, dict) else str(llm_result)
        except Exception as e:
            logger.warning(f"LLM gap summary failed: {e}. Using deterministic synthesis.")
            high_list = priority_map[PriorityLevel.HIGH]
            med_list = priority_map[PriorityLevel.MEDIUM]
            if not high_list and not med_list:
                ai_summary = (
                    "All evaluated competencies meet or exceed prototype role benchmarks; "
                    "no positive competency deficiencies detected."
                )
            else:
                high_str = ", ".join(high_list) or "None"
                med_str = ", ".join(med_list) or "None"
                ai_summary = (
                    f"Priority capacity building needed in HIGH priority competencies: {high_str}. "
                    f"Moderate developmental needs are present in: {med_str}."
                )

        return CompetencyAnalyzeResponse(
            role=role_name,
            is_demo_threshold=True,
            disclaimer=disclaimer,
            gaps=gaps_list,
            priority_summary=priority_map,
            ai_summary=ai_summary
        )

    def update_competency_from_evidence(
        self,
        request: CompetencyUpdateRequest
    ) -> CompetencyUpdateResponse:
        """
        Calculates an evidence-based competency score update using deterministic multi-factor gains:
        learning_gain = f(accuracy, difficulty, topic_coverage, question_count, headroom)
        new_score = min(100.0, round(previous_score + learning_gain, 1))

        Design Rationale:
        - accuracy_factor: (accuracy / 100.0)
        - difficulty_factor: easy=0.75, medium=1.00, hard=1.25
        - coverage_factor: fraction of subtopics covered (0.0 to 1.0)
        - headroom: remaining points to 100.0, preventing ceiling overshoot
        - max_gain_per_module: 25.0 points
        """
        # 1. Factors
        accuracy_factor = max(0.0, min(1.0, request.quiz_accuracy / 100.0))

        diff_str = request.question_difficulty.lower()
        if diff_str == "hard":
            difficulty_factor = 1.25
        elif diff_str == "medium":
            difficulty_factor = 1.00
        else:
            difficulty_factor = 0.75

        coverage_factor = max(0.2, min(1.0, request.topic_coverage))
        count_factor = min(1.0, request.question_count / 5.0)  # full gain reached at 5+ questions

        headroom = max(0.0, 100.0 - request.previous_score)

        # Baseline maximum gain reachable in an intensive learning/quiz unit is 25 points or 40% of headroom
        base_potential = min(25.0, headroom * 0.40)

        raw_gain = accuracy_factor * difficulty_factor * coverage_factor * count_factor * base_potential
        learning_gain = round(raw_gain, 1)

        new_score = min(100.0, round(request.previous_score + learning_gain, 1))

        explanation = (
            f"Competency '{request.competency}' increased by +{learning_gain:.1f} points "
            f"(from {request.previous_score:.1f} to {new_score:.1f}) based on {request.quiz_accuracy:.0f}% accuracy "
            f"across {request.question_count} {request.question_difficulty}-level questions "
            f"with {request.topic_coverage * 100:.0f}% topic coverage ({request.learning_activity})."
        )

        return CompetencyUpdateResponse(
            competency=request.competency,
            previous_score=request.previous_score,
            learning_gain=learning_gain,
            new_score=new_score,
            model_name="MVP evidence-based competency update model",
            gain_breakdown={
                "accuracy_factor": round(accuracy_factor, 2),
                "difficulty_factor": round(difficulty_factor, 2),
                "coverage_factor": round(coverage_factor, 2),
                "count_factor": round(count_factor, 2),
                "headroom": round(headroom, 1),
                "calculated_gain": learning_gain
            },
            explanation=explanation
        )
