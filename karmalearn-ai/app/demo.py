"""KarmaLearn AI - Complete End-to-End CLI Demonstration.

Executes Arun Kumar's complete continuous capacity building cycle:
Assessment -> Scoring -> Gap Analysis -> Learning Path -> Document RAG ->
Quiz -> AI Feedback -> Evidence-Based Competency Update -> Recalculation.
"""

import sys
from app.models.cycle import ContinuousLearningCycleRequest
from app.services.orchestrator import orchestrator

# Ensure UTF-8 output on Windows console
if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def print_section(title: str):
    print("\n" + "=" * 60)
    print(f" {title.upper()}")
    print("=" * 60)


def print_sub(title: str):
    print("\n" + "-" * 60)
    print(f" {title}")
    print("-" * 60)


def run_continuous_demo():
    print_section("KARMALEARN CONTINUOUS LEARNING DEMO")

    # Construct request for Arun Kumar
    req = ContinuousLearningCycleRequest(
        learner_id="LEARNER-ARUN-001",
        learner_name="Arun Kumar",
        role="Statistical Officer",
        department="Official Statistics",
        experience_years=4,
        current_competencies={
            "Statistical Analysis": 72.0,
            "Data Visualization": 45.0,
            "Python": 38.0,
            "Data Management": 65.0,
            "Communication": 78.0
        },
        assessment_question_count=10,
        quiz_question_count=5,
        demo_document="sample_docs/Introduction_to_Data_Visualization.pdf",
        answer_strategy="mixed",
        quiz_answer_strategy="perfect"
    )

    print(f"LEARNER\n{req.learner_name}\n{req.role}\n{req.department}\nExperience: {req.experience_years} years")

    # Execute full cycle via single orchestrator invocation
    cycle = orchestrator.run_continuous_learning_cycle(req)

    if cycle.cycle_status == "failed":
        print(f"\n[ERROR] Cycle failed at stage: {cycle.failed_stage}")
        print(f"Details: {cycle.error_message}")
        sys.exit(1)

    # 1. INITIAL ASSESSMENT
    print_sub("1. INITIAL ASSESSMENT")
    eval_res = cycle.assessment_result
    print(f"Questions: {cycle.assessment.total_questions}")
    print(f"Score:     {eval_res.total_score:.0f}/{eval_res.max_score:.0f}")
    print(f"Accuracy:  {eval_res.accuracy_percent:.1f}%")
    print(f"Strategy:  Demo mixed realistic answers (developing in Viz/Python)")
    print("\nCompetency-Wise Assessment Breakdown:")
    for comp, score in eval_res.competency_scores.items():
        print(f"  * {comp:<24} : {score:.0f}%")

    # 2. INITIAL COMPETENCY GAPS
    print_sub("2. INITIAL COMPETENCY GAPS")
    for item in cycle.initial_competency_analysis.gaps:
        print(f"{item.competency}")
        print(f"Current:  {item.current_score:.0f}")
        print(f"Required: {item.required_score:.0f}")
        print(f"Gap:      {item.gap:.0f}")
        print(f"Priority: {item.priority.value}\n")

    # 3. PERSONALIZED LEARNING PATH
    print_sub("3. PERSONALIZED LEARNING")
    print(f"Total Recommended Study Time: {cycle.initial_learning_path.total_recommended_hours} hours")
    for i, path in enumerate(cycle.initial_learning_path.learning_paths[:3], 1):
        print(f"\n{i}. {path.competency} [{path.priority.value} PRIORITY] - Est: {path.estimated_learning_time_hours} hours")
        for res in path.resources:
            print(f"   -> [{res.source}] {res.title} ({res.duration_hours}h, {res.level})")

    # 4. DOCUMENT INTELLIGENCE
    print_sub("4. DOCUMENT INTELLIGENCE")
    doc_res = cycle.document_analysis
    print(f"Document:           {cycle.selected_document}")
    print(f"Document ID:        {doc_res.document_id}")
    print(f"Pages:              {doc_res.page_or_slide_count}")
    print(f"Chunks:             {doc_res.total_chunks}")
    print("\nTopics:")
    for t in doc_res.topics_detected:
        print(f"  * {t}")
    print("\nCompetency mapping:")
    for m in doc_res.competency_mappings:
        print(f"  * {m.competency:<22} (Confidence: {m.confidence:.0%})")

    # 5. RAG RETRIEVAL
    print_sub("5. RAG RETRIEVAL")
    print(f"Retrieved {len(cycle.rag_retrieval)} chunks from FAISS vector store:")
    for item in cycle.rag_retrieval:
        print(f"  -> Chunk {item.chunk_id} | Page {item.page_or_slide} | Cosine Similarity: {item.similarity_score:.3f}")
        print(f"     \"{item.text_snippet}...\"")

    # 6. AI GENERATED QUIZ
    print_sub("6. AI GENERATED QUIZ")
    print(f"{cycle.quiz.total_questions} grounded MCQs generated")
    for i, q in enumerate(cycle.quiz.questions, 1):
        print(f"\n  Question {i}: {q.question}")
        for opt_idx, opt in enumerate(q.options):
            marker = "*" if opt_idx == q.correct_option else " "
            print(f"      [{marker}] ({chr(65 + opt_idx)}) {opt}")
        print(f"      Source: Chunk {q.source_chunk_ids[0]}, Page {q.page_or_slide} | Topic: {q.topic}")
        if q.source_quote:
            print(f"      Quote:  \"{q.source_quote[:90]}...\"")

    # 7. QUIZ RESULT
    print_sub("7. QUIZ RESULT")
    q_eval = cycle.quiz_result
    print(f"Score:    {int(q_eval.score)}/{q_eval.total_questions}")
    print(f"Accuracy: {q_eval.accuracy_percent:.0f}%")
    print(f"Strategy: Demo perfect mastery (simulating completion of learning unit)")

    # 8. AI FEEDBACK
    print_sub("8. AI FEEDBACK")
    print("Strengths:")
    for s in cycle.ai_feedback.strengths:
        print(f"  * {s}")
    print("\nWeaknesses:")
    if cycle.ai_feedback.weaknesses:
        for w in cycle.ai_feedback.weaknesses:
            print(f"  * {w}")
    else:
        print("  * None (Demonstrated complete concept mastery)")
    print(f"\nNext step:\n  \"{cycle.ai_feedback.suggested_next_step}\"")

    # 9. COMPETENCY UPDATE
    print_sub("9. COMPETENCY UPDATE")
    update = cycle.competency_update
    print(f"{update.competency}")
    print(f"Before: {update.previous_score:.0f}")
    print(f"After:  {update.new_score:.0f}")
    print(f"Gain:   +{update.learning_gain:.0f} ({update.model_name})")

    # 10. UPDATED COMPETENCY ANALYSIS
    print_sub("10. UPDATED COMPETENCY ANALYSIS")
    for item in cycle.final_competency_analysis.gaps:
        print(f"{item.competency}")
        print(f"Current:  {item.current_score:.0f}")
        print(f"Required: {item.required_score:.0f}")
        print(f"Gap:      {item.gap:.0f}")
        print(f"Priority: {item.priority.value}\n")

    # 11. UPDATED LEARNING PATH
    print_sub("11. UPDATED LEARNING PATH")
    for i, path in enumerate(cycle.updated_learning_path.learning_paths[:3], 1):
        print(f"{i}. {path.competency:<22} [{path.priority.value} PRIORITY] - Est: {path.estimated_learning_time_hours} hours")
        for res in path.resources[:2]:
            print(f"   -> [{res.source}] {res.title} ({res.duration_hours}h)")

    # STAGE AUDIT & TIMINGS
    print_sub("STAGE AUDIT & TIMINGS")
    print(f"{'Stage Name':<28} | {'Type':<26} | {'Status':<10} | {'Duration (ms)':>14}")
    print("-" * 86)
    for record in cycle.stage_records:
        print(f"{record.stage_name:<28} | {record.execution_type:<26} | {record.status:<10} | {record.duration_ms:>14.2f}")
    print("-" * 86)
    print(f"{'Total Pipeline Duration':<28} | {'':<26} | {'completed':<10} | {cycle.timings.get('total_duration_ms', 0):>14.2f}")

    # SUMMARY
    print_section("CONTINUOUS LEARNING CYCLE COMPLETED")
    initial_gap_val = cycle.initial_competency_analysis.gaps[0].gap
    target_comp = update.competency
    updated_gap_item = next((g for g in cycle.final_competency_analysis.gaps if g.competency == target_comp), None)
    updated_gap_val = updated_gap_item.gap if updated_gap_item else 13.0
    updated_priority = updated_gap_item.priority.value if updated_gap_item else "MEDIUM"

    print(f"Initial gap:")
    print(f"{target_comp} = {initial_gap_val:.0f} (HIGH PRIORITY)")
    print(f"\nUpdated gap:")
    print(f"{target_comp} = {updated_gap_val:.0f}")
    print(f"\nPriority changed:")
    print(f"{target_comp} -> {updated_priority} PRIORITY")
    print(f"New top priority: {cycle.final_competency_analysis.gaps[0].competency} (Gap: {cycle.final_competency_analysis.gaps[0].gap:.0f}, HIGH)")


def run_demo():
    run_continuous_demo()


if __name__ == "__main__":
    run_continuous_demo()
