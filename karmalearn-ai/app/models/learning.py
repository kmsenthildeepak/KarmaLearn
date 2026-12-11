"""Pydantic schemas for Learning Resources and Personalized Recommendations."""

from typing import Optional
from pydantic import BaseModel, Field
from app.models.competency import PriorityLevel


class LearningResource(BaseModel):
    """Unified representation of an iGOT Karmayogi or TPAC/NSSTA learning resource."""
    id: str = Field(..., description="Unique course identifier, e.g. IGOT-DV-001 or TPAC-STAT-014")
    source: str = Field(..., description="Origin portal: IGOT or TPAC")
    title: str = Field(..., description="Course or module title")
    description: str = Field(..., description="Brief course syllabus and objectives")
    competencies: list[str] = Field(..., description="Primary competencies addressed")
    subcompetencies: list[str] = Field(default_factory=list, description="Subtopics/skills taught")
    modules: list[str] = Field(default_factory=list, description="Key lesson chapters/modules")
    duration_hours: float = Field(..., gt=0, description="Estimated completion duration in hours")
    level: str = Field("Beginner", description="Course level: Beginner, Intermediate, Advanced")
    prerequisites: list[str] = Field(default_factory=list, description="IDs of prerequisite resources")
    role_tags: list[str] = Field(default_factory=list, description="Cadres for which course is recommended")
    department_tags: list[str] = Field(default_factory=list, description="Target government divisions")


class RankedResource(BaseModel):
    """A scored and explained learning resource recommendation."""
    id: str
    source: str
    title: str
    competencies: list[str]
    modules: list[str]
    duration_hours: float
    level: str
    recommendation_score: float = Field(..., description="Hybrid recommendation score (0-100)")
    matched_competency: str
    priority: PriorityLevel
    reason: str
    score_breakdown: dict[str, float]


class CompetencyLearningPath(BaseModel):
    """Personalized learning track for a specific prioritized competency gap."""
    competency: str
    priority: PriorityLevel
    estimated_learning_time_hours: float
    modules_summary: list[str]
    resources: list[RankedResource]


class LearningRecommendRequest(BaseModel):
    """Request payload for personalized learning path generation."""
    role: str = Field("Statistical Officer", description="Learner cadre/designation")
    department: str = Field("Official Statistics", description="Learner government department")
    gaps: dict[str, float] = Field(
        default_factory=lambda: {
            "Data Visualization": 35.0,
            "Python": 32.0,
            "Data Management": 10.0,
            "Statistical Analysis": 8.0,
            "Communication": -8.0
        },
        description="Calculated competency gaps (required - current)"
    )
    current_scores: Optional[dict[str, float]] = Field(None, description="Optional baseline competency levels")
    completed_resource_ids: list[str] = Field(default_factory=list, description="IDs of already finished courses")
    preferred_max_duration_hours: Optional[float] = Field(20.0, description="Target study budget in hours")


class LearningRecommendResponse(BaseModel):
    """Personalized learning path response containing prioritized tracks."""
    role: str
    department: str
    disclaimer: str
    recommendation_mode: str = Field(
        "REMEDIATION",
        description="REMEDIATION when positive competency gaps exist, ENRICHMENT when all evaluated competencies meet or exceed thresholds"
    )
    recommendation_note: Optional[str] = Field(
        None,
        description="Explicit explanation of path selection and hour calculation"
    )
    total_recommended_hours: float
    learning_paths: list[CompetencyLearningPath]
    all_ranked_resources: list[RankedResource]

