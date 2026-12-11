"""Tests for RAG Indexing, Grounded MCQ Generation, and Strict Question Validation."""

import re
import pytest
from app.models.document import DocumentChunk
from app.models.quiz import QuizMCQ
from app.services.rag_service import RAGService
from app.utils.validators import validate_quiz_mcq


@pytest.fixture
def sample_chunks():
    return [
        DocumentChunk(
            chunk_id="DOC-CH01",
            document_id="DOC-01",
            document_name="test.pdf",
            page_or_slide=1,
            text="Bar charts use categorical lengths along a common axis, providing superior visual comparison compared to pie charts.",
            topics=["Bar Charts"],
            char_count=120
        ),
        DocumentChunk(
            chunk_id="DOC-CH02",
            document_id="DOC-01",
            document_name="test.pdf",
            page_or_slide=2,
            text="Histograms display the underlying frequency distribution of a continuous variable by grouping values into adjacent bins.",
            topics=["Histograms"],
            char_count=125
        ),
    ]


def test_rag_indexing_and_retrieval(sample_chunks):
    """Verifies FAISS indexes chunks and retrieves relevant text by cosine similarity."""
    rag = RAGService()
    indexed_count = rag.index_chunks("DOC-01", sample_chunks)
    assert indexed_count == 2

    # Query about histograms
    results = rag.retrieve_relevant_chunks("DOC-01", "continuous variable distribution", top_k=1)
    assert len(results) == 1
    assert results[0].chunk_id == "DOC-CH02"
    assert "Histograms" in results[0].text


def test_mcq_validation_success(sample_chunks):
    """Verifies valid grounded MCQ passes all checks."""
    valid_mcq = QuizMCQ(
        question_id="Q-01",
        question="What is a histogram best used to display in statistics?",
        options=[
            "Category rankings",
            "The frequency distribution of a continuous variable",
            "Geographic boundaries",
            "Exact accounting ledger totals"
        ],
        correct_option=1,
        difficulty="easy",
        competency="Data Visualization",
        topic="Histograms",
        explanation="Histograms show continuous frequency distributions in adjacent bins.",
        source_chunk_ids=["DOC-CH02"],
        page_or_slide=2
    )

    available_chunk_ids = {c.chunk_id for c in sample_chunks}
    chunk_map = {c.chunk_id: c.text for c in sample_chunks}

    val = validate_quiz_mcq(
        valid_mcq,
        available_chunk_ids=available_chunk_ids,
        chunk_text_map=chunk_map
    )
    assert val.is_valid is True
    assert len(val.errors) == 0


def test_mcq_validation_fails_on_duplicate_options():
    """Verifies validator catches duplicate options."""
    invalid_mcq = QuizMCQ(
        question_id="Q-02",
        question="What does a bar chart show in official statistics?",
        options=["Categories", "Categories", "Trends", "Locations"],  # duplicate
        correct_option=0,
        difficulty="easy",
        competency="Data Visualization",
        topic="Bar Charts",
        explanation="Explanation text",
        source_chunk_ids=["DOC-CH01"],
        page_or_slide=1
    )
    val = validate_quiz_mcq(invalid_mcq)
    assert val.is_valid is False
    assert any("duplicate" in e.lower() for e in val.errors)


def test_faiss_disk_persistence_and_reload(sample_chunks):
    """Verifies FAISS index and chunk metadata are persisted to disk and reloaded by fresh RAG instances."""
    doc_id = "DOC-PERSIST-TEST"
    rag1 = RAGService()
    rag1.index_chunks(doc_id, sample_chunks)

    # Instantiate fresh RAG service with empty memory cache
    rag2 = RAGService()
    assert doc_id not in rag2.document_stores

    # Search should trigger auto-load from disk
    results = rag2.retrieve_relevant_chunks(doc_id, "continuous frequency distribution", top_k=1)
    assert len(results) == 1
    assert results[0].chunk_id == "DOC-CH02"
    assert doc_id in rag2.document_stores


def test_retrieval_with_similarity_scores(sample_chunks):
    """Verifies similarity search returns cosine similarity scores alongside chunks."""
    rag = RAGService()
    rag.index_chunks("DOC-SCORES", sample_chunks)

    scored = rag.retrieve_chunks_with_scores("DOC-SCORES", "categorical bar charts", top_k=2)
    assert len(scored) == 2
    top_chunk, top_score = scored[0]
    assert top_chunk.chunk_id == "DOC-CH01"
    assert isinstance(top_score, float)
    assert top_score > 0.0


def test_grounded_mcq_generation_with_provenance(sample_chunks):
    """Verifies generated quiz questions have full chunk provenance and source citations."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    rag = RAGService()
    rag.index_chunks("DOC-GROUNDED", sample_chunks)

    service = QuizService(rag=rag)
    req = QuizGenerateRequest(
        document_id="DOC-GROUNDED",
        topic="Bar Charts",
        competency="Data Visualization",
        difficulty="medium",
        question_count=2
    )
    quiz_res = service.generate_quiz(req)

    assert quiz_res.total_questions == 2
    assert len(quiz_res.questions) == 2
    for q in quiz_res.questions:
        assert len(q.options) == 4
        assert 0 <= q.correct_option <= 3
        assert len(q.source_chunk_ids) >= 1
        assert q.source_chunk_ids[0] in ("DOC-CH01", "DOC-CH02")
        assert q.page_or_slide in (1, 2)
        assert q.source_quote is not None
        assert len(q.source_quote) >= 10


def test_mcq_validation_rejects_invalid_source_chunk(sample_chunks):
    """Verifies MCQ citing non-existent chunk ID is rejected."""
    invalid_mcq = QuizMCQ(
        question_id="Q-BAD-CHUNK",
        question="What is a histogram best used to display?",
        options=["A", "B", "C", "D"],
        correct_option=0,
        difficulty="easy",
        competency="Data Visualization",
        topic="Histograms",
        explanation="Valid explanation text",
        source_chunk_ids=["DOC-NONEXISTENT-CHUNK"],
        page_or_slide=1
    )
    available_chunk_ids = {c.chunk_id for c in sample_chunks}
    val = validate_quiz_mcq(invalid_mcq, available_chunk_ids=available_chunk_ids)
    assert val.is_valid is False
    assert any("does not exist" in e for e in val.errors)


def test_mcq_validation_rejects_unsupported_grounding(sample_chunks):
    """Verifies MCQ whose answer has zero overlap with source text fails grounding check."""
    fabricated_mcq = QuizMCQ(
        question_id="Q-FABRICATED",
        question="Which extraterrestrial orbital satellite measures Martian soil moisture?",
        options=["Alpha Centauri Probe", "Mars Reconnaissance Orbiter 9000", "Voyager Gamma", "Perseverance Rover"],
        correct_option=1,
        difficulty="hard",
        competency="Data Visualization",
        topic="Histograms",
        explanation="Martian satellites use infrared telemetry.",
        source_chunk_ids=["DOC-CH02"],
        page_or_slide=2
    )
    chunk_map = {c.chunk_id: c.text for c in sample_chunks}
    val = validate_quiz_mcq(fabricated_mcq, available_chunk_ids={"DOC-CH02"}, chunk_text_map=chunk_map)
    assert val.is_valid is False
    assert any("overlap" in e.lower() or "grounded" in e.lower() for e in val.errors)


@pytest.fixture
def multi_chunks():
    """Provides 5 distinct chunks covering diverse topics in Data Visualization."""
    return [
        DocumentChunk(
            chunk_id="DOC-MC-CH01",
            document_id="DOC-MULTI",
            document_name="visualization_guide.pdf",
            page_or_slide=1,
            text="Bar charts use categorical lengths along a common axis, providing superior visual comparison compared to pie charts.",
            topics=["Bar Charts"],
            char_count=120
        ),
        DocumentChunk(
            chunk_id="DOC-MC-CH02",
            document_id="DOC-MULTI",
            document_name="visualization_guide.pdf",
            page_or_slide=1,
            text="Each bar starts at a common zero baseline to prevent misleading visual exaggeration of differences between groups.",
            topics=["Principles Of Data Visualization"],
            char_count=118
        ),
        DocumentChunk(
            chunk_id="DOC-MC-CH03",
            document_id="DOC-MULTI",
            document_name="visualization_guide.pdf",
            page_or_slide=2,
            text="Histograms display the underlying frequency distribution of a continuous variable by grouping values into adjacent bins.",
            topics=["Histograms"],
            char_count=125
        ),
        DocumentChunk(
            chunk_id="DOC-MC-CH04",
            document_id="DOC-MULTI",
            document_name="visualization_guide.pdf",
            page_or_slide=3,
            text="Scatter plots map bivariate observations on Cartesian coordinates to reveal correlation, trends, and clusters between two variables.",
            topics=["Scatter Plots"],
            char_count=140
        ),
        DocumentChunk(
            chunk_id="DOC-MC-CH05",
            document_id="DOC-MULTI",
            document_name="visualization_guide.pdf",
            page_or_slide=4,
            text="Three-dimensional perspectives introduce visual distortion where perspective angles misrepresent proportional data values.",
            topics=["Distortion"],
            char_count=128
        ),
    ]


def test_mcq_quality_four_options_and_single_correct_answer(multi_chunks):
    """TEST A & B: Verifies every question has exactly 4 distinct options and exactly 1 correct index (0-3)."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    rag = RAGService()
    rag.index_chunks("DOC-MULTI", multi_chunks)

    service = QuizService(rag=rag)
    req = QuizGenerateRequest(
        document_id="DOC-MULTI",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5
    )
    quiz_res = service.generate_quiz(req)

    assert quiz_res.total_questions == 5
    assert len(quiz_res.questions) == 5
    for q in quiz_res.questions:
        assert len(q.options) == 4
        assert len(set(opt.strip().lower() for opt in q.options)) == 4
        assert 0 <= q.correct_option <= 3
        assert isinstance(q.options[q.correct_option], str)
        assert len(q.options[q.correct_option].strip()) >= 5


