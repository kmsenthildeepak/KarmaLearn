"""Hybrid recommendation service for iGOT Karmayogi and TPAC/NSSTA learning resources."""

import json
from typing import Any, Optional
from app.core.config import settings
from app.core.logging import logger
from app.models.competency import PriorityLevel
from app.models.learning import (
    CompetencyLearningPath,
    LearningRecommendRequest,
    LearningRecommendResponse,
    LearningResource,
    RankedResource,
)


class RecommendationService:
    """Ranks and groups iGOT/TPAC learning resources based on multi-factor hybrid scoring."""

    def __init__(self):
        self.catalog = self._load_catalog()

    def _load_catalog(self) -> list[LearningResource]:
        """Loads curated prototype learning resources."""
        if settings.RESOURCES_FILE.exists():
            try:
                with open(settings.RESOURCES_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return [LearningResource(**item) for item in data.get("resources", [])]
            except Exception as e:
                logger.error(f"Failed to load learning resources: {e}")
        return []

    def recommend(self, request: LearningRecommendRequest) -> LearningRecommendResponse:
        """
        Ranks learning resources using a multi-factor hybrid recommendation scoring formula.

        NOTE:
        These weights are implementation choices for the prototype, not SIH-prescribed values:
        - 40% competency gap match
        - 20% role relevance
        - 15% skill level match
        - 10% prerequisite match
        - 10% learning history (penalizing already completed courses)
        - 5% duration preference
        """
        completed_set = set(request.completed_resource_ids)
        ranked_items: list[RankedResource] = []

        # Identify competencies with positive gaps
        target_gaps = {comp: gap for comp, gap in request.gaps.items() if gap > 0}
        max_gap = max(target_gaps.values()) if target_gaps else 1.0

        for res in self.catalog:
            # 1. Competency Gap Match (40% weight)
            # Find best gap among competencies taught by this resource
            matching_gaps = [target_gaps.get(c, 0.0) for c in res.competencies]
            best_gap = max(matching_gaps) if matching_gaps else 0.0
            matched_comp = next(
                (c for c in res.competencies if target_gaps.get(c, 0.0) == best_gap),
                res.competencies[0] if res.competencies else "General"
            )
            gap_match_score = (best_gap / max_gap) * 100.0 if max_gap > 0 else 0.0

            # 2. Role Relevance (20% weight)
            role_match = 100.0 if request.role in res.role_tags else 40.0
            dept_match = 100.0 if request.department in res.department_tags else 50.0
            role_relevance_score = (role_match * 0.6) + (dept_match * 0.4)

            # 3. Skill Level Match (15% weight)
            # If gap is high (>=25), beginner/intermediate is prioritized; if gap is small, advanced is prioritized
            if best_gap >= 25.0:
                level_score = 100.0 if res.level == "Beginner" else (80.0 if res.level == "Intermediate" else 40.0)
            elif best_gap >= 10.0:
                level_score = 100.0 if res.level == "Intermediate" else (70.0 if res.level == "Beginner" else 60.0)
            else:
                level_score = 100.0 if res.level == "Advanced" else 70.0

            # 4. Prerequisite Match (10% weight)
            if not res.prerequisites:
                prereq_score = 100.0
            else:
                met = sum(1 for p in res.prerequisites if p in completed_set)
                prereq_score = (met / len(res.prerequisites)) * 100.0

            # 5. Learning History (10% weight)
            # Severe penalty if already completed to prevent redundant recommendations
            history_score = 0.0 if res.id in completed_set else 100.0

            # 6. Duration Preference (5% weight)
            preferred_dur = request.preferred_max_duration_hours or 20.0
            duration_score = max(0.0, 100.0 - (abs(res.duration_hours - (preferred_dur / 5.0)) * 10.0))

            # Composite hybrid score
            # 40% gap, 20% role, 15% level, 10% prereq, 10% history, 5% duration
            final_score = (
                (0.40 * gap_match_score)
                + (0.20 * role_relevance_score)
                + (0.15 * level_score)
                + (0.10 * prereq_score)
                + (0.10 * history_score)
                + (0.05 * duration_score)
            )

            # Assign categorical priority based on matched competency gap
            if best_gap >= 25.0:
                priority = PriorityLevel.HIGH
            elif best_gap >= 10.0:
                priority = PriorityLevel.MEDIUM
            else:
                priority = PriorityLevel.LOW

            reason = (
                f"Addresses {matched_comp} ({priority.value} priority, gap {best_gap:.1f}). "
                f"Tailored for {request.role} via {res.source}."
            )

            breakdown = {
                "gap_match": round(gap_match_score, 1),
                "role_relevance": round(role_relevance_score, 1),
                "skill_level_match": round(level_score, 1),
                "prerequisite_match": round(prereq_score, 1),
                "learning_history": round(history_score, 1),
                "duration_preference": round(duration_score, 1),
                "final_score": round(final_score, 1)
            }

            ranked_items.append(
                RankedResource(
                    id=res.id,
                    source=res.source,
                    title=res.title,
                    competencies=res.competencies,
                    modules=res.modules,
                    duration_hours=res.duration_hours,
                    level=res.level,
                    recommendation_score=round(final_score, 1),
                    matched_competency=matched_comp,
                    priority=priority,
                    reason=reason,
                    score_breakdown=breakdown
                )
            )

        # Sort all resources descending by final recommendation score
        ranked_items.sort(key=lambda x: x.recommendation_score, reverse=True)

        # Group into structured competency learning paths
        # Prioritize top 3 priority gap competencies
        priority_order = [PriorityLevel.HIGH, PriorityLevel.MEDIUM, PriorityLevel.LOW]
        grouped: dict[str, list[RankedResource]] = {}
        for item in ranked_items:
            # Only include courses with positive gap match
            if item.score_breakdown["gap_match"] > 0:
                grouped.setdefault(item.matched_competency, []).append(item)

        learning_paths: list[CompetencyLearningPath] = []
        total_hours = 0.0

        for comp, courses in grouped.items():
            comp_priority = courses[0].priority
            comp_hours = round(sum(c.duration_hours for c in courses), 1)
            all_modules: list[str] = []
            for c in courses:
                all_modules.extend(c.modules)

            total_hours += comp_hours
            learning_paths.append(
                CompetencyLearningPath(
                    competency=comp,
                    priority=comp_priority,
                    estimated_learning_time_hours=comp_hours,
                    modules_summary=all_modules,
                    resources=courses
                )
            )

        # Sort learning paths by priority, then by gap descending, then hours
        learning_paths.sort(
            key=lambda p: (
                priority_order.index(p.priority) if p.priority in priority_order else 99,
                -target_gaps.get(p.competency, 0.0),
                -p.estimated_learning_time_hours
            )
        )

        recommendation_mode = "REMEDIATION"
        recommendation_note = (
            f"Selected {len(learning_paths)} gap-remediation learning track(s) totaling "
            f"{round(total_hours, 1)} hours from curated prototype iGOT/TPAC records."
        )

        # When all evaluated gaps <= 0 (learner meets or exceeds benchmarks), provide an explicit enrichment track
        # so learning_paths and total_recommended_hours never contradict all_ranked_resources.
        if not learning_paths and ranked_items:
            recommendation_mode = "ENRICHMENT"
            enrichment_courses = [
                RankedResource(
                    id=item.id,
                    source=item.source,
                    title=item.title,
                    competencies=item.competencies,
                    modules=item.modules,
                    duration_hours=item.duration_hours,
                    level=item.level,
                    recommendation_score=item.recommendation_score,
                    matched_competency=item.matched_competency,
                    priority=PriorityLevel.LOW,
                    reason=(
                        f"Optional enrichment resource for '{item.matched_competency}' "
                        f"(all evaluated competencies meet or exceed role benchmarks). "
                        f"Prototype catalog entry via {item.source}."
                    ),
                    score_breakdown=item.score_breakdown,
                )
                for item in ranked_items[:3]
            ]
            enrichment_hours = round(sum(c.duration_hours for c in enrichment_courses), 1)
            enrichment_modules: list[str] = []
            for c in enrichment_courses:
                enrichment_modules.extend(c.modules)
            total_hours = enrichment_hours
            learning_paths.append(
                CompetencyLearningPath(
                    competency="Advanced Enrichment & Reinforcement",
                    priority=PriorityLevel.LOW,
                    estimated_learning_time_hours=enrichment_hours,
                    modules_summary=enrichment_modules,
                    resources=enrichment_courses,
                )
            )
            recommendation_note = (
                f"No positive competency deficiencies detected (0 remediation hours needed). "
                f"Selected top {len(enrichment_courses)} optional enrichment course(s) totaling {enrichment_hours} hours."
            )

        return LearningRecommendResponse(
            role=request.role,
            department=request.department,
            disclaimer="PROTOTYPE CATALOG: Curation contains demonstration iGOT and TPAC records for SIH26101 validation (API-ready adapter, not live iGOT sync).",
            recommendation_mode=recommendation_mode,
            recommendation_note=recommendation_note,
            total_recommended_hours=round(total_hours, 1),
            learning_paths=learning_paths,
            all_ranked_resources=ranked_items
        )
