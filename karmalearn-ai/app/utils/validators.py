"""Strict validation rules for Assessment Questions and Grounded Quiz MCQs."""

import json
import re
from typing import Any, Optional
from app.core.config import settings
from app.models.assessment import AssessmentQuestion
from app.models.quiz import QuizMCQ


def load_framework_competency_names() -> set[str]:
    """Loads all valid competency names registered in the MoSPI framework JSON."""
    try:
        if settings.FRAMEWORK_FILE.exists():
            with open(settings.FRAMEWORK_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                names = set()
                for domain in data.get("domains", {}).values():
                    for comp in domain.get("competencies", []):
                        names.add(comp["name"])
                return names
    except Exception:
        pass
    # Fallback default competencies if file unreadable
    return {
        "Statistical Analysis", "Survey Design", "Sampling", "National Accounts",
        "Price Statistics", "Labour Statistics", "Agricultural Statistics",
        "Industrial Statistics", "SDG Indicators", "Metadata Standards",
        "Data Quality Frameworks", "Python", "Data Visualization", "Data Management",
        "R", "SQL", "Stata", "SPSS", "SAS", "GIS", "AI/ML", "Cloud Computing",
        "APIs", "Open Data", "Computer Networks", "Digital Governance", "Cybersecurity", "Data Privacy",
        "Digital Signatures", "Government Cloud", "Digital Public Infrastructure",
        "Communication", "Leadership", "Project Management", "Ethics",
        "Decision Making", "Change Management"
    }


VALID_COMPETENCIES = load_framework_competency_names()
VALID_DIFFICULTIES = {"easy", "medium", "hard"}


class ValidationResult:
    """Represents question validation status and failure reasons."""
    def __init__(self, is_valid: bool, errors: Optional[list[str]] = None):
        self.is_valid = is_valid
        self.errors = errors or []

    def __bool__(self) -> bool:
        return self.is_valid


def validate_assessment_question(
    q: AssessmentQuestion,
    existing_ids: Optional[set[str]] = None,
    allowed_competencies: Optional[set[str]] = None
) -> ValidationResult:
    """Validates an assessment question against all architectural constraints."""
    errors: list[str] = []

    # 1. Question ID uniqueness
    if not q.question_id or not q.question_id.strip():
        errors.append("Question ID is empty.")
    elif existing_ids is not None and q.question_id in existing_ids:
        errors.append(f"Duplicate question ID: '{q.question_id}'")

    # 2. Question text non-empty
    if not q.question or len(q.question.strip()) < 10:
        errors.append("Question text is missing or too short (<10 chars).")

    # 3. Exactly 4 options
    if len(q.options) != 4:
        errors.append(f"Must have exactly 4 options, found {len(q.options)}.")
    else:
        # Check non-empty options
        for i, opt in enumerate(q.options):
            if not opt or not opt.strip():
                errors.append(f"Option {i} is blank.")

        # 4. No duplicate options
        clean_opts = [opt.strip().lower() for opt in q.options]
        if len(set(clean_opts)) != 4:
            errors.append("Contains duplicate options.")

    # 5. Exactly one correct answer with valid index
    if not isinstance(q.correct_option, int) or q.correct_option < 0 or q.correct_option > 3:
        errors.append(f"correct_option must be an integer between 0 and 3, got: {q.correct_option}")

    # 6. Explanation present
    if not q.explanation or len(q.explanation.strip()) < 5:
        errors.append("Explanation is missing or too short (<5 chars).")

    # 7. Competency exists in framework
    comps = allowed_competencies or VALID_COMPETENCIES
    if q.competency not in comps:
        errors.append(f"Competency '{q.competency}' is not registered in MoSPI competency framework.")

    # 8. Difficulty is valid
    if q.difficulty.lower() not in VALID_DIFFICULTIES:
        errors.append(f"Difficulty '{q.difficulty}' is invalid. Allowed: easy, medium, hard.")

    # 10. Generic template rejection
    if is_generic_template_question(q.question):
        errors.append("Question uses a rejected generic placeholder template.")

    return ValidationResult(is_valid=len(errors) == 0, errors=errors)


def normalize_text(text: str) -> str:
    """Normalizes text by converting to lowercase, removing formatting punctuation, and collapsing whitespace."""
    if not text:
        return ""
    # Strip narrative punctuation but preserve alphanumeric tokens and operators (+, -, *, /, %, ^, <, >, =)
    cleaned = re.sub(r"[^\w\s+\-*\/%^<>=]", " ", text.lower())
    return " ".join(cleaned.split())


def normalize_option_set(options: list[str]) -> tuple[str, ...]:
    """Normalizes and sorts a set of options to detect identical option choices across questions."""
    return tuple(sorted(normalize_text(opt) for opt in options if opt and opt.strip()))


GENERIC_TEMPLATE_PATTERNS = [
    re.compile(r"in official statistical capacity building for .* which principle governs standard .* implementation", re.IGNORECASE),
    re.compile(r"standard adhering to official mospi guidelines for .*", re.IGNORECASE),
    re.compile(r"which principle governs standard (?:easy|medium|hard)[-\s]?level implementation", re.IGNORECASE),
    re.compile(r"official statistical capacity building.*which principle governs", re.IGNORECASE),
]


def is_generic_template_question(question_text: str) -> bool:
    """Detects repetitive parameterized generic template questions."""
    if not question_text:
        return False
    norm = normalize_text(question_text)
    for pattern in GENERIC_TEMPLATE_PATTERNS:
        if pattern.search(norm):
            return True
    return False


def validate_assessment_diversity(questions: list[AssessmentQuestion]) -> ValidationResult:
    """
    Strictly validates question diversity within an assessment:
    1. No exact duplicate question text.
    2. No normalized duplicate question text.
    3. No identical option sets across different questions.
    4. Rejection of generic repeated template questions.
    5. No duplicate options within any single question.
    """
    errors: list[str] = []
    seen_exact_questions: set[str] = set()
    seen_norm_questions: set[str] = set()
    seen_option_sets: set[tuple[str, ...]] = set()

    for idx, q in enumerate(questions, 1):
        # 1. Exact duplicate check
        exact_q = q.question.strip()
        if exact_q in seen_exact_questions:
            errors.append(f"Question {idx} ('{q.question_id}') is an exact duplicate of another question in the assessment.")
        seen_exact_questions.add(exact_q)

        # 2. Normalized duplicate check
        norm_q = normalize_text(q.question)
        if norm_q in seen_norm_questions:
            errors.append(f"Question {idx} ('{q.question_id}') has normalized duplicate text.")
        seen_norm_questions.add(norm_q)

        # 3. Generic template detection
        if is_generic_template_question(q.question):
            errors.append(f"Question {idx} ('{q.question_id}') matches a rejected generic template: '{q.question[:60]}...'")

        # 4. Duplicate option set check across questions
        if q.options and len(q.options) >= 2:
            opt_set = normalize_option_set(q.options)
            if opt_set in seen_option_sets:
                errors.append(f"Question {idx} ('{q.question_id}') has an identical option set to another question.")
            seen_option_sets.add(opt_set)

        # 5. Check options within question
        if q.options:
            clean_opts = [normalize_text(opt) for opt in q.options]
            if len(set(clean_opts)) != len(clean_opts):
                errors.append(f"Question {idx} ('{q.question_id}') contains internal duplicate options.")

    return ValidationResult(is_valid=len(errors) == 0, errors=errors)


def validate_blueprint_distribution(
    questions: list[AssessmentQuestion],
    blueprint: dict[str, dict[str, int]],
    expected_count: int
) -> ValidationResult:
    """
    Validates that the generated questions strictly match the Question Blueprint:
    1. Total number of questions equals expected_count.
    2. Every competency receives exactly the number of questions specified in the blueprint.
    3. Every difficulty receives exactly the requested number.
    4. No competency with a zero allocation receives a question.
    5. No unexpected competency appears.
    6. Every question remains competency-tagged.
    7. Every question remains difficulty-tagged.
    8. Question IDs remain unique.
    """
    errors: list[str] = []

    # 1. Total count check
    if len(questions) != expected_count:
        errors.append(f"Total questions mismatch: expected {expected_count}, got {len(questions)}.")

    # Calculate expected allocations from blueprint
    expected_comp_counts: dict[str, int] = {}
    expected_comp_diff_counts: dict[tuple[str, str], int] = {}
    expected_diff_totals: dict[str, int] = {"easy": 0, "medium": 0, "hard": 0}
    zero_allocation_competencies: set[str] = set()

    for comp, diffs in blueprint.items():
        comp_total = sum(diffs.values())
        expected_comp_counts[comp] = comp_total
        if comp_total == 0:
            zero_allocation_competencies.add(comp)
        for diff, count in diffs.items():
            d = diff.lower().strip()
            expected_comp_diff_counts[(comp, d)] = count
            expected_diff_totals[d] = expected_diff_totals.get(d, 0) + count

    # Actual counts
    actual_comp_counts: dict[str, int] = {}
    actual_comp_diff_counts: dict[tuple[str, str], int] = {}
    actual_diff_totals: dict[str, int] = {"easy": 0, "medium": 0, "hard": 0}
    seen_ids: set[str] = set()

    for q in questions:
        # Question ID uniqueness
        if q.question_id in seen_ids:
            errors.append(f"Duplicate question ID found: '{q.question_id}'.")
        seen_ids.add(q.question_id)

        # Competency tagging
        if not q.competency or not q.competency.strip():
            errors.append(f"Question '{q.question_id}' lacks a competency tag.")
            continue

        # Difficulty tagging
        if not q.difficulty or q.difficulty.lower().strip() not in VALID_DIFFICULTIES:
            errors.append(f"Question '{q.question_id}' has invalid difficulty tag: '{q.difficulty}'.")
            continue

        d_lower = q.difficulty.lower().strip()

        # Unexpected competency check
        if q.competency not in expected_comp_counts:
            errors.append(f"Unexpected competency '{q.competency}' received a question.")
            continue

        # Zero allocation competency check
        if q.competency in zero_allocation_competencies:
            errors.append(f"Competency '{q.competency}' has zero allocation in blueprint but received a question.")

        actual_comp_counts[q.competency] = actual_comp_counts.get(q.competency, 0) + 1
        key = (q.competency, d_lower)
        actual_comp_diff_counts[key] = actual_comp_diff_counts.get(key, 0) + 1
        actual_diff_totals[d_lower] = actual_diff_totals.get(d_lower, 0) + 1

    # Check competency totals
    for comp, exp_cnt in expected_comp_counts.items():
        act_cnt = actual_comp_counts.get(comp, 0)
        if act_cnt != exp_cnt:
            errors.append(f"Competency '{comp}' question count mismatch: expected {exp_cnt}, got {act_cnt}.")

    # Check (competency, difficulty) exact counts
    for (comp, diff), exp_cnt in expected_comp_diff_counts.items():
        act_cnt = actual_comp_diff_counts.get((comp, diff), 0)
        if act_cnt != exp_cnt:
            errors.append(f"Competency '{comp}' [{diff}] question count mismatch: expected {exp_cnt}, got {act_cnt}.")

    # Check overall difficulty totals
    for diff, exp_tot in expected_diff_totals.items():
        act_tot = actual_diff_totals.get(diff, 0)
        if act_tot != exp_tot:
            errors.append(f"Overall difficulty '{diff}' count mismatch: expected {exp_tot}, got {act_tot}.")

    return ValidationResult(is_valid=len(errors) == 0, errors=errors)


def verify_source_grounding(
    mcq: QuizMCQ,
    source_text: str,
    min_overlap_ratio: float = 0.20
) -> tuple[bool, float, list[str]]:
    """
    Computes lexical and semantic overlap between Question + Correct Answer + Explanation and source text.
    Returns (is_grounded, overlap_score, issues).
    """
    issues: list[str] = []
    if not source_text or len(source_text.strip()) < 10:
        return False, 0.0, ["Source text is empty or too short."]

    lower_source = source_text.lower()

    # 1. Source quote check: if source_quote is provided, verify it occurs in source_text
    if mcq.source_quote and len(mcq.source_quote.strip()) >= 10:
        clean_quote = " ".join(mcq.source_quote.lower().split())
        clean_source = " ".join(lower_source.split())
        # Check either exact substring or majority token presence
        if clean_quote not in clean_source:
            quote_tokens = [w for w in re.findall(r"\b\w{3,}\b", clean_quote)]
            matched = sum(1 for w in quote_tokens if w in clean_source)
            if quote_tokens and (matched / len(quote_tokens)) < 0.60:
                issues.append("Source quote cannot be verified against the cited chunk text.")

        # Check completeness: source quote should not end with dangling prepositions or cut-off punctuation
        dangling_endings = (
            " to", " for", " of", " and", " or", " with", " that", " which", " in", " on", " at",
            " by", " as", " is", " are", " be", " such as", " e.g.", " i.e.", " into", " onto",
            ",", ":", "-", ";", "(", "[", "/", "\\"
        )
        if any(clean_quote.endswith(d) for d in dangling_endings):
            issues.append("Source quote appears truncated or incomplete.")

        # Strict answer-to-source grounding: verify key tokens from correct answer are supported by source_quote
        stopwords = {
            "the", "a", "an", "in", "on", "of", "and", "or", "is", "to", "for", "with",
            "best", "used", "which", "what", "that", "this", "from", "are", "were", "following",
            "when", "where", "how", "why", "can", "could", "will", "would", "should", "does",
            "such", "as", "it", "its", "into", "onto", "across", "within", "without"
        }
        framing_words = {
            "allows", "allow", "using", "use", "including", "include", "provides", "provide",
            "prevent", "prevents", "displaying", "display", "plotting", "plot", "comparing",
            "compare", "grouping", "group", "showing", "show", "representing", "represent",
            "conveying", "convey", "always", "executed", "execute", "occurs", "occur",
            "takes", "take", "splits", "split", "terminates", "terminate", "making", "make",
            "drawing", "draw", "performing", "perform", "based", "only", "more", "less",
            "than", "each", "both", "rather", "instead", "most", "least", "very", "well",
            "between", "among", "during", "before", "after", "must", "may", "might"
        }
        correct_opt_text = mcq.options[mcq.correct_option] if (0 <= mcq.correct_option < len(mcq.options)) else ""
        ans_tokens = [
            w for w in re.findall(r"\b\w{3,}\b", correct_opt_text.lower())
            if w not in stopwords
        ]
        quote_token_set = set(re.findall(r"\b\w{3,}\b", clean_quote))

        def _is_tok_in_quote(tok: str) -> bool:
            if tok in clean_quote or tok in quote_token_set:
                return True
            if len(tok) >= 4:
                prefix = tok[:4]
                if any(qt.startswith(prefix) for qt in quote_token_set if len(qt) >= 4):
                    return True
            return False

        if ans_tokens:
            matched_in_quote = sum(1 for w in ans_tokens if _is_tok_in_quote(w))
            ans_quote_ratio = matched_in_quote / len(ans_tokens)
            if ans_quote_ratio < 0.45:
                issues.append(
                    f"Correct answer is not directly supported by cited source quote (quote token overlap {ans_quote_ratio:.0%} < 45%)."
                )
            factual_tokens = [w for w in ans_tokens if w not in framing_words]
            if factual_tokens:
                unsupported = [w for w in factual_tokens if not _is_tok_in_quote(w)]
                factual_ratio = 1.0 - (len(unsupported) / len(factual_tokens))
                if factual_ratio < 0.65:
                    issues.append(
                        f"Correct answer is not directly supported by cited source quote (factual support {factual_ratio:.0%} < 65%; unsupported: {unsupported[:4]})."
                    )
                elif len(factual_tokens) >= 4 and len(unsupported) >= 2 and (len(unsupported) / len(factual_tokens)) >= 0.18:
                    issues.append(
                        f"Correct answer contains unsupported factual additions not present in source quote: {unsupported[:4]}."
                    )

    # 2. Key terms from Question + Correct Answer
    stopwords = {
        "the", "a", "an", "in", "on", "of", "and", "or", "is", "to", "for", "with",
        "best", "used", "which", "what", "that", "this", "from", "are", "were", "following"
    }
    correct_opt_text = mcq.options[mcq.correct_option] if (0 <= mcq.correct_option < len(mcq.options)) else ""
    target_tokens = [
        w for w in re.findall(r"\b\w{3,}\b", (mcq.question + " " + correct_opt_text).lower())
        if w not in stopwords
    ]

    if not target_tokens:
        return True, 1.0, []

    matched_tokens = sum(1 for w in target_tokens if w in lower_source)
    overlap_ratio = matched_tokens / len(target_tokens)

    if overlap_ratio < min_overlap_ratio:
        issues.append(
            f"Insufficient source overlap ({overlap_ratio:.0%}): key terms in question and correct answer not supported by source chunk."
        )

    is_grounded = len(issues) == 0
    return is_grounded, round(overlap_ratio, 2), issues


def is_cross_concept_distractor(question_stem: str, option_text: str, topic: str = "") -> bool:
    """
    Detects if an option/distractor is clearly borrowed from an unrelated concept
    (e.g., histogram definitions used as distractors for pie charts, 3D charts, zero baselines, or Gestalt principles).
    """
    q_topic = (question_stem + " " + topic).lower()
    opt_lower = option_text.lower()

    # 1. Histogram-specific concept indicators
    histogram_indicators = [
        "continuous variable grouped into adjacent bins",
        "distribution, spread, central tendency",
        "adjacent bins with no gaps",
        "frequency distribution of a continuous variable",
        "continuous adjacent bins",
        "skewness of continuous numeric",
    ]
    if any(ind in opt_lower for ind in histogram_indicators):
        if "histogram" not in q_topic:
            return True

    # 2. Pie-chart specific concept indicators
    pie_indicators = [
        "poor at judging relative angles and slice area",
        "proportions as slices of a circle",
        "summing to 100 percent in circular form",
    ]
    if any(ind in opt_lower for ind in pie_indicators):
        if "pie chart" not in q_topic and "pie" not in q_topic:
            return True

    # 3. 3D perspective distortion specific concept indicators
    distortion_indicators = [
        "perspective angles introduce visual distortion that misrepresents proportional data values",
        "three-dimensional perspective tilt",
        "3d perspective skews relative dimensions",
    ]
    if any(ind in opt_lower for ind in distortion_indicators):
        if "3d" not in q_topic and "distortion" not in q_topic and "three-dimensional" not in q_topic and "perspective" not in q_topic:
            return True

    # 4. Bar chart superiority over pie chart indicator
    bar_superiority_indicators = [
        "categorical lengths along a common axis provides superior visual comparison",
    ]
    if any(ind in opt_lower for ind in bar_superiority_indicators):
        if "bar chart" not in q_topic and "common axis" not in q_topic:
            return True

    return False


def is_structural_heading_or_fragment(text: str) -> tuple[bool, str]:
    """
    Validates whether a candidate concept/topic is a meaningful semantic subject
    rather than a heading, instructional phrase, editorial bullet label, or meta-phrase.
    """
    clean = text.strip().strip(":-.,\"'")
    words = clean.split()
    if not words:
        return True, "Concept is empty."
    if len(words) > 5:
        return True, f"Concept '{clean}' is too long (>5 words) to be a concise topic."

    first_w = words[0].lower()
    last_w = words[-1].lower()

    # 1. Action/imperative starters: instructional phrases, not concepts
    imperative_starters = {
        "avoid", "ensure", "prevent", "include", "use", "using", "make", "keep", "do",
        "check", "create", "choose", "apply", "show", "add", "set", "provide", "providing",
        "select", "follow", "be", "remember", "note", "consider", "discover"
    }
    if first_w in imperative_starters:
        return True, f"Concept '{clean}' begins with an imperative/instructional verb '{first_w}'."

    # 2. Conjoined compound labels (e.g. 'labels and percentages', 'dashboards and displays')
    # Valid syntax phrases like 'try and except block' end with syntax nouns
    syntax_nouns = {"block", "clause", "statement", "mode", "function", "method", "class"}
    if any(c in clean.lower() for c in [" and ", " or ", " & ", " / "]) and last_w not in syntax_nouns:
        return True, f"Concept '{clean}' is a conjoined compound label or section heading."

    # 3. Meta-word combinations: adjective + meta-noun (e.g. 'overarching aim', 'primary goal')
    meta_nouns = {
        "aim", "goal", "objective", "purpose", "idea", "aspect", "aspects", "rule", "rules",
        "note", "practice", "practices", "way", "ways", "point", "points", "focus", "challenge",
        "benefit", "benefits", "guideline", "guidelines", "standard", "standards", "overview",
        "introduction", "question", "questions", "step", "steps"
    }
    adjective_qualifiers = {
        "overarching", "primary", "main", "key", "basic", "general", "core", "central",
        "major", "fundamental", "ultimate", "overall", "better", "common", "most", "various"
    }
    if last_w in meta_nouns and any(w.lower() in adjective_qualifiers for w in words[:-1]):
        return True, f"Concept '{clean}' is an abstract rhetorical meta-phrase rather than a domain entity."

    # 4. Heading fragments
    if clean.lower() in {"make easier", "better question", "most common", "discover unknown", "avoid misrepresentation", "labels and percentages", "overarching aim"}:
        return True, f"Concept '{clean}' is a generic heading or fragment."

    return False, ""


def validate_quiz_mcq(
    mcq: QuizMCQ,
    existing_questions: Optional[set[str]] = None,
    existing_ids: Optional[set[str]] = None,
    available_chunk_ids: Optional[set[str]] = None,
    chunk_text_map: Optional[dict[str, str]] = None,
    allowed_competencies: Optional[set[str]] = None,
    chunk_page_map: Optional[dict[str, int]] = None
) -> ValidationResult:
    """Validates a grounded document MCQ against all structural, pedagogical, and grounding constraints."""
    errors: list[str] = []

    # 1. Question ID uniqueness
    if not mcq.question_id or not mcq.question_id.strip():
        errors.append("Question ID is empty.")
    elif existing_ids is not None and mcq.question_id in existing_ids:
        errors.append(f"Duplicate question ID: '{mcq.question_id}'.")

    # 2. Topic/concept structural validity
    if mcq.topic:
        is_bad_topic, topic_reason = is_structural_heading_or_fragment(mcq.topic)
        if is_bad_topic:
            errors.append(f"Topic '{mcq.topic}' is rejected: {topic_reason}")

    # 3. Question non-empty and min length
    if not mcq.question or len(mcq.question.strip()) < 10:
        errors.append("MCQ question text is empty or too short (<10 chars).")
    else:
        q_lower = mcq.question.strip().lower()
        if re.search(r"\baccording to source chunk\b", q_lower) or re.search(r"\bwhich statement accurately reflects official guidance regarding\b", q_lower):
            errors.append("Question stem contains legacy repetitive template wording.")
        if re.search(r"\bdoc-[0-9a-z]+-ch\d+\b", q_lower):
            errors.append("Question stem exposes internal raw chunk ID.")
        if re.search(r"\b[A-Z]{1,4}\d{2,4}[A-Z0-9]*\b", mcq.question, re.IGNORECASE):
            errors.append("Question stem contains course code or slide artifact.")
        for frag in [
            "make easier", "better question", "most common", "discover unknown",
            "overarching aim", "labels and percentages", "avoid misrepresentation"
        ]:
            if frag in q_lower:
                errors.append(f"Question stem contains low-quality phrase fragment '{frag}'.")

    # 4. No duplicate question within the quiz
    if existing_questions is not None:
        normalized_q = mcq.question.strip().lower()
        if normalized_q in existing_questions:
            errors.append("Question text is duplicated within the quiz.")

    # 5. Exactly 4 options
    if len(mcq.options) != 4:
        errors.append(f"Must have exactly 4 options, found {len(mcq.options)}.")
    else:
        legacy_distractor_patterns = [
            r"\bad-hoc arbitrary estimation\b",
            r"\boutdated legacy procedure\b",
            r"\bcomplete exclusion of verification\b",
        ]
        # Check non-empty options
        for i, opt in enumerate(mcq.options):
            if not opt or not opt.strip():
                errors.append(f"Option {i} is blank.")
            else:
                opt_lower = opt.strip().lower()
                for pat in legacy_distractor_patterns:
                    if re.search(pat, opt_lower):
                        errors.append(f"Option {i} contains generic legacy distractor boilerplate.")
                        break
                if re.search(r"\b[A-Z]{1,4}\d{2,4}[A-Z0-9]*\b", opt, re.IGNORECASE):
                    errors.append(f"Option {i} contains course code or slide artifact.")
                for frag in [
                    "make easier", "better question", "most common", "discover unknown",
                    "overarching aim", "labels and percentages", "avoid misrepresentation"
                ]:
                    if frag in opt_lower:
                        errors.append(f"Option {i} contains low-quality phrase fragment '{frag}'.")
        # No duplicate options
        clean_opts = [opt.strip().lower() for opt in mcq.options]
        if len(set(clean_opts)) != 4:
            errors.append("Contains duplicate options.")

        # Cross-concept distractor check: distractors must be relevant to the question's concept
        for i, opt in enumerate(mcq.options):
            if i != mcq.correct_option:
                if is_cross_concept_distractor(mcq.question, opt, mcq.topic or ""):
                    errors.append(f"Option {i} ('{opt[:50]}...') is a cross-concept distractor unrelated to the question topic.")

    # 5. Exactly one correct option index (0 to 3)
    if not isinstance(mcq.correct_option, int) or mcq.correct_option < 0 or mcq.correct_option > 3:
        errors.append(f"Invalid correct_option index: {mcq.correct_option}. Must be 0, 1, 2, or 3.")

    # 6. Difficulty validity
    if mcq.difficulty and mcq.difficulty.lower().strip() not in VALID_DIFFICULTIES:
        errors.append(f"Difficulty '{mcq.difficulty}' is invalid. Allowed: easy, medium, hard.")

    # 7. Competency exists in framework
    comps = allowed_competencies or VALID_COMPETENCIES
    if mcq.competency and mcq.competency not in comps:
        errors.append(f"Competency '{mcq.competency}' is not registered in MoSPI competency framework.")

    # 8. Explanation present
    if not mcq.explanation or len(mcq.explanation.strip()) < 5:
        errors.append("Explanation is missing or too short (<5 chars).")

    # 9. Source chunk IDs exist & match page/slide provenance
    if not mcq.source_chunk_ids:
        errors.append("MCQ lacks source_chunk_ids provenance metadata.")
    elif available_chunk_ids is not None:
        for cid in mcq.source_chunk_ids:
            if cid not in available_chunk_ids:
                errors.append(f"Source chunk ID '{cid}' does not exist in indexed document.")

    if not isinstance(mcq.page_or_slide, int) or mcq.page_or_slide < 1:
        errors.append("MCQ page_or_slide must be a positive 1-based page or slide number.")
    elif chunk_page_map and mcq.source_chunk_ids:
        cited_pages = {chunk_page_map[cid] for cid in mcq.source_chunk_ids if cid in chunk_page_map}
        if cited_pages and mcq.page_or_slide not in cited_pages:
            errors.append(
                f"MCQ page_or_slide ({mcq.page_or_slide}) does not match cited source chunk page(s) {sorted(cited_pages)}."
            )

    # 10. Source-Grounding Validation
    if chunk_text_map and mcq.source_chunk_ids:
        combined_sources = " ".join(
            chunk_text_map.get(cid, "") for cid in mcq.source_chunk_ids if cid in chunk_text_map
        )
        if combined_sources:
            is_grounded, score, g_issues = verify_source_grounding(mcq, combined_sources)
            if not is_grounded:
                errors.extend(g_issues)

    return ValidationResult(is_valid=len(errors) == 0, errors=errors)