def test_mcq_answer_position_variation(multi_chunks):
    """TEST C: Verifies correct answer positions vary across A/B/C/D and are not all hardcoded to Option B."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    rag = RAGService()
    rag.index_chunks("DOC-MULTI", multi_chunks)

    service = QuizService(rag=rag)
    req = QuizGenerateRequest(
        document_id="DOC-MULTI",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5
    )
    quiz_res = service.generate_quiz(req)

    positions = [q.correct_option for q in quiz_res.questions]
    # Assert not all positions are the same (not all Option B / 1)
    assert len(set(positions)) >= 3
    assert not all(p == 1 for p in positions)


def test_no_generic_distractor_templates(multi_chunks):
    """TEST D: Verifies distractors contain no legacy boilerplate like 'ad-hoc arbitrary estimation'."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    rag = RAGService()
    rag.index_chunks("DOC-MULTI", multi_chunks)

    service = QuizService(rag=rag)
    req = QuizGenerateRequest(
        document_id="DOC-MULTI",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5
    )
    quiz_res = service.generate_quiz(req)

    forbidden_phrases = [
        "ad-hoc arbitrary",
        "outdated legacy procedure",
        "complete exclusion of verification",
        "standardized controls"
    ]
    for q in quiz_res.questions:
        for opt in q.options:
            opt_lower = opt.lower()
            for fp in forbidden_phrases:
                assert fp not in opt_lower, f"Option '{opt}' contains forbidden boilerplate '{fp}'"


