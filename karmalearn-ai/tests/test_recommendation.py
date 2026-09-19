"""Tests for Hybrid Learning Path Recommendations."""

import pytest
from app.models.competency import PriorityLevel
from app.models.learning import LearningRecommendRequest
from app.services.recommendation_service import RecommendationService


@pytest.fixture
def recommender():
    return RecommendationService()


def test_recommendation_ranking_and_priorities(recommender):
    """Verifies hybrid multi-factor recommendation ranks high priority gaps at the top."""
    req = LearningRecommendRequest(
        role="Statistical Officer",
        department="Official Statistics",
        gaps={
            "Data Visualization": 35.0,  # HIGH
            "Python": 32.0,              # HIGH
            "Data Management": 10.0,     # MEDIUM
            "Communication": -5.0        # No gap
        }
    )
    res = recommender.recommend(req)

    assert len(res.learning_paths) > 0
    # Top learning path must target one of the HIGH priority competencies
    top_path = res.learning_paths[0]
    assert top_path.priority == PriorityLevel.HIGH
    assert top_path.competency in ["Data Visualization", "Python"]

    # Verify both iGOT and TPAC sources are present in recommendations
    sources = {r.source for r in res.all_ranked_resources}
    assert "IGOT" in sources
    assert "TPAC" in sources


def test_completed_courses_are_penalized(recommender):
    """Verifies that completed courses receive history penalty in ranking."""
    # Run with IGOT-DV-001 completed
    req = LearningRecommendRequest(
        role="Statistical Officer",
        department="Official Statistics",
        gaps={"Data Visualization": 35.0},
        completed_resource_ids=["IGOT-DV-001"]
    )
    res = recommender.recommend(req)
    completed_rec = next(r for r in res.all_ranked_resources if r.id == "IGOT-DV-001")
    assert completed_rec.score_breakdown["learning_history"] == 0.0