def test_natural_question_wording_no_chunk_ids(multi_chunks):
    """TEST F: Verifies natural question stems without raw chunk IDs or repetitive robotic phrases."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    rag = RAGService()
    rag.index_chunks("DOC-MULTI", multi_chunks)

    service = QuizService(rag=rag)
    req = QuizGenerateRequest(
        document_id="DOC-MULTI",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5
    )
    quiz_res = service.generate_quiz(req)

    for q in quiz_res.questions:
        q_lower = q.question.lower()
        assert "according to source chunk" not in q_lower
        assert "which statement accurately reflects official guidance regarding" not in q_lower
        assert not re.search(r"\bdoc-", q_lower)
        assert not re.search(r"\bch\d+", q_lower)
        # Source citation metadata should be populated
        assert len(q.source_chunk_ids) >= 1
        assert q.page_or_slide in (1, 2, 3, 4)
        assert q.source_quote and len(q.source_quote.strip()) >= 15


def test_quiz_evaluation_with_varied_answer_keys(multi_chunks):
    """TEST G: Verifies quiz evaluation accurately awards 100% when selecting the varied correct options."""
    from app.services.quiz_service import QuizService
    from app.services.scoring_service import ScoringService
    from app.models.quiz import QuizGenerateRequest, QuizEvaluateRequest

    rag = RAGService()
    rag.index_chunks("DOC-MULTI", multi_chunks)

    service = QuizService(rag=rag)
    req = QuizGenerateRequest(
        document_id="DOC-MULTI",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5
    )
    quiz_res = service.generate_quiz(req)

    # Build answers selecting the correct option for every question
    answers = {q.question_id: q.correct_option for q in quiz_res.questions}
    eval_req = QuizEvaluateRequest(
        quiz_id=quiz_res.quiz_id,
        learner_id="LEARNER-TEST",
        answers=answers
    )

    scoring_svc = ScoringService()
    eval_res = scoring_svc.evaluate_quiz(eval_req, cached_questions=quiz_res.questions)

    assert eval_res.accuracy_percent == 100.0
    assert eval_res.correct_count == 5
    assert eval_res.incorrect_count == 0
    assert eval_res.total_questions == 5


def test_validation_rejects_legacy_distractor_patterns():
    """Verifies validate_quiz_mcq rejects options with legacy boilerplate."""
    invalid_mcq = QuizMCQ(
        question_id="Q-LEGACY-DISTRACTOR",
        question="Which chart is best used to show continuous frequency distributions?",
        options=[
            "Ad-hoc arbitrary estimation without standardized controls",
            "Histograms displaying frequency distribution in adjacent bins",
            "Outdated legacy procedure that omits validation checks",
            "Complete exclusion of verification and national metadata standards"
        ],
        correct_option=1,
        difficulty="medium",
        competency="Data Visualization",
        topic="Histograms",
        explanation="Histograms show continuous frequency distributions in adjacent bins.",
        source_chunk_ids=["DOC-MC-CH03"],
        page_or_slide=2,
        source_quote="Histograms display the underlying frequency distribution of a continuous variable by grouping values into adjacent bins."
    )
    val = validate_quiz_mcq(invalid_mcq)
    assert val.is_valid is False
    assert any("generic legacy distractor" in e.lower() for e in val.errors)


def test_validation_rejects_raw_chunk_ids_in_question():
    """Verifies validate_quiz_mcq rejects questions exposing raw chunk IDs."""
    invalid_mcq = QuizMCQ(
        question_id="Q-RAW-CHUNK-ID",
        question="According to source chunk DOC-52438FF2-CH04, which statement accurately reflects official guidance regarding histograms?",
        options=[
            "Bar charts along categorical axes",
            "Continuous distribution in bins",
            "Scatter plots with coordinates",
            "Pie charts with percentages"
        ],
        correct_option=1,
        difficulty="medium",
        competency="Data Visualization",
        topic="Histograms",
        explanation="Histograms show continuous frequency distributions in adjacent bins.",
        source_chunk_ids=["DOC-MC-CH03"],
        page_or_slide=2,
        source_quote="Histograms display the underlying frequency distribution of a continuous variable by grouping values into adjacent bins."
    )
    val = validate_quiz_mcq(invalid_mcq)
    assert val.is_valid is False
    assert any("chunk id" in e.lower() or "legacy repetitive" in e.lower() for e in val.errors)


@pytest.fixture
def rich_diversity_chunks():
    """Provides 7 chunks covering 12+ distinct grounded concepts in Data Visualization."""
    return [
        DocumentChunk(
            chunk_id="DOC-DIV-CH01",
            document_id="DOC-DIV",
            document_name="visualization_guide.pdf",
            page_or_slide=1,
            text="Bar charts use categorical lengths along a common axis, providing superior visual comparison compared to pie charts. Horizontal or vertical bar charts are the optimal standard when comparing values across more than five discrete categories.",
            topics=["Bar Charts"],
            char_count=240
        ),
        DocumentChunk(
            chunk_id="DOC-DIV-CH02",
            document_id="DOC-DIV",
            document_name="visualization_guide.pdf",
            page_or_slide=1,
            text="Each bar starts at a common zero baseline to prevent misleading visual exaggeration of differences between groups. Truncating the vertical axis on a bar chart distorts the visual proportion of differences between categories.",
            topics=["Principles Of Data Visualization"],
            char_count=230
        ),
        DocumentChunk(
            chunk_id="DOC-DIV-CH03",
            document_id="DOC-DIV",
            document_name="visualization_guide.pdf",
            page_or_slide=2,
            text="Histograms display the underlying frequency distribution of a continuous variable by grouping values into adjacent bins. Equal bin widths across continuous frequency intervals are essential when defining histogram bins for official survey distributions.",
            topics=["Histograms"],
            char_count=245
        ),
        DocumentChunk(
            chunk_id="DOC-DIV-CH04",
            document_id="DOC-DIV",
            document_name="visualization_guide.pdf",
            page_or_slide=3,
            text="Scatter plots map bivariate observations on Cartesian coordinates to reveal correlation, trends, and clusters between two variables. Scatter plots reveal non-linear associations, cluster groupings, and anomalous outliers that summary statistics obscure.",
            topics=["Scatter Plots"],
            char_count=240
        ),
        DocumentChunk(
            chunk_id="DOC-DIV-CH05",
            document_id="DOC-DIV",
            document_name="visualization_guide.pdf",
            page_or_slide=4,
            text="Three-dimensional perspectives introduce visual distortion where perspective angles misrepresent proportional data values. Data visualization tools provide an accessible way to understand trends, outliers, and patterns in official data.",
            topics=["Distortion"],
            char_count=235
        ),
        DocumentChunk(
            chunk_id="DOC-DIV-CH06",
            document_id="DOC-DIV",
            document_name="visualization_guide.pdf",
            page_or_slide=5,
            text="Pie charts are acceptable only when displaying proportional component shares of a single categorical total summing to exactly 100 percent. Applying Gestalt principles of visual grouping improves statistical chart clarity and reduces cognitive load.",
            topics=["Pie Charts"],
            char_count=240
        ),
        DocumentChunk(
            chunk_id="DOC-DIV-CH07",
            document_id="DOC-DIV",
            document_name="visualization_guide.pdf",
            page_or_slide=6,
            text="Explicitly citing data sources, reference periods, and units of measurement is required to maintain publication integrity in official statistical visualizations.",
            topics=["Publication Integrity"],
            char_count=180
        ),
    ]


def test_quiz_regeneration_diversity_different_questions(rich_diversity_chunks):
    """Verifies that regenerating a quiz produces a genuinely different set of 5 questions."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest, QuizEvaluateRequest
    from app.services.scoring_service import ScoringService

    rag = RAGService()
    rag.index_chunks("DOC-DIV", rich_diversity_chunks)

    service = QuizService(rag=rag)

    # 1. Generate Quiz A
    req_a = QuizGenerateRequest(
        document_id="DOC-DIV",
        learner_id="LEARNER-TEST-DIV",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5
    )
    quiz_a = service.generate_quiz(req_a)
    assert len(quiz_a.questions) == 5
    q_texts_a = [q.question.strip() for q in quiz_a.questions]

    # 2. Generate Quiz B as regeneration
    req_b = QuizGenerateRequest(
        document_id="DOC-DIV",
        learner_id="LEARNER-TEST-DIV",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5,
        excluded_questions=q_texts_a
    )
    quiz_b = service.generate_quiz(req_b)
    assert len(quiz_b.questions) == 5
    q_texts_b = [q.question.strip() for q in quiz_b.questions]

    # 3. Assert zero overlap between Quiz A and Quiz B questions
    overlap = set(q_texts_a).intersection(set(q_texts_b))
    assert len(overlap) == 0, f"Found duplicate questions across regeneration: {overlap}"

    # 4. Assert Quiz IDs are different AND question content is different
    assert quiz_a.quiz_id != quiz_b.quiz_id

    # 5. Assert all structural and grounding requirements hold for Quiz B
    positions_b = []
    for q in quiz_b.questions:
        assert len(q.options) == 4
        assert len(set(opt.strip().lower() for opt in q.options)) == 4
        assert 0 <= q.correct_option <= 3
        positions_b.append(q.correct_option)
        assert len(q.source_chunk_ids) >= 1
        assert q.source_chunk_ids[0].startswith("DOC-DIV-CH")
        assert q.page_or_slide >= 1
        assert q.source_quote and len(q.source_quote.strip()) > 10

    # 6. Correct answer positions vary across A/B/C/D
    assert len(set(positions_b)) >= 3

    # 7. Evaluate Quiz B to ensure 100% accuracy when answering correctly
    scoring = ScoringService()
    eval_req_b = QuizEvaluateRequest(
        quiz_id=quiz_b.quiz_id,
        learner_id="LEARNER-TEST-DIV",
        answers={q.question_id: q.correct_option for q in quiz_b.questions}
    )
    eval_res_b = scoring.evaluate_quiz(eval_req_b, cached_questions=quiz_b.questions)
    assert eval_res_b.accuracy_percent == 100.0
    assert eval_res_b.correct_count == 5


def test_server_side_history_excludes_without_frontend_param(rich_diversity_chunks):
    """Verifies server-side tracking excludes previous questions even when excluded_questions is empty."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    rag = RAGService()
    rag.index_chunks("DOC-DIV", rich_diversity_chunks)

    service = QuizService(rag=rag)

    # First call - no excluded_questions
    req_1 = QuizGenerateRequest(
        document_id="DOC-DIV",
        learner_id="LEARNER-SERVER-TRACK",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5
    )
    res_1 = service.generate_quiz(req_1)
    q_1 = [q.question.strip() for q in res_1.questions]

    # Second call - no excluded_questions passed, service must use _served_history
    req_2 = QuizGenerateRequest(
        document_id="DOC-DIV",
        learner_id="LEARNER-SERVER-TRACK",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5
    )
    res_2 = service.generate_quiz(req_2)
    q_2 = [q.question.strip() for q in res_2.questions]

    overlap = set(q_1).intersection(set(q_2))
    assert len(overlap) == 0, f"Server tracking failed, duplicate questions: {overlap}"


def test_quiz_regeneration_pool_exhaustion(rich_diversity_chunks):
    """Verifies graceful handling when the candidate pool is exhausted."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    rag = RAGService()
    # Use only 2 chunks (approx 4 concepts total)
    rag.index_chunks("DOC-SMALL", rich_diversity_chunks[:2])

    service = QuizService(rag=rag)

    req_1 = QuizGenerateRequest(
        document_id="DOC-SMALL",
        learner_id="LEARNER-EXHAUST",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=4
    )
    res_1 = service.generate_quiz(req_1)
    assert len(res_1.questions) == 4

    # Second request with all 4 questions excluded
    req_2 = QuizGenerateRequest(
        document_id="DOC-SMALL",
        learner_id="LEARNER-EXHAUST",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=4,
        excluded_questions=[q.question.strip() for q in res_1.questions]
    )
    # Must succeed without error and without internal duplicates
    res_2 = service.generate_quiz(req_2)
    assert len(res_2.questions) == 4
    q_texts_2 = [q.question.strip().lower() for q in res_2.questions]
    assert len(set(q_texts_2)) == 4, "Internal duplicates found in recycled quiz"


def test_quiz_reset_history(rich_diversity_chunks):
    """Verifies reset_history clears previously served questions."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    rag = RAGService()
    rag.index_chunks("DOC-RESET", rich_diversity_chunks)

    service = QuizService(rag=rag)
    req = QuizGenerateRequest(
        document_id="DOC-RESET",
        learner_id="LEARNER-RESET",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5
    )
    res_1 = service.generate_quiz(req)
    assert len(service._served_history) > 0

    service.reset_history(document_id="DOC-RESET", learner_id="LEARNER-RESET")
    # After reset, session history is cleared
    key = "DOC-RESET:LEARNER-RESET:Data Visualization"
    assert key not in service._served_history


def test_mcq_distractor_semantic_relevance_per_concept(rich_diversity_chunks):
    """
    Verifies that distractors for generated MCQs are semantically relevant to the question topic
    and free from cross-concept contamination:
    - Pie-chart questions have NO histogram statements.
    - Zero-baseline questions have NO histogram statements.
    - 3D-chart questions have NO histogram or bar-superiority statements.
    - Gestalt questions have NO histogram statements.
    - Histogram questions have NO pie-chart or 3D-distortion statements.
    - All questions have 4 options, 1 correct answer, varied positions, and valid citations.
    """
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest
    from app.utils.validators import is_cross_concept_distractor

    rag = RAGService()
    rag.index_chunks("DOC-SEM", rich_diversity_chunks)

    service = QuizService(rag=rag)

    # Generate quiz with 5 questions
    req_1 = QuizGenerateRequest(
        document_id="DOC-SEM",
        learner_id="LEARNER-SEM",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5
    )
    quiz_1 = service.generate_quiz(req_1)
    assert len(quiz_1.questions) == 5

    # Regenerate quiz to get second set of 5 questions
    req_2 = QuizGenerateRequest(
        document_id="DOC-SEM",
        learner_id="LEARNER-SEM",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5,
        excluded_questions=[q.question.strip() for q in quiz_1.questions]
    )
    quiz_2 = service.generate_quiz(req_2)
    assert len(quiz_2.questions) == 5

    all_questions = quiz_1.questions + quiz_2.questions

    for q in all_questions:
        assert len(q.options) == 4, f"Question '{q.question}' does not have 4 options"
        assert len(set(opt.strip().lower() for opt in q.options)) == 4, f"Question '{q.question}' has duplicate options"
        assert 0 <= q.correct_option <= 3

        distractors = [opt for i, opt in enumerate(q.options) if i != q.correct_option]
        assert len(distractors) == 3

        q_lower = q.question.lower()

        # Check semantic distractor rules per concept:
        for d in distractors:
            # Check using the validator
            assert not is_cross_concept_distractor(q.question, d, q.topic or ""), (
                f"Question '{q.question}' contains cross-concept distractor: '{d}'"
            )

            d_lower = d.lower()
            if "pie chart" in q_lower or "pie" in q_lower:
                assert "continuous variable" not in d_lower
                assert "adjacent bins" not in d_lower
                assert "frequency distribution" not in d_lower

            if "zero baseline" in q_lower:
                assert "adjacent bins" not in d_lower
                assert "relative angles and slice area" not in d_lower

            if "three-dimensional" in q_lower or "3d" in q_lower:
                assert "adjacent bins" not in d_lower
                assert "continuous variable" not in d_lower

            if "histogram" in q_lower:
                assert "relative angles and slice area" not in d_lower
                assert "perspective angles introduce visual distortion" not in d_lower

            if "gestalt" in q_lower:
                assert "adjacent bins" not in d_lower
                assert "continuous variable" not in d_lower


def test_is_cross_concept_distractor_direct():
    """Unit tests for the is_cross_concept_distractor validator function."""
    from app.utils.validators import is_cross_concept_distractor

    # Histogram distractor in pie chart question -> should be detected as cross-concept
    assert is_cross_concept_distractor(
        "Why are pie charts generally discouraged when presenting more than five categories?",
        "The frequency distribution of a continuous variable grouped into adjacent bins",
        "Pie Charts"
    ) is True

    # Histogram distractor in zero baseline question -> should be detected as cross-concept
    assert is_cross_concept_distractor(
        "Why should bars in a chart start from a common zero baseline?",
        "Histograms have continuous adjacent bins with no gaps between them",
        "Principles Of Data Visualization"
    ) is True

    # 3D distortion distractor in histogram question -> should be detected as cross-concept
    assert is_cross_concept_distractor(
        "Which type of data is a histogram best suited to display?",
        "Perspective angles introduce visual distortion that misrepresents proportional data values",
        "Histograms"
    ) is True

    # Relevant distractor in pie chart question -> should NOT be flagged as cross-concept
    assert is_cross_concept_distractor(
        "Why are pie charts generally discouraged when presenting more than five categories?",
        "Pie charts cannot be exported into standard vector graphic formats",
        "Pie Charts"
    ) is False

    # Relevant distractor in histogram question -> should NOT be flagged as cross-concept
    assert is_cross_concept_distractor(
        "Which type of data is a histogram best suited to display?",
        "Discrete hierarchical organizational structures across administrative units",
        "Histograms"
    ) is False


def test_step7_quiz_evaluation_one_of_five_accuracy_and_breakdown():
    """Verifies that 1/5 correct answers produces exactly 20.0% accuracy and truthful per-question breakdown."""
    from app.services.orchestrator import orchestrator
    from app.models.quiz import QuizEvaluateRequest, QuizMCQ

    questions = [
        QuizMCQ(
            question_id="Q-01",
            question="What is a scatter plot primarily used for?",
            options=["Categorical totals", "Bivariate correlation between continuous variables", "Geographic maps", "Proportions"],
            correct_option=1,
            difficulty="medium",
            competency="Data Visualization",
            topic="Scatter Plots",
            explanation="Scatter plots plot paired numeric coordinates to identify bivariate correlation.",
            source_chunk_ids=["DOC1-CH01"],
            page_or_slide=1
        ),
        QuizMCQ(
            question_id="Q-02",
            question="What is a bar chart best suited for?",
            options=["Proportions summing to 100%", "Comparing discrete categorical totals", "Continuous frequency", "Network flow"],
            correct_option=1,
            difficulty="medium",
            competency="Data Visualization",
            topic="Bar Charts",
            explanation="Bar charts compare discrete categories along an aligned axis.",
            source_chunk_ids=["DOC1-CH02"],
            page_or_slide=2
        ),
        QuizMCQ(
            question_id="Q-03",
            question="Why are pie charts discouraged with more than five categories?",
            options=["Angles are harder to compare accurately than lengths", "Colors cannot be rendered", "They require 3D perspective", "Print margins"],
            correct_option=0,
            difficulty="medium",
            competency="Data Visualization",
            topic="Pie Charts",
            explanation="Human visual perception judges linear distance more accurately than angular slice area.",
            source_chunk_ids=["DOC1-CH03"],
            page_or_slide=3
        ),
        QuizMCQ(
            question_id="Q-04",
            question="Why must bar charts start at a common zero baseline?",
            options=["Prevent artificial exaggeration of differences", "Allow negative values", "Save ink", "Required by printers"],
            correct_option=0,
            difficulty="medium",
            competency="Data Visualization",
            topic="Principles Of Data Visualization",
            explanation="Truncating the baseline visually exaggerates small differences between bars.",
            source_chunk_ids=["DOC1-CH04"],
            page_or_slide=4
        ),
        QuizMCQ(
            question_id="Q-05",
            question="What is a histogram best used to show?",
            options=["Discrete hierarchies", "Administrative units", "Frequency distribution of a continuous variable", "Ledger balances"],
            correct_option=2,
            difficulty="medium",
            competency="Data Visualization",
            topic="Histograms",
            explanation="Histograms divide continuous numeric data into adjacent bins.",
            source_chunk_ids=["DOC1-CH05"],
            page_or_slide=5
        ),
    ]

    # Learner gets only Q-01 correct (option 1), misses Q-02 through Q-05 (chooses wrong option 0 for all)
    answers = {
        "Q-01": 1,  # Correct
        "Q-02": 0,  # Incorrect (correct is 1)
        "Q-03": 2,  # Incorrect (correct is 0)
        "Q-04": 3,  # Incorrect (correct is 0)
        "Q-05": 0,  # Incorrect (correct is 2)
    }

    request = QuizEvaluateRequest(
        quiz_id="QUIZ-AUDIT-001",
        answers=answers,
        questions=questions,
        learner_id="LEARNER-ARUN-001",
        previous_score=45.0
    )

    eval_result = orchestrator.evaluate_quiz(request, cached_questions=questions)

    # 1. Exact mathematical scoring
    assert eval_result.total_questions == 5
    assert eval_result.score == 1.0
    assert eval_result.accuracy_percent == 20.0
    assert eval_result.correct_count == 1
    assert eval_result.incorrect_count == 4

    # 2. Per-question correctness
    breakdown_map = {q.question_id: q for q in eval_result.question_breakdown}
    assert breakdown_map["Q-01"].is_correct is True
    assert breakdown_map["Q-02"].is_correct is False
    assert breakdown_map["Q-03"].is_correct is False
    assert breakdown_map["Q-04"].is_correct is False
    assert breakdown_map["Q-05"].is_correct is False

    # 3. Truthful pedagogical feedback:
    # Must NOT claim "strong understanding" or mastery of missed histogram/bar chart concepts
    summary_lower = eval_result.feedback.summary.lower()
    assert "strong understanding" not in summary_lower
    assert "20%" in eval_result.feedback.summary or "1/5" in eval_result.feedback.summary

    # Strengths should NOT claim histogram mastery when histogram was answered incorrectly!
    for st in eval_result.feedback.strengths:
        assert "histogram distributions" not in st.lower(), f"False strength found: {st}"

    # Weaknesses must cite missed concepts
    assert len(eval_result.feedback.weaknesses) > 0

    # 4. Competency update deterministic formula:
    # previous=45.0, headroom=55.0, potential=22.0, gain=round(0.20 * 1.0 * 1.0 * 1.0 * 22.0, 1) = 4.4
    assert eval_result.competency_update is not None
    assert eval_result.competency_update.previous_score == 45.0
    assert eval_result.competency_update.learning_gain == 4.4
    assert eval_result.competency_update.new_score == 49.4


def test_arbitrary_uploaded_document_mcq_generation():
    """Verifies that an arbitrary uploaded document generates 5 valid MCQs based strictly on its chunks."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    arb_chunks = [
        DocumentChunk(
            chunk_id=f"DOC-UPLOAD-01-CH{i:02d}",
            document_id="DOC-UPLOAD-01",
            document_name="Advanced_Visual_Analytics.pdf",
            page_or_slide=i,
            text=text,
            topics=[topic],
            char_count=len(text)
        )
        for i, (topic, text) in enumerate([
            ("Temporal Analytics", "Temporal: Data for temporal visualization represents sequential events along a chronological timeline."),
            ("Hierarchical Layouts", "Treemaps: Treemaps display hierarchical data using nested rectangles sized by quantitative values."),
            ("Network Graphs", "Network diagrams: Graph networks visualize relational connections between interacting entity nodes."),
            ("Multidimensional Plots", "Parallel coordinates: Multidimensional plots map high-dimensional observations across parallel axes."),
            ("Geospatial Mapping", "Choropleths: Choropleth maps represent geographic statistical aggregates through regional color shading."),
            ("Heatmaps", "Heatmaps display magnitude of two-dimensional phenomena through chromatic color gradients."),
            ("Streamgraphs", "Streamgraphs represent categorical variation over continuous time around a central baseline.")
        ], start=1)
    ]

    rag = RAGService()
    rag.index_chunks("DOC-UPLOAD-01", arb_chunks)
    svc = QuizService(rag=rag)

    req = QuizGenerateRequest(
        document_id="DOC-UPLOAD-01",
        learner_id="TEST-LEARNER-ARB",
        topic="Temporal Analytics",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5
    )
    quiz_res = svc.generate_quiz(req)

    assert quiz_res.total_questions == 5
    assert len(quiz_res.questions) == 5

    available_cids = {c.chunk_id for c in arb_chunks}
    chunk_map = {c.chunk_id: c.text for c in arb_chunks}
    positions = set()

    for q in quiz_res.questions:
        # Exactly 4 options
        assert len(q.options) == 4
        # Exactly 1 correct option (0..3)
        assert 0 <= q.correct_option <= 3
        positions.add(q.correct_option)
        # Provenance must strictly cite DOC-UPLOAD-01
        assert len(q.source_chunk_ids) >= 1
        for cid in q.source_chunk_ids:
            assert cid.startswith("DOC-UPLOAD-01"), f"Foreign citation detected: {cid}"
            assert cid in available_cids
        assert q.page_or_slide >= 1
        assert len(q.source_quote) >= 10
        # Strict validation
        val = validate_quiz_mcq(q, available_chunk_ids=available_cids, chunk_text_map=chunk_map)
        assert val.is_valid is True, f"Validation failed: {val.errors}"

    # Verify varied answer positions
    assert len(positions) >= 2, "Answer positions must not be uniform!"


def test_uploaded_document_regeneration_diversity():
    """Verifies that regenerating a quiz on an uploaded document produces distinct questions."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    arb_chunks = [
        DocumentChunk(
            chunk_id=f"DOC-DIVERSITY-CH{i:02d}",
            document_id="DOC-DIVERSITY-01",
            document_name="Data_Viz_Syllabus.pdf",
            page_or_slide=i,
            text=text,
            topics=["Visualization Topics"],
            char_count=len(text)
        )
        for i, text in enumerate([
            "Scatter Plots: Scatter plots use dots to represent bivariate coordinate data points.",
            "Timelines: Timelines display scheduled project milestones sequentially along a calendar axis.",
            "Gantt Charts: Gantt charts represent project task intervals with horizontal duration spans.",
            "Radar Charts: Radar charts display multivariate metrics radiating outward from a central point.",
            "Word Clouds: Word clouds represent term frequency through relative typographical font sizes.",
            "Box Plots: Box plots summarize numerical distributions using medians and interquartile ranges.",
            "Sankey Diagrams: Sankey diagrams visualize volumetric flow quantities between operational processes."
        ], start=1)
    ]

    rag = RAGService()
    rag.index_chunks("DOC-DIVERSITY-01", arb_chunks)
    svc = QuizService(rag=rag)

    req1 = QuizGenerateRequest(
        document_id="DOC-DIVERSITY-01",
        learner_id="LEARNER-DIV-01",
        topic="Visualization Topics",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5
    )
    quiz1 = svc.generate_quiz(req1)
    assert quiz1.total_questions == 5

    req2 = QuizGenerateRequest(
        document_id="DOC-DIVERSITY-01",
        learner_id="LEARNER-DIV-01",
        topic="Visualization Topics",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5,
        excluded_questions=[q.question for q in quiz1.questions]
    )
    quiz2 = svc.generate_quiz(req2)
    assert quiz2.total_questions == 5

    q1_texts = {q.question.strip().lower() for q in quiz1.questions}
    q2_texts = {q.question.strip().lower() for q in quiz2.questions}
    overlap = q1_texts.intersection(q2_texts)
    assert len(overlap) < 5, f"Regeneration produced identical questions: {overlap}"


def test_empty_document_raises_meaningful_error():
    """Verifies that requesting a quiz for an empty document raises ValueError with a descriptive message."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    rag = RAGService()
    rag.index_chunks("DOC-EMPTY-01", [])
    svc = QuizService(rag=rag)

    req = QuizGenerateRequest(
        document_id="DOC-EMPTY-01",
        learner_id="LEARNER-EMPTY-01",
        topic="Unknown",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5
    )
    with pytest.raises(ValueError) as exc_info:
        svc.generate_quiz(req)

    assert "No indexed content available" in str(exc_info.value) or "Insufficient grounded material" in str(exc_info.value)


def test_validator_rejects_course_codes_and_phrase_fragments():
    """Verifies that validate_quiz_mcq rejects course codes (e.g. U21Cs303) and low-quality phrase fragments."""
    # Question with course code in stem
    mcq_course_stem = QuizMCQ(
        question_id="Q-COURSE-01",
        question="Which statement accurately describes data visualization in U21Cs303?",
        options=[
            "Data represented must be linear and one-dimensional",
            "Comparing categorical lengths along an aligned axis",
            "Grouping continuous observations into adjacent frequency intervals",
            "Plotting bivariate coordinate observations"
        ],
        correct_option=1,
        difficulty="medium",
        competency="Data Visualization",
        topic="Data Visualization",
        explanation="Valid explanation text.",
        source_chunk_ids=["DOC1-CH01"],
        page_or_slide=1
    )
    val = validate_quiz_mcq(mcq_course_stem)
    assert not val.is_valid
    assert any("course code" in e.lower() for e in val.errors)

    # Question with phrase fragment in stem
    mcq_frag_stem = QuizMCQ(
        question_id="Q-FRAG-01",
        question="Which statement accurately describes make easier in data visualization?",
        options=[
            "To make easier to understand and remember",
            "Comparing categorical lengths along an aligned axis",
            "Grouping continuous observations into adjacent frequency intervals",
            "Plotting bivariate coordinate observations"
        ],
        correct_option=0,
        difficulty="medium",
        competency="Data Visualization",
        topic="Data Visualization",
        explanation="Valid explanation text.",
        source_chunk_ids=["DOC1-CH01"],
        page_or_slide=1
    )
    val = validate_quiz_mcq(mcq_frag_stem)
    assert not val.is_valid
    assert any("phrase fragment" in e.lower() for e in val.errors)

    # Option with course code
    mcq_course_opt = QuizMCQ(
        question_id="Q-COURSE-OPT-01",
        question="What is the primary objective of data visualization?",
        options=[
            "Official curriculum requirements specified in U21CS303 guidelines",
            "Comparing categorical lengths along an aligned axis",
            "Grouping continuous observations into adjacent frequency intervals",
            "Plotting bivariate coordinate observations"
        ],
        correct_option=1,
        difficulty="medium",
        competency="Data Visualization",
        topic="Data Visualization",
        explanation="Valid explanation text.",
        source_chunk_ids=["DOC1-CH01"],
        page_or_slide=1
    )
    val = validate_quiz_mcq(mcq_course_opt)
    assert not val.is_valid
    assert any("course code" in e.lower() for e in val.errors)

    # Option with phrase fragment
    mcq_frag_opt = QuizMCQ(
        question_id="Q-FRAG-OPT-01",
        question="What is the primary objective of data visualization?",
        options=[
            "To make easier to understand and remember",
            "Comparing categorical lengths along an aligned axis",
            "Grouping continuous observations into adjacent frequency intervals",
            "Plotting bivariate coordinate observations"
        ],
        correct_option=1,
        difficulty="medium",
        competency="Data Visualization",
        topic="Data Visualization",
        explanation="Valid explanation text.",
        source_chunk_ids=["DOC1-CH01"],
        page_or_slide=1
    )
    val = validate_quiz_mcq(mcq_frag_opt)
    assert not val.is_valid
    assert any("phrase fragment" in e.lower() for e in val.errors)


def test_validator_rejects_truncated_character_slice_source_quote():
    """Verifies that an MCQ with a truncated character-slice source quote is rejected."""
    mcq = QuizMCQ(
        question_id="Q-SLICE-01",
        question="What is the primary benefit of data visualization tools?",
        options=[
            "An accessible way to see and understand patterns in data",
            "Replacing empirical registries with synthetic microdata",
            "Converting continuous variables into non-standard codes",
            "Eliminating the need to document sampling weights"
        ],
        correct_option=0,
        difficulty="medium",
        competency="Data Visualization",
        topic="Data Visualization",
        explanation="Explanation text.",
        source_chunk_ids=["DOC-SLICE-01"],
        page_or_slide=1,
        # Truncated character slice ending with dangling preposition
        source_quote="Data visualization tools provide an accessible way to understand patterns in"
    )
    val = validate_quiz_mcq(mcq, available_chunk_ids={"DOC-SLICE-01"}, chunk_text_map={"DOC-SLICE-01": "Data visualization tools provide an accessible way to understand patterns in data."})
    assert not val.is_valid
    assert any("truncated" in e.lower() or "dangling" in e.lower() for e in val.errors)


def test_validator_rejects_exact_proposition_mismatch():
    """Verifies that an MCQ whose answer comes from proposition A but source quote from proposition B is rejected."""
    chunk_text = (
        "Tree maps: Hierarchical data is visualized as nested rectangular areas. "
        "Inferential visualization: Here, the focus is on drawing conclusions from the data based on statistical inference."
    )
    # Answer is about inferential visualization, but quote is tree maps
    mcq = QuizMCQ(
        question_id="Q-MISMATCH-01",
        question="What is the primary analytical focus of inferential visualization?",
        options=[
            "Drawing conclusions from the data based on statistical inference",
            "Displaying cell values using a gradient color scale",
            "Illustrating sequential task durations and timelines",
            "Mapping geographic movement between coordinates"
        ],
        correct_option=0,
        difficulty="medium",
        competency="Data Visualization",
        topic="Inferential Visualization",
        explanation="Explanation text.",
        source_chunk_ids=["DOC-MISMATCH-01"],
        page_or_slide=1,
        source_quote="Tree maps: Hierarchical data is visualized as nested rectangular areas."
    )
    val = validate_quiz_mcq(mcq, available_chunk_ids={"DOC-MISMATCH-01"}, chunk_text_map={"DOC-MISMATCH-01": chunk_text})
    assert not val.is_valid
    assert any("not directly supported" in e.lower() for e in val.errors)


def test_validator_rejects_heading_only_concepts():
    """Verifies that structural heading fragments like 'overarching aim', 'labels and percentages', and 'avoid misrepresentation' are rejected."""
    from app.utils.validators import is_structural_heading_or_fragment

    for heading in ["overarching aim", "labels and percentages", "avoid misrepresentation"]:
        is_frag, reason = is_structural_heading_or_fragment(heading)
        assert is_frag is True, f"Failed to reject heading: {heading}"

    mcq = QuizMCQ(
        question_id="Q-HEAD-01",
        question="Which statement accurately describes overarching aim in visualization?",
        options=[
            "The fundamental purpose of graphical representation",
            "Displaying cell values using a gradient color scale",
            "Illustrating sequential task durations and timelines",
            "Mapping geographic movement between coordinates"
        ],
        correct_option=0,
        difficulty="medium",
        competency="Data Visualization",
        topic="Overarching Aim",
        explanation="Explanation text.",
        source_chunk_ids=["DOC-HEAD-01"],
        page_or_slide=1,
        source_quote="The overarching aim is to make complex data readily interpretable."
    )
    val = validate_quiz_mcq(mcq)
    assert not val.is_valid
    assert any("structural heading" in e.lower() or "meta-phrase" in e.lower() or "abstract rhetorical" in e.lower() for e in val.errors)


def test_same_proposition_deduplication_different_wording():
    """Verifies that two questions asking about the same underlying proposition with different wording are deduplicated."""
    from app.services.llm_service import MockLLMProvider

    prompt = (
        "Generate exactly 5 Multiple Choice Questions for competency 'Python Programming' and topic 'Exception Handling'.\n"
        "EXCLUDED PREVIOUS QUESTIONS: []\n"
        "[Chunk ID: DOC-PY-CH01 | Page/Slide: 28 | Topic: Exception Handling]\n"
        "Raising an Exception\n"
        "Raise is used to trigger an exception manually in Python code.\n"
        "---"
    )
    mock = MockLLMProvider()
    res = mock._mock_grounded_mcqs(prompt)
    questions = res.get("questions", [])
    concepts = [q.get("concept", "").lower() for q in questions if q.get("concept")]
    assert len(concepts) == len(set(concepts))
    assert not any("raising an exception raise" in c for c in concepts)


def test_valid_complete_proposition_accepted():
    """Verifies that an MCQ constructed from a complete proposition with matching quote and answer is accepted."""
    chunk_text = "Scatter plots map bivariate observations on Cartesian coordinates to reveal correlation, trends, and clusters between two variables."
    mcq = QuizMCQ(
        question_id="Q-VALID-01",
        question="What primary statistical relationship is displayed using a scatter plot?",
        options=[
            "Hierarchical institutional reporting workflows and operational dependencies",
            "Bivariate observations revealing correlation, trends, and clusters between two variables",
            "Frequency counts of a single nominal categorical factor across administrative districts",
            "Proportional percentage shares summing strictly to 100 percent of a whole"
        ],
        correct_option=1,
        difficulty="medium",
        competency="Data Visualization",
        topic="Scatter Plots",
        explanation="Scatter plots map observations on Cartesian coordinates to reveal bivariate correlation, trends, and clusters.",
        source_chunk_ids=["DOC-SCAT-01"],
        page_or_slide=3,
        source_quote=chunk_text
    )
    val = validate_quiz_mcq(mcq, available_chunk_ids={"DOC-SCAT-01"}, chunk_text_map={"DOC-SCAT-01": chunk_text})
    assert val.is_valid is True
    assert len(val.errors) == 0


def test_insufficient_propositions_raises_meaningful_error():
    """Verifies that an arbitrary document with insufficient usable propositions raises a meaningful ValueError."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    sparse_chunk = [
        DocumentChunk(
            chunk_id="DOC-SPARSE-CH01",
            document_id="DOC-SPARSE",
            document_name="sparse.pdf",
            page_or_slide=1,
            text="Bar charts display categorical comparisons.",
            topics=["General"],
            char_count=44
        )
    ]
    rag = RAGService()
    rag.index_chunks("DOC-SPARSE", sparse_chunk)
    svc = QuizService(rag=rag)

    req = QuizGenerateRequest(
        document_id="DOC-SPARSE",
        learner_id="LEARNER-SPARSE",
        topic="General",
        competency="General",
        difficulty="medium",
        question_count=5
    )
    with pytest.raises(ValueError) as exc_info:
        svc.generate_quiz(req)
    assert "Insufficient grounded material" in str(exc_info.value)


def test_candidate_selection_filters_ungrounded_and_selects_valid():
    """
    Verifies that when a document contains a mix of propositions,
    candidates with ungrounded answers or truncated quotes are filtered out
    and valid grounded candidates are selected up to the requested question count.
    """
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    chunks = [
        DocumentChunk(
            chunk_id="DOC-MIX-CH01",
            document_id="DOC-MIX",
            document_name="mix.pdf",
            page_or_slide=1,
            text=(
                "Tableau is a data visualization tool to create graphs, charts, maps, and many other graphics. "
                "Data visualization is good if it has a clear meaning, purpose, and is very easy to interpret, without requiring context. "
                "A histogram is best used to show the distribution, spread, central tendency, and skewness of continuous numeric data. "
                "Bar Charts use categorical lengths along a common axis, providing superior visual comparison. "
                "Hierarchical data is visualized as nested rectangles in tree maps. "
                "Pictogram Chart is a graphical representation method that uses icons or symbols to convey quantitative information."
            ),
            topics=["Data Visualization"],
            char_count=650
        )
    ]
    rag = RAGService()
    rag.index_chunks("DOC-MIX", chunks)
    svc = QuizService(rag=rag)

    req = QuizGenerateRequest(
        document_id="DOC-MIX",
        learner_id="LEARNER-MIX-01",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5
    )
    quiz_res = svc.generate_quiz(req)
    assert len(quiz_res.questions) == 5
    for q in quiz_res.questions:
        assert len(q.options) == 4
        assert 0 <= q.correct_option <= 3
        assert q.source_quote and len(q.source_quote) > 10


def test_clear_titles_extra_claim_rejected_by_strict_grounding():
    """Answer containing unsupported extra phrase ('clear titles') must fail strict grounding."""
    chunk_text = (
        "Visualizations must maintain honest scales with zero baselines, explicit units of measure, "
        "and verified source citations to prevent misleading interpretation."
    )
    mcq = QuizMCQ(
        question_id="Q-STRICT-01",
        question="What elements must visualizations maintain to prevent misleading interpretation?",
        options=[
            "Honest zero baselines, explicit units of measure, source citations, and clear titles",
            "Animated transitions and gradients",
            "3D perspective depth effects",
            "Decorative background imagery",
        ],
        correct_option=0,
        competency="Data Visualization",
        topic="Visual Integrity",
        difficulty="medium",
        explanation="Supported by visual integrity rules.",
        source_chunk_ids=["DOC-INT-01"],
        page_or_slide=4,
        source_quote=chunk_text,
    )
    val = validate_quiz_mcq(
        mcq,
        available_chunk_ids={"DOC-INT-01"},
        chunk_text_map={"DOC-INT-01": chunk_text},
    )
    assert val.is_valid is False
    assert any("unsupported" in e.lower() or "grounding" in e.lower() for e in val.errors)


def test_missing_or_mismatched_source_provenance_rejected():
    """Missing chunk IDs, invalid page_or_slide, or wrong page mapping must fail validation."""
    chunk_text = "Scatter plots use dots to represent bivariate coordinate data points."
    with pytest.raises(Exception):
        QuizMCQ(
            question_id="Q-PROV-00",
            question="What is a key characteristic of scatter plots?",
            options=[
                "Scatter plots use dots to represent bivariate coordinate data points",
                "Histograms group continuous values into bins",
                "Pie charts show angular slices",
                "Line charts track sequential progression",
            ],
            correct_option=0,
            competency="Data Visualization",
            topic="Scatter Plots",
            difficulty="easy",
            explanation="Supported by text.",
            source_chunk_ids=["DOC-SC-01"],
            page_or_slide=None,
            source_quote=chunk_text,
        )

    mcq_zero_page = QuizMCQ(
        question_id="Q-PROV-01",
        question="What is a key characteristic of scatter plots?",
        options=[
            "Scatter plots use dots to represent bivariate coordinate data points",
            "Histograms group continuous values into bins",
            "Pie charts show angular slices",
            "Line charts track sequential progression",
        ],
        correct_option=0,
        competency="Data Visualization",
        topic="Scatter Plots",
        difficulty="easy",
        explanation="Supported by text.",
        source_chunk_ids=["DOC-SC-01"],
        page_or_slide=0,
        source_quote=chunk_text,
    )
    val1 = validate_quiz_mcq(
        mcq_zero_page,
        available_chunk_ids={"DOC-SC-01"},
        chunk_text_map={"DOC-SC-01": chunk_text},
    )
    assert val1.is_valid is False

    mcq_wrong_page = mcq_zero_page.model_copy(update={"page_or_slide": 99})
    val2 = validate_quiz_mcq(
        mcq_wrong_page,
        available_chunk_ids={"DOC-SC-01"},
        chunk_text_map={"DOC-SC-01": chunk_text},
        chunk_page_map={"DOC-SC-01": 3},
    )
    assert val2.is_valid is False
    assert any("page" in e.lower() or "slide" in e.lower() for e in val2.errors)


def test_quiz_service_rejects_inconsistent_topic_and_competency():
    """Requesting Data Visualization quiz on an Application Layer document fails safely."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    rag = RAGService()
    chunks = [
        DocumentChunk(
            chunk_id="DOC-NET-CH01",
            document_id="DOC-NET-01",
            document_name="UnitV_Application_Layer.docx",
            page_or_slide=1,
            text="Sockets = IP address + port number, uniquely identifying an application process.",
            topics=["Application Layer Protocols"],
            char_count=85,
        )
    ]
    rag.index_chunks("DOC-NET-01", chunks)
    rag.store_document_metadata(
        "DOC-NET-01",
        {
            "topics_detected": ["Application Layer Protocols"],
            "extracted_competencies": ["Computer Networks"],
            "document_name": "UnitV_Application_Layer.docx",
        },
    )
    svc = QuizService(rag=rag)

    req_mismatch = QuizGenerateRequest(
        document_id="DOC-NET-01",
        learner_id="LEARNER-NET-01",
        topic="Data Visualization",
        competency="Data Visualization",
        difficulty="medium",
        question_count=5,
    )
    with pytest.raises(ValueError) as exc_info:
        svc.generate_quiz(req_mismatch)
    assert "Computer Networks" in str(exc_info.value) or "does not match" in str(exc_info.value).lower()


def test_generic_docx_propositions_extracted_for_networking_doc():
    """Generic extractors extract clean grounded MCQs from non-DataViz technical DOCX prose."""
    from app.services.quiz_service import QuizService
    from app.models.quiz import QuizGenerateRequest

    rag = RAGService()
    chunks = [
        DocumentChunk(
            chunk_id="DOC-APP-CH01",
            document_id="DOC-APP-01",
            document_name="UnitV_Application_Layer.docx",
            page_or_slide=1,
            text=(
                "Sockets = IP address + port number, uniquely identifying an application process on a host. "
                "SMTP (port 25) is a reliable mail transfer protocol used to push email messages between mail servers. "
                "DNS: Translates human-readable domain names into routable IP addresses across the Internet. "
                "Every web resource has a unique URI identifier that standardizes uniform addressing. "
                "Telnet is a bidirectional interactive terminal protocol used for remote virtual terminal sessions. "
                "HTTP defines stateless request and response methods for transferring hypermedia web documents."
            ),
            topics=["Application Layer Protocols"],
            char_count=600,
        )
    ]
    rag.index_chunks("DOC-APP-01", chunks)
    rag.store_document_metadata(
        "DOC-APP-01",
        {
            "topics_detected": ["Application Layer Protocols"],
            "extracted_competencies": ["Computer Networks"],
            "document_name": "UnitV_Application_Layer.docx",
        },
    )
    svc = QuizService(rag=rag)

    req = QuizGenerateRequest(
        document_id="DOC-APP-01",
        learner_id="LEARNER-NET-02",
        topic=None,
        competency=None,
        difficulty="medium",
        question_count=5,
    )
    quiz = svc.generate_quiz(req)
    assert quiz.competency == "Computer Networks"
    assert quiz.topic == "Application Layer Protocols"
    assert len(quiz.questions) == 5
    for q in quiz.questions:
        assert q.competency == "Computer Networks"
        assert len(q.options) == 4
        assert q.source_chunk_ids == ["DOC-APP-CH01"]
        assert q.page_or_slide == 1
        assert q.source_quote









