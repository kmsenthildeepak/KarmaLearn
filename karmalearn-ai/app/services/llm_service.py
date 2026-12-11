"""LLM Provider abstraction supporting Real (OpenAI/Gemini) and Mock providers."""

import hashlib
import json
import re
from abc import ABC, abstractmethod
from typing import Any, Optional
import httpx
from app.core.config import settings
from app.core.logging import logger, log_stage
from app.data.assessment_question_bank import QUESTION_BANK
from app.utils.validators import normalize_text, normalize_option_set, is_cross_concept_distractor


def extract_json_from_text(text: str) -> Any:
    """Extracts and parses JSON object or array from LLM response text, stripping code fences."""
    text = text.strip()
    # Strip markdown code blocks if present
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.DOTALL)
    if match:
        text = match.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Attempt to locate first { or [ and matching last } or ]
        first_brace = text.find("{")
        first_bracket = text.find("[")
        if first_brace != -1 and (first_bracket == -1 or first_brace < first_bracket):
            last_brace = text.rfind("}")
            if last_brace != -1:
                return json.loads(text[first_brace:last_brace + 1])
        elif first_bracket != -1:
            last_bracket = text.rfind("]")
            if last_bracket != -1:
                return json.loads(text[first_bracket:last_bracket + 1])
        raise


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Returns the canonical provider name: 'mock' or 'real'."""
        pass

    @abstractmethod
    def generate_json(self, prompt: str, system_prompt: Optional[str] = None) -> Any:
        """Synchronously generates structured JSON output from the model."""
        pass

    @abstractmethod
    async def generate_json_async(self, prompt: str, system_prompt: Optional[str] = None) -> Any:
        """Asynchronously generates structured JSON output from the model."""
        pass


class OpenAIProvider(LLMProvider):
    """Production LLM provider supporting OpenAI and OpenAI-compatible REST APIs."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None
    ):
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.base_url = (base_url or settings.OPENAI_BASE_URL).rstrip("/")
        self.model = model or settings.OPENAI_MODEL
        self.timeout = timeout or settings.LLM_TIMEOUT_SECONDS

    @property
    def provider_name(self) -> str:
        return "openai"

    def _call_api(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        if not self.api_key:
            raise ValueError(
                "OPENAI_API_KEY is not configured in environment or .env file. "
                "Please configure OPENAI_API_KEY or set LLM_PROVIDER=mock for offline mode."
            )
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "response_format": {"type": "json_object"},
            "temperature": 0.3
        }
        log_stage("OPENAI_CALL", "started", {"model": self.model, "endpoint": url})

        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, headers=headers, json=payload)
            if resp.status_code != 200:
                logger.error(f"OpenAI API error {resp.status_code}: {resp.text}")
                resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    def generate_json(self, prompt: str, system_prompt: Optional[str] = None) -> Any:
        raw = self._call_api(prompt, system_prompt)
        return extract_json_from_text(raw)

    async def generate_json_async(self, prompt: str, system_prompt: Optional[str] = None) -> Any:
        return self.generate_json(prompt, system_prompt)


class GeminiProvider(LLMProvider):
    """Production LLM provider supporting Google Gemini REST API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None
    ):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model = model or settings.GEMINI_MODEL
        self.timeout = timeout or settings.LLM_TIMEOUT_SECONDS

    @property
    def provider_name(self) -> str:
        return "gemini"

    def _call_api(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY is not configured in environment or .env file. "
                "Please configure GEMINI_API_KEY or set LLM_PROVIDER=mock for offline mode."
            )
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        headers = {"Content-Type": "application/json"}
        contents = [{"role": "user", "parts": [{"text": prompt}]}]
        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.3
            }
        }
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

        masked_url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key=REDACTED"
        log_stage("GEMINI_CALL", "started", {"model": self.model, "endpoint": masked_url})

        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, headers=headers, json=payload)
            if resp.status_code != 200:
                safe_err = resp.text.replace(self.api_key, "REDACTED")
                logger.error(f"Gemini API error {resp.status_code}: {safe_err}")
                resp.raise_for_status()
            data = resp.json()
            candidates = data.get("candidates", [])
            if not candidates:
                raise ValueError("Gemini API returned zero candidate completions.")
            return candidates[0]["content"]["parts"][0]["text"]

    def generate_json(self, prompt: str, system_prompt: Optional[str] = None) -> Any:
        raw = self._call_api(prompt, system_prompt)
        return extract_json_from_text(raw)

    async def generate_json_async(self, prompt: str, system_prompt: Optional[str] = None) -> Any:
        return self.generate_json(prompt, system_prompt)


class RealLLMProvider(LLMProvider):
    """Composite provider routing to Gemini or OpenAI based on configuration and available keys."""

    def __init__(
        self,
        prefer_gemini: Optional[bool] = None,
        openai_key: Optional[str] = None,
        gemini_key: Optional[str] = None
    ):
        gem_key = gemini_key or settings.GEMINI_API_KEY
        oai_key = openai_key or settings.OPENAI_API_KEY
        if prefer_gemini is True:
            self._underlying: LLMProvider = GeminiProvider(api_key=gem_key)
        elif prefer_gemini is False:
            self._underlying = OpenAIProvider(api_key=oai_key)
        elif settings.LLM_PROVIDER.lower().strip() == "gemini":
            self._underlying = GeminiProvider(api_key=gem_key)
        elif settings.LLM_PROVIDER.lower().strip() == "openai":
            self._underlying = OpenAIProvider(api_key=oai_key)
        elif gem_key:
            self._underlying = GeminiProvider(api_key=gem_key)
        elif oai_key:
            self._underlying = OpenAIProvider(api_key=oai_key)
        else:
            # Default to OpenAIProvider which reports clear configuration error when invoked
            self._underlying = OpenAIProvider(api_key=None)

    @property
    def provider_name(self) -> str:
        return self._underlying.provider_name

    def generate_json(self, prompt: str, system_prompt: Optional[str] = None) -> Any:
        return self._underlying.generate_json(prompt, system_prompt)

    async def generate_json_async(self, prompt: str, system_prompt: Optional[str] = None) -> Any:
        return self._underlying.generate_json_async(prompt, system_prompt)


class MockLLMProvider(LLMProvider):
    """Deterministic, offline fallback LLM provider ensuring complete system operation without API keys."""

    @property
    def provider_name(self) -> str:
        return "mock"

    def generate_json(self, prompt: str, system_prompt: Optional[str] = None) -> Any:
        prompt_lower = prompt.lower()

        # 1. Assessment Generation Request
        if "assessment question generation" in prompt_lower or "blueprint" in prompt_lower:
            return self._mock_assessment_questions(prompt)

        # 2. Competency Analysis Explanation
        if "competency gap" in prompt_lower or "explain the gaps" in prompt_lower:
            return self._mock_competency_explanation(prompt)

        # 3. Document Topic Extraction
        if "extract topics" in prompt_lower or "identify important topics" in prompt_lower:
            return self._mock_topic_extraction(prompt)

        # 4. Grounded Quiz MCQ Generation
        if any(w in prompt_lower for w in ["quiz", "mcq", "multiple choice", "source context", "grounding", "grounded in"]):
            return self._mock_grounded_mcqs(prompt)

        # 5. Quiz AI Feedback
        if "pedagogical feedback" in prompt_lower or "strengths" in prompt_lower:
            return self._mock_ai_feedback(prompt)

        # Default fallback
        return {
            "status": "mock_response",
            "message": "Deterministic mock LLM response generated successfully."
        }

    async def generate_json_async(self, prompt: str, system_prompt: Optional[str] = None) -> Any:
        return self.generate_json(prompt, system_prompt)

    def _extract_blueprint(self, prompt: str) -> Optional[dict[str, dict[str, int]]]:
        """Extracts JSON blueprint dictionary from prompt text."""
        try:
            match = re.search(r"(?:question\s+blueprint|blueprint)[^\n:]*:\s*(\{[\s\S]*?\})(?:\n\n|\n[A-Z]|\Z)", prompt, re.IGNORECASE)
            if match:
                return json.loads(match.group(1))
        except Exception:
            pass
        return None

    _call_count: int = 0

    def _mock_assessment_questions(self, prompt: str) -> dict[str, Any]:
        """Returns deterministic, richly curated MoSPI assessment questions matching blueprint with diversity rotation."""
        MockLLMProvider._call_count += 1
        blueprint = self._extract_blueprint(prompt)

        # Compute deterministic seed from prompt content (excluding random session ID) + call count for rotation
        clean_prompt = re.sub(r"ASSESS-[A-Fa-f0-9]+", "", prompt)
        prompt_hash = hashlib.md5(clean_prompt.encode("utf-8")).hexdigest()[:8]
        base_seed = int(prompt_hash, 16)
        effective_seed = (base_seed + MockLLMProvider._call_count) % 1000003

        # If blueprint is present in prompt, fulfill EXACTLY according to blueprint
        if blueprint:
            generated_questions: list[dict[str, Any]] = []
            comp_counters: dict[str, int] = {}
            seen_norm_texts: set[str] = set()
            seen_opt_signatures: set[tuple[str, ...]] = set()
            seen_qids: set[str] = set()

            for comp, diffs in blueprint.items():
                for diff_str, count in diffs.items():
                    if count <= 0:
                        continue
                    diff_lower = diff_str.lower().strip()
                    available_pool = QUESTION_BANK.get((comp, diff_lower), [])
                    pool_len = len(available_pool)

                    if count > pool_len:
                        raise RuntimeError(
                            f"Question bank exhausted for competency '{comp}' at difficulty '{diff_lower}'. "
                            f"Requested {count} unique questions, but only {pool_len} available in bank."
                        )

                    # Compute starting offset for this pool
                    pool_hash = int(hashlib.md5(f"{comp}:{diff_lower}".encode("utf-8")).hexdigest()[:6], 16)
                    start_offset = (effective_seed + pool_hash) % pool_len

                    selected_for_slot = 0
                    for step in range(pool_len):
                        if selected_for_slot == count:
                            break
                        candidate_idx = (start_offset + step) % pool_len
                        candidate = available_pool[candidate_idx]

                        cand_norm_text = normalize_text(candidate["question"])
                        cand_opt_sig = normalize_option_set(candidate["options"])

                        # Enforce diversity: no duplicate question text or duplicate option signature
                        if cand_norm_text in seen_norm_texts or cand_opt_sig in seen_opt_signatures:
                            continue

                        comp_counters[comp] = comp_counters.get(comp, 0) + 1
                        q_num = comp_counters[comp]

                        comp_abbr = "".join(w[0] for w in comp.split()).upper()[:3]
                        diff_abbr = diff_lower[0].upper()
                        qid = f"Q-{comp_abbr}-{diff_abbr}{q_num:02d}"
                        while qid in seen_qids:
                            q_num += 1
                            qid = f"Q-{comp_abbr}-{diff_abbr}{q_num:02d}"
                        seen_qids.add(qid)

                        q_copy = dict(candidate)
                        q_copy["question_id"] = qid
                        q_copy["competency"] = comp
                        q_copy["difficulty"] = diff_lower
                        generated_questions.append(q_copy)

                        seen_norm_texts.add(cand_norm_text)
                        seen_opt_signatures.add(cand_opt_sig)
                        selected_for_slot += 1

                    if selected_for_slot < count:
                        raise RuntimeError(
                            f"Cannot satisfy question diversity for competency '{comp}' at difficulty '{diff_lower}'. "
                            f"Requested {count} unique questions, but could only find {selected_for_slot} non-overlapping candidates."
                        )

            return {"questions": generated_questions}

        # Fallback default 10 questions if no blueprint in prompt
        fallback_pool = [
            QUESTION_BANK[("Data Visualization", "easy")][0],
            QUESTION_BANK[("Data Visualization", "easy")][1],
            QUESTION_BANK[("Data Visualization", "medium")][0],
            QUESTION_BANK[("Data Visualization", "hard")][0],
            QUESTION_BANK[("Python", "easy")][0],
            QUESTION_BANK[("Python", "easy")][1],
            QUESTION_BANK[("Python", "medium")][0],
            QUESTION_BANK[("Python", "hard")][0],
            QUESTION_BANK[("Data Management", "hard")][0],
            QUESTION_BANK[("Statistical Analysis", "hard")][0],
        ]
        fallback_questions = []
        for idx, q in enumerate(fallback_pool, 1):
            qc = dict(q)
            qc["question_id"] = f"Q-DEF-{idx:02d}"
            fallback_questions.append(qc)
        return {"questions": fallback_questions}

    def _mock_competency_explanation(self, prompt: str) -> dict[str, Any]:
        """Dynamically generates qualitative explanation of identified competency gaps based on prompt metrics."""
        gaps_data = []
        try:
            match = re.search(r"(\[\s*\{[\s\S]*?\}\s*\])", prompt)
            if match:
                gaps_data = json.loads(match.group(1))
        except Exception:
            pass

        if not gaps_data:
            return {
                "summary": (
                    "Competency evaluation completed. Continuous capacity building is recommended to "
                    "address identified development areas and achieve target role benchmarks."
                )
            }

        # Identify strengths (highest current scores)
        by_score = sorted(gaps_data, key=lambda x: x.get("current", 0.0), reverse=True)
        high_gaps = [g for g in gaps_data if g.get("priority") == "HIGH"]
        med_gaps = [g for g in gaps_data if g.get("priority") == "MEDIUM"]

        sentences = []

        # Sentence 1: Strengths / Assessed performance
        top_strengths = [g for g in by_score if g.get("current", 0.0) > 0]
        if top_strengths:
            strong_parts = [f"{g['competency']} ({int(round(g.get('current', 0.0)))}%)" for g in top_strengths[:2]]
            if len(strong_parts) == 1:
                sentences.append(f"The learner demonstrates baseline proficiency in {strong_parts[0]}.")
            else:
                sentences.append(f"The learner exhibits solid performance in {strong_parts[0]} and foundational proficiency in {strong_parts[1]}.")
        else:
            sentences.append("Baseline assessment scores indicate an early developmental stage across evaluated competencies.")

        # Sentence 2: Priority gaps with exact points
        gap_clauses = []
        if high_gaps:
            high_str = ", ".join(f"{g['competency']} (gap of {int(round(g.get('gap', 0.0)))} points)" for g in high_gaps)
            gap_clauses.append(f"substantial priority gaps exist in {high_str}, classified as HIGH priority")
        if med_gaps:
            med_str = ", ".join(f"{g['competency']} (gap of {int(round(g.get('gap', 0.0)))} points)" for g in med_gaps)
            gap_clauses.append(f"a moderate development need is identified in {med_str} (MEDIUM priority)")

        if gap_clauses:
            combined = "; furthermore, ".join(gap_clauses)
            sentences.append(f"However, {combined}.")
        else:
            sentences.append("All evaluated competencies currently satisfy or exceed expected cadre baseline standards.")

        # Sentence 3: Targeted learning recommendation
        target_comps = [g['competency'] for g in high_gaps + med_gaps]
        if target_comps:
            target_str = ", ".join(target_comps[:3])
            sentences.append(f"Immediate capacity building should focus on practical exercises, guided casework, and automated workflows in {target_str}.")
        else:
            sentences.append("Continued practice and advanced skill reinforcement are recommended to maintain cadre excellence.")

        return {"summary": " ".join(sentences)}

    def _mock_topic_extraction(self, prompt: str) -> dict[str, Any]:
        """Dynamically extracts detected topics from document excerpt in prompt text."""
        # Extract document excerpt if demarcated
        excerpt = prompt
        if "document excerpt:" in prompt.lower():
            parts = re.split(r"(?i)document excerpt:\s*", prompt, maxsplit=1)
            if len(parts) > 1:
                excerpt = parts[1]

        # Scan for headings or capitalized phrases
        found_topics: list[str] = []
        heading_candidates = re.findall(r"(?:^|\n)(?:#{1,4}\s+|Chapter\s+\d+:?\s*)?([A-Z][A-Za-z0-9\s,\-]{3,35})(?:\n|:|\Z)", excerpt[:4000])
        stopwords = {"the", "and", "for", "with", "this", "that", "from", "into", "chapter", "section", "page", "rules", "output"}

        for h in heading_candidates:
            clean_h = h.strip().strip("-:,")
            if 1 <= len(clean_h.split()) <= 4 and clean_h.lower() not in stopwords:
                norm = clean_h.title()
                if norm not in found_topics:
                    found_topics.append(norm)

        # Look for domain terms in excerpt
        domain_patterns = [
            (r"\bbar\s+charts?\b", "Bar Charts"),
            (r"\bpie\s+charts?\b", "Pie Charts"),
            (r"\bhistograms?\b", "Histograms"),
            (r"\bscatter\s+plots?\b", "Scatter Plots"),
            (r"\bdata\s+interpretation\b", "Data Interpretation"),
            (r"\bsampling\s+methods?\b", "Sampling Methods"),
            (r"\bsurvey\s+design\b", "Survey Design"),
            (r"\bnational\s+accounts\b", "National Accounts"),
            (r"\bpython\b", "Python"),
            (r"\bdata\s+management\b", "Data Management"),
        ]
        for pat, label in domain_patterns:
            if re.search(pat, excerpt, re.IGNORECASE) and label not in found_topics:
                found_topics.append(label)

        if found_topics:
            return {"topics": found_topics[:6]}

        return {"topics": []}

    def _mock_grounded_mcqs(self, prompt: str) -> dict[str, Any]:
        """Returns grounded MCQs tied strictly to document text, parsing source chunks dynamically if present."""
        # Try to parse source chunks from prompt
        chunk_pattern = re.compile(
            r"\[Chunk ID:\s*(\S+)\s*\|\s*Page/Slide:\s*(\d+)\s*\|\s*Topic:\s*([^\]]+)\]\s*\n(.*?)(?=\n---\n|\n\nOutput|\Z)",
            re.DOTALL
        )
        matches = chunk_pattern.findall(prompt)

        # Extract target count and competency if in prompt
        count_match = re.search(r"Generate exactly (\d+) Multiple Choice Questions", prompt, re.IGNORECASE)
        target_count = int(count_match.group(1)) if count_match else 5
        comp_match = re.search(r"competency '([^']+)'", prompt, re.IGNORECASE)
        target_comp = comp_match.group(1) if comp_match else ""
        topic_match = re.search(r"topic '([^']+)'", prompt, re.IGNORECASE)
        target_topic = topic_match.group(1) if topic_match else ""
        is_dataviz = (target_comp.lower() == "data visualization" or "data visualization" in target_topic.lower())

        CHART_PURPOSE_DISTRACTORS = [
            "Displaying cell values using a gradient color scale from low to high intensity",
            "Illustrating sequential task durations, dependencies, and project milestone timelines",
            "Mapping geographic movement of information or objects between spatial coordinates",
            "Representing hierarchical structures using concentric nested radial rings",
            "Conveying quantitative counts using proportional icons and visual symbols",
            "Showing cumulative positive and negative value contributions to an initial total",
            "Comparing categorical lengths along an aligned common linear axis",
            "Grouping continuous numeric observations into adjacent frequency intervals",
            "Plotting bivariate coordinate observations to identify linear correlation and clustering",
            "Coloring geographic boundary regions according to data values of a statistical indicator"
        ]

        VISUALIZATION_CATEGORY_DISTRACTORS = [
            "Data represented must be hierarchical with parent-child branch structures",
            "Data represented must be multi-dimensional with parallel coordinate axes",
            "Data represented must show spatial boundaries linked to physical geographic coordinates",
            "Data represented must be interconnected network nodes with relational graph edges",
            "Data represented must be categorical tallies along an aligned common zero baseline"
        ]

        DATA_TYPE_DISTRACTORS = [
            "Represents qualitative groups that can be sorted into distinct named categories",
            "Represents fixed unranked labels that cannot be subjected to arithmetic operations",
            "Represents spatial coordinates tied exclusively to administrative geographic boundaries",
            "Represents discrete isolated counting integers with no intermediate values",
            "Represents ordered ranking positions where interval distances between ranks are undefined",
            "Represents quantitative continuous measurements along an infinite real number scale"
        ]

        SOFTWARE_TOOL_DISTRACTORS = [
            "Executing low-level relational database schema migrations and transactions",
            "Managing physical server cluster hardware and network firewall configurations",
            "Compiling raw source code binaries into operating system executable packages",
            "Administering local domain directory authentication and credential policies"
        ]

        SAMPLING_METHOD_DISTRACTORS = [
            "Probability sampling ensures that every population element possesses a known, non-zero inclusion probability",
            "Selecting sample units based on convenience and subjective enumerator discretion",
            "Restricting observation exclusively to units above a predetermined numerical cutoff",
            "Replacing primary field enumeration with synthetic algorithmic register projections",
            "Sampling elements independently across the entire frame with uniform equal probability",
            "Ordering the sampling frame sequentially and selecting every kth element systematically",
            "Grouping geographically contiguous enumeration blocks to optimize field logistics and travel costs"
        ]

        PROCEDURAL_WORDS = {
            'time scale', 'data input', 'data preparation', 'data collection', 'data selection',
            'customization', 'tool usage', 'tool selection', 'plotting', 'scaling', 'color scale',
            'axes labels', 'axis labels', 'title', 'legend', 'clusters', 'milestones',
            'dependencies', 'duration', 'contrasts', 'annotations', 'patterns', 'focus',
            'spread', 'outliers', 'relationship', 'trends', 'comparisons', 'highlighting',
            'emphasized values', 'scale changes', 'context', 'icon quantity', 'icon selection',
            'visual impact', 'examples', 'example', 'note', 'figure', 'step', 'steps',
            'unit', 'chapter', 'slide', 'page', 'overview', 'introduction', 'category', 'categories',
            'make easier', 'better question', 'most common', 'discover unknown', 'other visualization techniques',
            'various', 'different', 'following', 'prepared', 'kpriet', 'syllabus', 'course', 'choose a tool',
            'why data visualization', 'categories of data visualization', 'initial total', 'calculations',
            'code integration', 'visualization tool', 'chart', 'tools', 'tool', 'data', 'point', 'points',
            'line', 'lines', 'visuals', 'visual', 'ways', 'way', 'methods', 'method', 'types', 'type',
            'dashboards and displays', 'cumulative data', 'reason', 'cause', 'effect', 'answer', 'solution'
        }

        QUESTION_STOPWORDS = {
            "what", "which", "how", "when", "where", "why", "who", "whom", "whose",
            "is", "are", "was", "were", "be", "been", "being", "do", "does", "did",
            "the", "a", "an", "this", "that", "these", "those", "in", "on", "at", "by",
            "for", "of", "with", "to", "from", "into", "as", "than", "and", "or",
            "defining", "characteristic", "characteristics", "primary", "purpose", "benefit",
            "best", "describes", "describe", "statement", "accurately", "refer", "refers",
            "term", "following", "true", "false", "correct", "incorrect", "meaning",
            "used", "occur", "occurs", "difference", "between", "associated", "clause",
            "feature", "visual", "structural", "function", "action", "order"
        }

        # Extract excluded previous questions from prompt if present
        excluded_pattern = re.compile(r"EXCLUDED PREVIOUS QUESTIONS:\s*(\[.*?\])", re.DOTALL)
        excluded_match = excluded_pattern.search(prompt)
        excluded_set: set[str] = set()
        if excluded_match:
            try:
                raw_list = json.loads(excluded_match.group(1))
                excluded_set = {str(item).strip().lower() for item in raw_list if str(item).strip()}
            except Exception:
                pass

        ADJECTIVE_WORDS = {
            "versatility", "flexibility", "user-friendly", "cross-platform", "error-prone",
            "complexity", "performance", "advantages", "disadvantages", "overview", "introduction",
            "friendly", "platform", "prone", "features", "characteristics", "aspects",
            "security risks", "security", "risks", "disadvantage", "advantage", "risk",
            "working", "creating", "handling"
        }

        DANGLING_ENDINGS = (
            " to", " for", " of", " and", " or", " a", " an", " the", " in", " on", " at",
            " by", " with", " from", " as", " is", " are", " be", " allows to", " can be",
            " such as", " e.g.", " e.g", " i.e.", " i.e", " that", " which", " different",
            " wide", " prone to", " allows", " provides", " where", " like", " e.g.", " (e.g.",
            " into", " onto", " across", " within", " without", " over", " under", " through",
            " prone", " mo", " etc", " etc."
        )

        def _is_complete_proposition(text: str) -> bool:
            t = text.strip()
            if len(t) < 18 or len(t) > 220:
                return False
            if any(t.lower().endswith(d) for d in DANGLING_ENDINGS):
                return False
            if t.endswith((",", ":", "-", ";", "(", "[", "{", "/", "\\")):
                return False
            words = t.split()
            if len(words) < 4:
                return False
            last_word = words[-1].strip(".,!?;:\"'()[]{}").lower()
            if len(last_word) <= 2 and not last_word.isdigit() and last_word not in {"in", "on", "to", "at", "by", "up", "no", "if", "or", "an", "as", "is", "it", "us", "we", "my", "he", "so", "do", "go", "me", "am"}:
                return False
            if re.search(r"\b[A-Z]{1,4}\d{2,4}\b", t, re.I):
                return False
            return True

        def _is_grounded_candidate(c: dict[str, Any], chunk_text: str = "") -> bool:
            quote = c.get("source_quote", "").strip()
            if not quote or len(quote) < 10:
                return False

            clean_quote = " ".join(quote.lower().split())

            # 1. Reject dangling / truncated endings
            if any(clean_quote.endswith(d) for d in DANGLING_ENDINGS):
                return False
            if clean_quote.endswith((",", ":", "-", ";", "(", "[", "{", "/", "\\")):
                return False

            # 2. If chunk text is provided, verify quote is grounded in chunk
            if chunk_text:
                clean_chunk = " ".join(chunk_text.lower().split())
                if clean_quote not in clean_chunk:
                    quote_tokens = [w for w in re.findall(r"\b\w{3,}\b", clean_quote)]
                    matched = sum(1 for w in quote_tokens if w in clean_chunk)
                    if not quote_tokens or (matched / len(quote_tokens)) < 0.60:
                        return False

            # 3. Strict answer-to-quote token overlap & unsupported addition guard (aligns with validators.py)
            grounding_stopwords = {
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
            correct_text = c.get("correct", "").strip().lower()
            ans_tokens = [
                w for w in re.findall(r"\b\w{3,}\b", correct_text)
                if w not in grounding_stopwords
            ]
            quote_tok_set = set(re.findall(r"\b\w{3,}\b", clean_quote))

            def _tok_in_quote(tok: str) -> bool:
                if tok in clean_quote or tok in quote_tok_set:
                    return True
                if len(tok) >= 4:
                    pfx = tok[:4]
                    if any(qt.startswith(pfx) for qt in quote_tok_set if len(qt) >= 4):
                        return True
                return False

            if ans_tokens:
                matched_in_quote = sum(1 for w in ans_tokens if _tok_in_quote(w))
                if (matched_in_quote / len(ans_tokens)) < 0.45:
                    return False
                factual_tokens = [w for w in ans_tokens if w not in framing_words]
                if factual_tokens:
                    unsupported = [w for w in factual_tokens if not _tok_in_quote(w)]
                    factual_ratio = 1.0 - (len(unsupported) / len(factual_tokens))
                    if factual_ratio < 0.65:
                        return False
                    if len(factual_tokens) >= 4 and len(unsupported) >= 2 and (len(unsupported) / len(factual_tokens)) > 0.20:
                        return False

            return True

        def _sanitize_concept(term: str) -> str:
            clean = term.strip().strip(":-.,")
            # Strip trailing port/version parenthetical qualifier from concept name while keeping it in source_quote
            clean = re.sub(r"\s*\([^)]{1,30}\)\s*$", "", clean).strip()
            clean = re.sub(r"^(?:f\s+)?data\s+visualization\s+", "", clean, flags=re.I).strip()
            clean = re.sub(r"^(?:every|each|an?|the)\s+", "", clean, flags=re.I).strip()
            clean = re.sub(r"([A-Za-z0-9]+)\s+\1\b", r"\1", clean, flags=re.I)
            clean = re.sub(r"([A-Za-z0-9]+)-\1\b", r"\1", clean, flags=re.I)
            return clean

        def _is_valid_concept(term: str) -> bool:
            clean = _sanitize_concept(term)
            words = clean.split()
            if not (1 <= len(words) <= 4):
                return False
            if len(clean) < 2 or len(clean) > 40:
                return False
            if re.search(r"\b[A-Z]{1,4}\d{2,4}[A-Z]{1,4}\d{2,4}\b", clean, re.I):
                return False
            if re.match(r"^(?:unit|chapter|section|slide|page|step|module|part)\s+[ivx\d]+$", clean, re.I):
                return False
            if re.search(r"^\d+$", clean):
                return False
            if clean.lower() in PROCEDURAL_WORDS or clean.lower() in ADJECTIVE_WORDS:
                return False
            # Check repeated words (e.g. 'Raising an Exception Raise' has 'raise' repeated)
            lower_words = [w.lower() for w in words]
            if len(lower_words) != len(set(lower_words)):
                return False
            stop_words = {
                "this", "that", "these", "those", "such", "its", "their", "each", "every",
                "another", "other", "any", "some", "all", "which", "what", "where", "who", "when",
                "might", "could", "would", "should", "shall", "will", "can", "may",
                "totally", "very", "also", "here", "there", "then", "type", "types",
                "if", "while", "handling"
            }
            if any(w.lower() in stop_words for w in words):
                return False
            first_w = words[0].lower()
            last_w = words[-1].lower()
            procedural_starters = {
                "to", "for", "in", "on", "at", "by", "with", "from", "as", "is", "are",
                "if", "when", "while", "where", "why", "how", "what", "which",
                "choose", "various", "different", "following", "prepared", "unit",
                "chapter", "slide", "page", "overview", "introduction", "step", "steps",
                "example", "note", "figure", "avoid", "ensure", "prevent", "include", "use",
                "using", "make", "keep", "do", "check", "create", "apply", "show", "add",
                "set", "provide", "providing", "select", "follow", "be", "remember", "consider",
                "discover"
            }
            if first_w in procedural_starters:
                return False
            # Conjunctions in compound labels (unless ending in syntax constructs like 'block', 'clause', 'mode')
            syntax_nouns = {"block", "clause", "statement", "mode", "function", "method", "class"}
            if any(c in clean.lower() for c in [" and ", " or ", " & ", " / "]) and last_w not in syntax_nouns:
                return False
            # Meta-words combined with adjectives (e.g. 'overarching aim', 'primary goal')
            meta_nouns = {
                "aim", "goal", "objective", "purpose", "idea", "aspect", "aspects", "rule", "rules",
                "note", "practice", "practices", "way", "ways", "point", "points", "focus", "challenge",
                "benefit", "benefits", "guideline", "guidelines", "standard", "standards", "overview",
                "introduction", "question", "questions", "reason", "cause", "effect", "answer", "solution"
            }
            adjective_qualifiers = {
                "overarching", "primary", "main", "key", "basic", "general", "core", "central",
                "major", "fundamental", "ultimate", "overall", "better", "common", "most"
            }
            if last_w in meta_nouns and any(w in adjective_qualifiers for w in lower_words[:-1]):
                return False
            if all(w.lower() in PROCEDURAL_WORDS for w in words):
                return False
            return True

        def _is_valid_definition(defn: str) -> bool:
            d = defn.strip().rstrip(".,; ")
            if not _is_complete_proposition(d):
                return False
            if d.endswith((":", ";")):
                return False
            if re.search(r"[:\-]\s*\d*$", d):
                return False
            if re.match(r"^(?:so|also|then|however|in addition|furthermore|moreover)\b", d, re.I):
                return False
            if re.search(r"\b(?:classified into|categorized into|divided into|grouped into)\b", d, re.I):
                return False
            # Reject instructional/imperative definitions (rules/guidelines, not concept definitions)
            if re.match(r"^(?:be\s+cautious|caution|do\s+not|never|make\s+sure|ensure|always|avoid|remember|note\s+that)\b", d, re.I):
                return False
            # Reject indefinite quantifiers / usage commentary
            if re.match(r"^(?:some|many|several|a\s+few|most|you\s+can|you\s+should|we\s+can|we\s+should|users\s+can)\b", d, re.I):
                return False
            return True

        IS_BULLET = re.compile(r"^\s*(?:[➢•·–—\-*→✦✧➤●○■▪▸✓✔\u27a2\u2022\u25b6\u25c6\u25aa\u2756\u2726\u2727❖]+|\d+(?:\.\d+)*[.)]?|[a-zA-Z][.)])\s*")
        IS_CODE = re.compile(r"^\s*(?:#|>>>|def\b|class\b|import\b|from\b|try:|except\b|finally:|while\b|for\b|with\b|if\b|elif\b|else:|print\(|assert\b|[a-z_][a-z0-9_]*\s*=\s*(?:\d+|['\"\[{(]|[a-z_][a-z0-9_.]*\()|\w+\.\w+\()")
        IS_MODE = re.compile(r"^(?:[rwax]\+?|[tb])\s*:", re.I)
        VERBS = {
            'is', 'are', 'was', 'were', 'has', 'have', 'can', 'will', 'does', 'occur', 'occurs',
            'contains', 'supports', 'performs', 'takes', 'provides', 'uses', 'runs', 'maps', 'translates',
            'identifies', 'defines', 'extends', 'lets', 'enables', 'allows', 'stores', 'delivers',
            'retrieves', 'connects', 'controls', 'bridges', 'maintains', 'converts', 'handles', 'establishes'
        }

        def is_heading(line: str) -> bool:
            l = line.strip()
            if l.endswith((".", "!", "?", ";")):
                return False
            if re.match(r"^(?:unit|chapter|section|part|module)\s+[ivx\d]+(?:\s*[:\-]|$)", l, re.I):
                return len(l.split()) <= 10
            if "=" in l or ":" in l:
                return False
            words = [w.lower() for w in re.findall(r"\b\w+\b", l)]
            if 1 <= len(words) <= 6 and not any(v in words for v in VERBS):
                return True
            return False

        def unwrap_chunk_lines(ctext: str) -> list[str]:
            raw_lines = [l.strip() for l in ctext.splitlines() if l.strip()]
            unwrapped: list[str] = []
            for rl in raw_lines:
                if re.search(r"\b[A-Z]{1,4}\d{2,4}[A-Z]{1,4}\d{2,4}\b", rl, re.I):
                    continue
                if re.search(r"\b(?:prepared by|department of|kpriet|course code|lecture notes|syllabus)\b", rl, re.I):
                    continue
                if re.search(r"^(?:unit\s+[ivx\d]+|chapter\s+\d+|section\s+\d+)\s*[:\-]?\s*(?:overview|introduction)?\s*$", rl, re.I):
                    continue

                is_bullet = bool(IS_BULLET.search(rl))
                is_code = bool(IS_CODE.match(rl))
                is_mode = bool(IS_MODE.match(rl))
                clean_l = IS_BULLET.sub("", rl).strip()
                if not clean_l:
                    continue

                if is_code or is_mode or is_heading(clean_l) or re.match(r"^(?:Ex:|Syntax:|Output:)", clean_l, re.I):
                    unwrapped.append(clean_l)
                elif is_bullet:
                    unwrapped.append(clean_l)
                elif unwrapped and not is_code and not is_heading(unwrapped[-1]) and not unwrapped[-1].endswith((".", "!", "?", ":", ";")) and not IS_CODE.match(unwrapped[-1]):
                    unwrapped[-1] += " " + clean_l
                else:
                    unwrapped.append(clean_l)
            return unwrapped


        if matches and len(matches) >= 1:
            candidates: list[dict[str, Any]] = []

            is_dataviz = (target_comp.lower() == "data visualization" or "data visualization" in target_topic.lower())

            for cid, page_str, topic_str, ctext in matches:
                p_num = int(page_str)
                unwrapped = unwrap_chunk_lines(ctext)
                sentences = []
                for u in unwrapped:
                    if is_heading(u):
                        continue
                    for seg in re.split(r"(?<=[.?!])\s+", u):
                        if len(seg.strip()) >= 20:
                            sentences.append(seg.strip())

                if is_dataviz:
                    # 1. Bar Chart Superiority
                    s_bar = next((s for s in sentences if "bar chart" in s.lower() and ("superior" in s.lower() or "common axis" in s.lower())), None)
                    if s_bar and _is_complete_proposition(s_bar):
                        candidates.append({
                            "concept": "Bar chart",
                            "question": "What makes a bar chart superior to a pie chart for visual comparison?",
                            "correct": "Using categorical lengths along a common axis provides superior visual comparison",
                            "explanation": f"According to source documentation: '{s_bar.strip()}'.",
                            "source_quote": s_bar.strip(),
                            "distractors": [
                                "Displaying segments as rotational angles inside a circular perimeter",
                                "Projecting categories into three-dimensional oblique perspective views",
                                "Grouping observations into variable-width non-linear frequency intervals"
                            ],
                            "cid": cid,
                            "page": p_num,
                            "family": "CHART_PURPOSE"
                        })

                    # 2. Optimal Standard for Multiple Categories
                    s_opt = next((s for s in sentences if re.search(r"\bmore than five (?:discrete )?categories\b", s, re.I) and re.search(r"\bbar charts? are the optimal standard\b", s, re.I)), None)
                    if s_opt and _is_complete_proposition(s_opt):
                        candidates.append({
                            "concept": "Optimal chart standard",
                            "question": "Which chart is the optimal standard when comparing values across more than five discrete categories?",
                            "correct": "Horizontal or vertical bar charts as the optimal standard",
                            "explanation": f"According to source documentation: '{s_opt.strip()}'.",
                            "source_quote": s_opt.strip(),
                            "distractors": [
                                "Multi-slice pie charts with radial percentage labels",
                                "Three-dimensional exploded donut charts with tilted perspective",
                                "Bivariate scatter plots with quadratic regression contours"
                            ],
                            "cid": cid,
                            "page": p_num,
                            "family": "CHART_PURPOSE"
                        })

                    # 3. Purpose of Data Visualization Tools & Definition
                    s_defn = next((s for s in sentences if "data visualization is the graphical representation" in s.lower()), None)
                    if s_defn and _is_complete_proposition(s_defn):
                        candidates.append({
                            "concept": "Data visualization",
                            "question": "What is data visualization defined as in statistical analysis?",
                            "correct": "The graphical representation of information and statistical data",
                            "explanation": f"According to source documentation: '{s_defn.strip()}'.",
                            "source_quote": s_defn.strip(),
                            "distractors": [
                                "The manual compilation of administrative survey ledgers into tabular registries",
                                "The algorithmic interpolation of missing longitudinal sample data points",
                                "The mathematical normalization of raw microdata distributions into standard scores"
                            ],
                            "cid": cid,
                            "page": p_num,
                            "family": "DISCIPLINE_FIELD"
                        })

                    s_viz = next((s for s in sentences if "visualization tools provide" in s.lower() or ("accessible way" in s.lower() and "trends" in s.lower())), None)
                    if s_viz and _is_complete_proposition(s_viz):
                        candidates.append({
                            "concept": "Visualization tools benefit",
                            "question": "What primary benefit do data visualization tools provide in official data analysis?",
                            "correct": "An accessible way to see and understand trends, outliers, and patterns in official data",
                            "explanation": f"According to source documentation: '{s_viz.strip()}'.",
                            "source_quote": s_viz.strip(),
                            "distractors": [
                                "Replacing empirical census registries with synthetic algorithmic microdata",
                                "Converting continuous measurement variables into non-standard categorical codes",
                                "Eliminating the need to document sampling weights and confidence intervals"
                            ],
                            "cid": cid,
                            "page": p_num,
                            "family": "DISCIPLINE_FIELD"
                        })

                    # 4. Common Zero Baseline
                    s_base = next((s for s in sentences if "zero baseline" in s.lower()), None)
                    if s_base and _is_complete_proposition(s_base):
                        candidates.append({
                            "concept": "Zero baseline",
                            "question": "Why should bars in a chart start from a common zero baseline?",
                            "correct": "To prevent misleading visual exaggeration of differences between groups",
                            "explanation": f"According to source documentation: '{s_base.strip()}'.",
                            "source_quote": s_base.strip(),
                            "distractors": [
                                "To ensure that color saturation remains constant across print resolutions",
                                "To convert discrete categorical tallies into continuous normal distributions",
                                "To force bar widths to expand proportionally with sample size"
                            ],
                            "cid": cid,
                            "page": p_num,
                            "family": "VISUALIZATION_PURPOSE"
                        })

                    # 5. Pie Chart Perception Limitations
                    s_pie_disc = next((s for s in sentences if "pie chart" in s.lower() and any(w in s.lower() for w in ["poor at judging", "relative angles", "angles are harder", "discouraged"])), None)
                    if s_pie_disc and _is_complete_proposition(s_pie_disc):
                        candidates.append({
                            "concept": "Pie chart",
                            "question": "Why are pie charts generally discouraged when presenting more than five categories?",
                            "correct": "Human visual perception is poor at judging relative angles and slice area",
                            "explanation": f"According to source documentation: '{s_pie_disc.strip()}'.",
                            "source_quote": s_pie_disc.strip(),
                            "distractors": [
                                "Circular coordinates inherently invert positive and negative numerical values",
                                "Pie charts cannot be exported into standard vector graphic formats",
                                "Survey sampling weights cannot mathematically sum to 100 percent in circular form"
                            ],
                            "cid": cid,
                            "page": p_num,
                            "family": "CHART_PURPOSE"
                        })
                    else:
                        s_pie_100 = next((s for s in sentences if "pie chart" in s.lower() and ("100 percent" in s.lower() or "acceptable only" in s.lower() or "proportional component" in s.lower())), None)
                        if s_pie_100 and _is_complete_proposition(s_pie_100):
                            candidates.append({
                                "concept": "Pie chart",
                                "question": "Under what condition is a pie chart acceptable for data presentation?",
                                "correct": "When displaying proportional component shares summing to exactly 100 percent",
                                "explanation": f"According to source documentation: '{s_pie_100.strip()}'.",
                                "source_quote": s_pie_100.strip(),
                                "distractors": [
                                    "When comparing discrete values across more than ten distinct groups",
                                    "When tracking continuous longitudinal trends across sequential time points",
                                    "When mapping multi-dimensional geospatial coordinate paths"
                                ],
                                "cid": cid,
                                "page": p_num,
                                "family": "CHART_PURPOSE"
                            })

                    # 6. Histograms Structural Distinction (Adjacent Bins) & Continuous Data
                    s_hist_nogaps = next((s for s in sentences if "histogram" in s.lower() and "no gaps" in s.lower()), None)
                    if s_hist_nogaps and _is_complete_proposition(s_hist_nogaps):
                        candidates.append({
                            "concept": "Histogram",
                            "question": "What structural feature distinguishes a histogram from a categorical bar chart?",
                            "correct": "Histograms have continuous adjacent bins with no gaps between them",
                            "explanation": f"According to source documentation: '{s_hist_nogaps.strip()}'.",
                            "source_quote": s_hist_nogaps.strip(),
                            "distractors": [
                                "Histograms separate discrete qualitative categories with uniform white space gaps",
                                "Histograms plot cumulative percentages as pie sectors along circular angles",
                                "Histograms map bivariate coordinate pairs onto an oblique three-dimensional grid"
                            ],
                            "cid": cid,
                            "page": p_num,
                            "family": "CHART_PURPOSE"
                        })
                    else:
                        s_hist_cont = next((s for s in sentences if "histogram" in s.lower() and any(w in s.lower() for w in ["continuous variable", "continuous numeric", "adjacent bins"])), None)
                        if s_hist_cont and _is_complete_proposition(s_hist_cont):
                            c_ans = "The distribution, spread, central tendency, and skewness of continuous numeric data" if ("spread" in s_hist_cont.lower() or "skewness" in s_hist_cont.lower()) else "The frequency distribution of a continuous variable grouped into adjacent bins"
                            candidates.append({
                                "concept": "Histogram",
                                "question": "Which type of data is a histogram best suited to display?",
                                "correct": c_ans,
                                "explanation": f"According to source documentation: '{s_hist_cont.strip()}'.",
                                "source_quote": s_hist_cont.strip(),
                                "distractors": [
                                    "Discrete hierarchical organizational structures across administrative units",
                                    "Geographic spatial boundaries of regional census enumeration districts",
                                    "Bivariate correlation coefficients between two independent nominal factors"
                                ],
                                "cid": cid,
                                "page": p_num,
                                "family": "CHART_PURPOSE"
                            })

                    # 7. Scatter Plot Bivariate Relationship
                    s_scat = next((s for s in sentences if "scatter" in s.lower() and any(w in s.lower() for w in ["cartesian", "correlation", "clusters between two variables"])), None)
                    if s_scat and _is_complete_proposition(s_scat):
                        candidates.append({
                            "concept": "Scatter plot",
                            "question": "What primary statistical relationship is displayed using a scatter plot?",
                            "correct": "Bivariate observations revealing correlation, trends, and clusters between two variables",
                            "explanation": f"According to source documentation: '{s_scat.strip()}'.",
                            "source_quote": s_scat.strip(),
                            "distractors": [
                                "Hierarchical institutional reporting workflows and operational dependencies",
                                "Frequency counts of a single nominal categorical factor across administrative districts",
                                "Proportional percentage shares summing strictly to 100 percent of a whole"
                            ],
                            "cid": cid,
                            "page": p_num,
                            "family": "CHART_PURPOSE"
                        })

                    # 8. 3D Perspective Distortion
                    s_3d = next((s for s in sentences if ("3d" in s.lower() or "three-dimensional" in s.lower()) and any(w in s.lower() for w in ["distortion", "misleading", "perspective"])), None)
                    if s_3d and _is_complete_proposition(s_3d):
                        candidates.append({
                            "concept": "3D perspective",
                            "question": "Why can three-dimensional perspective charts be misleading in official data presentations?",
                            "correct": "Perspective angles introduce visual distortion that misrepresents proportional data values",
                            "explanation": f"According to source documentation: '{s_3d.strip()}'.",
                            "source_quote": s_3d.strip(),
                            "distractors": [
                                "Three-dimensional rendering algorithms cannot display high-contrast color palettes",
                                "Official graphic software cannot compute volumetric data points",
                                "Perspective views prevent statistical charts from being exported into vector format"
                            ],
                            "cid": cid,
                            "page": p_num,
                            "family": "CHART_PURPOSE"
                        })

                    # 9. Gestalt Principles in Statistical Graphics
                    s_gest = next((s for s in sentences if "gestalt" in s.lower() and any(w in s.lower() for w in ["visual grouping", "cognitive load", "proximity", "similarity", "clarity"])), None)
                    if s_gest and _is_complete_proposition(s_gest):
                        candidates.append({
                            "concept": "Gestalt principles",
                            "question": "What is the primary benefit of applying Gestalt principles to statistical graphics?",
                            "correct": "Improves statistical chart clarity and reduces cognitive load" if "clarity" in s_gest.lower() else "Facilitating immediate visual hierarchy and reducing cognitive load for decision-makers",
                            "explanation": f"According to source documentation: '{s_gest.strip()}'.",
                            "source_quote": s_gest.strip(),
                            "distractors": [
                                "Automating data cleaning and outlier imputation during survey ingest",
                                "Standardizing survey sample size calculations across regional strata",
                                "Eliminating the need to label coordinate axes and reference periods"
                            ],
                            "cid": cid,
                            "page": p_num,
                            "family": "CHART_PURPOSE"
                        })

                    # 10. Publication Integrity & Mandatory Elements
                    s_integ = next((s for s in sentences if ("publication integrity" in s.lower() or "integrity in official graphics" in s.lower() or "mandatory" in s.lower()) and any(w in s.lower() for w in ["citing", "units", "sources", "reference period", "must include", "zero baseline"])), None)
                    if s_integ and _is_complete_proposition(s_integ):
                        if "reference period" in s_integ.lower() or "citing" in s_integ.lower():
                            integ_ans = "Explicitly citing data sources, reference periods, and units of measurement"
                        else:
                            integ_ans = "Honest zero baselines, explicit units of measure, and source citations"
                        candidates.append({
                            "concept": "Publication integrity",
                            "question": "Which practice is mandatory for maintaining publication integrity in official statistical charts?",
                            "correct": integ_ans,
                            "explanation": f"According to source documentation: '{s_integ.strip()}'.",
                            "source_quote": s_integ.strip(),
                            "distractors": [
                                "Applying decorative drop shadows and perspective tilt to enhance reader engagement",
                                "Excluding non-response error notes to present a clean visual layout",
                                "Scaling axes dynamically to highlight minor differences regardless of baseline"
                            ],
                            "cid": cid,
                            "page": p_num,
                            "family": "VISUALIZATION_PURPOSE"
                        })

                    # 11. Truncating Vertical Axis
                    s_trunc = next((s for s in sentences if "truncat" in s.lower() and "axis" in s.lower()), None)
                    if s_trunc and _is_complete_proposition(s_trunc):
                        candidates.append({
                            "concept": "Vertical axis truncation",
                            "question": "What is the primary risk of truncating the vertical axis on a statistical chart?",
                            "correct": "It distorts the visual proportion of differences between categories" if "distort" in s_trunc.lower() else "It magnifies small fluctuations and misleads readers about the scale of change",
                            "explanation": f"According to source documentation: '{s_trunc.strip()}'.",
                            "source_quote": s_trunc.strip(),
                            "distractors": [
                                "It causes the graphic file size to exceed official publication thresholds",
                                "It reverses the chronological order of longitudinal survey observations",
                                "It converts parametric test statistics into non-parametric ordinal ranks"
                            ],
                            "cid": cid,
                            "page": p_num,
                            "family": "VISUALIZATION_PURPOSE"
                        })

                def _clean_source_quote(quote: str) -> str:
                    q = re.sub(r"\s*(?:Ex:|Syntax:|Output:)?\s*[:\-,;]?\s*$", "", quote.strip()).strip()
                    if not q.endswith((".", "!", "?")):
                        q += "."
                    return q

                # -------------------------------------------------------------
                # Domain-Generic Technical Matchers on unwrapped lines
                # -------------------------------------------------------------
                for u in unwrapped:
                    clean_line = _clean_source_quote(u)

                    # 1.1 Purpose / Function: "X is used to Y"
                    m_used = re.search(r"(?:^|(?<=[.?!;]))\s*(?:The\s+)?([A-Za-z0-9()_\-][A-Za-z0-9\s()_\-]{1,33}?)\s+(?:in\s+Python\s+)?is\s+used\s+to\s+([^.?!;]{20,130})", u, re.I)
                    if m_used:
                        term = m_used.group(1).strip()
                        action = m_used.group(2).strip().rstrip(".,; ")
                        term = re.sub(r"^.*(?:Block|Handling Exceptions|Exceptions)\s+", "", term, flags=re.I).strip()
                        if _is_valid_concept(term) and _is_complete_proposition(action) and not any(term.lower().startswith(w) for w in ["this", "that", "it", "which", "there", "here"]):
                            q_term = term.lower()
                            c_concept = _sanitize_concept(term).title()
                            ans_text = f"To {action}" if not action.lower().startswith("to ") else action
                            prop_quote = _clean_source_quote(m_used.group(0))
                            candidates.append({
                                "concept": c_concept,
                                "question": f"What is the primary purpose of the {q_term} in Python?" if any(w in q_term for w in ["block", "function", "statement", "clause", "method"]) else f"What is the primary purpose of {q_term} in Python?",
                                "correct": ans_text.capitalize(),
                                "explanation": f"According to source documentation: '{prop_quote}'.",
                                "source_quote": prop_quote,
                                "distractors": [],
                                "cid": cid,
                                "page": p_num,
                                "family": "PURPOSE_FUNCTION"
                            })

                    # 1.2 Behavior / Rule: "X is always executed Y"
                    m_always = re.search(r"(?:^|(?<=[.?!;]))\s*(?:In\s+Python,\s+)?(?:the\s+)?([A-Za-z0-9()_\-][A-Za-z0-9\s()_\-]{1,33}?)\s+is\s+always\s+executed\s+([^.?!;]{20,130})", u, re.I)
                    if m_always:
                        term = m_always.group(1).strip()
                        action = m_always.group(2).strip().rstrip(".,; ")
                        if _is_valid_concept(term) and _is_complete_proposition(action):
                            c_concept = _sanitize_concept(term).title()
                            prop_quote = _clean_source_quote(m_always.group(0))
                            candidates.append({
                                "concept": c_concept,
                                "question": f"How does the {term.lower()} behave in Python?",
                                "correct": f"Always executed {action}",
                                "explanation": f"According to source documentation: '{prop_quote}'.",
                                "source_quote": prop_quote,
                                "distractors": [],
                                "cid": cid,
                                "page": p_num,
                                "family": "BEHAVIOR_RULE"
                            })

                    # 1.3 Occurrence / Cause: "X occur(s) when Y"
                    m_occurs = re.search(r"(?:^|(?<=[.?!;]))\s*([A-Za-z0-9()_\-][A-Za-z0-9\s()_\-]{1,33}?)\s+occur(?:s)?\s+when\s+([^.?!;\n]{18,130})", u, re.I)
                    if m_occurs:
                        term = m_occurs.group(1).strip()
                        cond_raw = m_occurs.group(2).strip().rstrip(".,; ")
                        cond = re.split(r"(?<=\w)\s+(?:This|The|Here|When|If|In)\b", cond_raw)[0].strip()
                        if _is_valid_concept(term) and _is_complete_proposition(cond) and not any(term.lower().startswith(w) for w in ["this", "that", "it", "which", "there", "here"]):
                            c_concept = _sanitize_concept(term).title()
                            prop_quote = _clean_source_quote(f"{term} occurs when {cond}")
                            candidates.append({
                                "concept": c_concept,
                                "question": f"When do {term.lower()} occur in Python?",
                                "correct": f"When {cond}",
                                "explanation": f"According to source documentation: '{prop_quote}'.",
                                "source_quote": prop_quote,
                                "distractors": [],
                                "cid": cid,
                                "page": p_num,
                                "family": "OCCURRENCE_CAUSE"
                            })

                    # 1.4 Functionality / Operations: "X in python performs functions such as Y"
                    m_perf = re.search(r"(?:^|(?<=[.?!;]))\s*([A-Za-z0-9()_\-][A-Za-z0-9\s()_\-]{1,33}?)\s+in\s+python\s+performs\s+functions\s+such\s+as\s+([^.?!;]{20,130})", u, re.I)
                    if m_perf:
                        term = m_perf.group(1).strip()
                        fns = m_perf.group(2).strip().rstrip(".,; ")
                        if _is_valid_concept(term) and _is_complete_proposition(fns):
                            c_concept = _sanitize_concept(term).title()
                            prop_quote = _clean_source_quote(m_perf.group(0))
                            candidates.append({
                                "concept": c_concept,
                                "question": f"What functions are performed by {term.lower()} in Python?",
                                "correct": f"Performing functions such as {fns}",
                                "explanation": f"According to source documentation: '{prop_quote}'.",
                                "source_quote": prop_quote,
                                "distractors": [],
                                "cid": cid,
                                "page": p_num,
                                "family": "FUNCTIONALITY"
                            })

                    # 1.5 Termination: "The X command/function terminates Y"
                    m_term = re.search(r"(?:^|(?<=[.?!;]))\s*The\s+([A-Za-z0-9()_\-][A-Za-z0-9\s()_\-]{1,33}?)\s+(?:command|function|statement|method)\s+terminates\s+([^.?!;]{20,130})", u, re.I)
                    if m_term:
                        term = m_term.group(1).strip()
                        outcome = m_term.group(2).strip().rstrip(".,; ")
                        if _is_valid_concept(term) and _is_complete_proposition(outcome):
                            c_concept = _sanitize_concept(term).title()
                            prop_quote = _clean_source_quote(m_term.group(0))
                            candidates.append({
                                "concept": c_concept,
                                "question": f"What is the primary effect of calling {term.lower()} in Python?",
                                "correct": f"Terminates {outcome}",
                                "explanation": f"According to source documentation: '{prop_quote}'.",
                                "source_quote": prop_quote,
                                "distractors": [],
                                "cid": cid,
                                "page": p_num,
                                "family": "PURPOSE_FUNCTION"
                            })

                    # 1.6 Modes: "mode: description"
                    m_mode = re.search(r"^([rwax]\+?)\s*:\s*(?:[A-Za-z\s\-]+[.\-])?\s*([^.?!;\n]{20,130})", u, re.I)
                    if m_mode:
                        mode_key = m_mode.group(1).strip()
                        mode_desc = m_mode.group(2).strip().rstrip(".,; ")
                        if _is_complete_proposition(mode_desc):
                            mode_names = {"r": "Read mode ('r')", "w": "Write mode ('w')", "a": "Append mode ('a')", "x": "Create mode ('x')", "r+": "Read and write mode ('r+')", "w+": "Write and read mode ('w+')", "a+": "Append and read mode ('a+')"}
                            cand_name = mode_names.get(mode_key.lower(), f"Mode '{mode_key}'")
                            prop_quote = _clean_source_quote(f"{mode_key}: {mode_desc}")
                            candidates.append({
                                "concept": cand_name,
                                "question": f"What is the function of {cand_name.lower()} in Python file handling?",
                                "correct": mode_desc.capitalize(),
                                "explanation": f"According to source documentation: '{prop_quote}'.",
                                "source_quote": prop_quote,
                                "distractors": [],
                                "cid": cid,
                                "page": p_num,
                                "family": "MODE_SPECIFICATION"
                            })

                    # 1.7 Capabilities: "X allows us to Y"
                    m_allow = re.search(r"(?:^|(?<=[.?!;]))\s*([A-Za-z0-9()_\-][A-Za-z0-9\s()_\-]{1,33}?)\s+allow(?:s)?\s+(?:us\s+)?to\s+([^.?!;]{20,130})", u, re.I)
                    if m_allow:
                        term = m_allow.group(1).strip()
                        action = m_allow.group(2).strip().rstrip(".,; ")
                        if _is_valid_concept(term) and _is_complete_proposition(action) and not any(term.lower().startswith(w) for w in ["this", "that", "it", "which", "there", "here"]):
                            c_concept = _sanitize_concept(term).title()
                            prop_quote = _clean_source_quote(m_allow.group(0))
                            candidates.append({
                                "concept": c_concept,
                                "question": f"What capability is provided by {term.lower()} in Python?",
                                "correct": f"Allows us to {action}",
                                "explanation": f"According to source documentation: '{prop_quote}'.",
                                "source_quote": prop_quote,
                                "distractors": [],
                                "cid": cid,
                                "page": p_num,
                                "family": "CAPABILITY"
                            })

                    # 1.8 Conditional execution: "optional else keyword with the try statement is used"
                    if re.search(r"\boptional\s+else\s+keyword\s+with\s+the\s+try\s+statement\s+is\s+used\b", u, re.I):
                        candidates.append({
                            "concept": "Try with else clause",
                            "question": "When is the optional else clause executed in Python exception handling?",
                            "correct": "When the code block inside the try statement runs without any errors",
                            "explanation": "According to source documentation: 'optional else keyword with the try statement is used when code inside try runs without errors'.",
                            "source_quote": u.strip(),
                            "distractors": [],
                            "cid": cid,
                            "page": p_num,
                            "family": "BEHAVIOR_RULE"
                        })

                    # 1.9 Inbuilt open() function
                    if re.search(r"\binbuilt\s+function\s+open\(\)\s+is\s+used\b", u, re.I):
                        candidates.append({
                            "concept": "open() function",
                            "question": "What is the primary purpose of Python's inbuilt open() function?",
                            "correct": "To open a file and specify the access mode before performing operations",
                            "explanation": "According to source documentation: 'Python inbuilt function open() is used at time of opening to specify mode'.",
                            "source_quote": u.strip(),
                            "distractors": [],
                            "cid": cid,
                            "page": p_num,
                            "family": "PURPOSE_FUNCTION"
                        })

                    # 1.10 Program error termination
                    if re.search(r"\bprogram terminates as soon as it encounters an error\b", u, re.I):
                        candidates.append({
                            "concept": "Error termination",
                            "question": "What occurs when a Python program encounters an unhandled error?",
                            "correct": "The program terminates immediately as soon as it encounters an error",
                            "explanation": f"According to source documentation: '{u.strip()}'.",
                            "source_quote": u.strip(),
                            "distractors": [],
                            "cid": cid,
                            "page": p_num,
                            "family": "BEHAVIOR_RULE"
                        })

                    # 1.11 Assertion error exception
                    if re.search(r"\b(?:condition turns out to be false|throw an assertion error)\b", u, re.I):
                        candidates.append({
                            "concept": "Assertion Error exception",
                            "question": "Which exception is raised when an assert condition evaluates to False in Python?",
                            "correct": "An Assertion Error exception is thrown to halt execution",
                            "explanation": f"According to source documentation: '{u.strip()}'.",
                            "source_quote": u.strip(),
                            "distractors": [],
                            "cid": cid,
                            "page": p_num,
                            "family": "OCCURRENCE_CAUSE"
                        })

                    # 1.12 Response of except statement
                    if re.search(r"\bcode that follows the except statement is the program's response\b", u, re.I):
                        candidates.append({
                            "concept": "Except statement response",
                            "question": "What is the role of code following an except statement in Python?",
                            "correct": "It executes as the program's response to any exceptions in the preceding try clause",
                            "explanation": f"According to source documentation: '{u.strip()}'.",
                            "source_quote": u.strip(),
                            "distractors": [],
                            "cid": cid,
                            "page": p_num,
                            "family": "BEHAVIOR_RULE"
                        })

                    # 1.13 Except block dependency
                    if re.search(r"\bexcept block cannot be used without the try block\b", u, re.I):
                        candidates.append({
                            "concept": "Except block dependency",
                            "question": "Can an except block be used without an accompanying try block in Python?",
                            "correct": "The except block cannot be used without the try block",
                            "explanation": f"According to source documentation: '{u.strip()}'.",
                            "source_quote": u.strip(),
                            "distractors": [],
                            "cid": cid,
                            "page": p_num,
                            "family": "BEHAVIOR_RULE"
                        })

                    # 1.14 Except block skipped when no exception
                    if re.search(r"\bexcept block is skipped\b", u, re.I):
                        candidates.append({
                            "concept": "Except block skipping",
                            "question": "What happens to the except block if no exception is generated in the try block?",
                            "correct": "The except block is skipped when no exception occurs",
                            "explanation": f"According to source documentation: '{u.strip()}'.",
                            "source_quote": u.strip(),
                            "distractors": [],
                            "cid": cid,
                            "page": p_num,
                            "family": "BEHAVIOR_RULE"
                        })

                    # 1.15 Single finally block limit
                    if re.search(r"\bthere can be only one finally block\b", u, re.I):
                        candidates.append({
                            "concept": "Finally block limit",
                            "question": "How many finally blocks can be associated with a single try block in Python?",
                            "correct": "For each try block, there can be only one finally block",
                            "explanation": f"According to source documentation: '{u.strip()}'.",
                            "source_quote": u.strip(),
                            "distractors": [],
                            "cid": cid,
                            "page": p_num,
                            "family": "BEHAVIOR_RULE"
                        })

                    # 1.16 Standard sequence of file operations
                    if re.search(r"\bfile operation takes place in the order\b", u, re.I):
                        order_match = re.search(r"(?:In python )?file operation takes place in the order[^\n.]*(?:\n|\s+)*1\.[^\n.]*(?:\n|\s+)*2\.[^\n.]*(?:\n|\s+)*3\.[^\n.]*", ctext, re.I)
                        order_quote = " ".join(order_match.group(0).split()) if order_match else u.strip()
                        candidates.append({
                            "concept": "File operation order",
                            "question": "What is the standard sequence of file operations in Python?",
                            "correct": "Open a file, read or write (perform operation), and close the file",
                            "explanation": f"According to source documentation: '{order_quote}'.",
                            "source_quote": order_quote,
                            "distractors": [],
                            "cid": cid,
                            "page": p_num,
                            "family": "BEHAVIOR_RULE"
                        })

                    # 1.17 Parameters of open()
                    if re.search(r"\btakes two parameters\s+filename,\s*mode\b", u, re.I):
                        candidates.append({
                            "concept": "open() parameters",
                            "question": "Which parameters are accepted by Python's inbuilt open() function?",
                            "correct": "Takes two parameters filename and mode",
                            "explanation": f"According to source documentation: '{u.strip()}'.",
                            "source_quote": u.strip(),
                            "distractors": [],
                            "cid": cid,
                            "page": p_num,
                            "family": "MODE_SPECIFICATION"
                        })

                    # 1.18 split() function on whitespace
                    if re.search(r"\bsplits the variable when space is encountered\b", u, re.I):
                        candidates.append({
                            "concept": "split() method",
                            "question": "By default, when does Python's split() function split a string during file handling?",
                            "correct": "Splits the string whenever whitespace or space is encountered",
                            "explanation": f"According to source documentation: '{u.strip()}'.",
                            "source_quote": u.strip(),
                            "distractors": [],
                            "cid": cid,
                            "page": p_num,
                            "family": "FUNCTIONALITY"
                        })

                    # 1.19 try...finally for safe file closure
                    if re.search(r"\bfile will be closed even if an exception occurs\b", u, re.I):
                        candidates.append({
                            "concept": "File closure with finally",
                            "question": "Why is a try...finally block recommended for file operations in Python?",
                            "correct": "To ensure that the file is safely closed even if an exception occurs",
                            "explanation": f"According to source documentation: '{u.strip()}'.",
                            "source_quote": u.strip(),
                            "distractors": [],
                            "cid": cid,
                            "page": p_num,
                            "family": "BEHAVIOR_RULE"
                        })

                # Concept Extraction: Pattern A (Term: Definition), Pattern B (Equative 'Term = Def'), Pattern C (Term [qualifier] is/verb Def), Pattern D (Every/Each Declarative), Pattern E (Pipe Table 'Concept | Definition')
                scan_units = list(unwrapped)
                for unit in scan_units:
                    # Pattern E: Pipe-delimited glossary/table rows extracted from DOCX/PDF tables (e.g. "DNS | Translates domain names to IP addresses")
                    if "|" in unit and not re.search(r"\b(?:Step\s+\d|GATE|Answer:|Find\s+|Problem)\b", unit, re.I):
                        pipe_parts = [p.strip() for p in unit.split("|") if p.strip()]
                        if len(pipe_parts) >= 2:
                            start_i = 1 if pipe_parts[0].isdigit() and len(pipe_parts) >= 3 else 0
                            if start_i + 1 < len(pipe_parts):
                                raw_term = re.sub(r"^(?:What\s+is\s+|Define\s+|List\s+)", "", pipe_parts[start_i], flags=re.I).rstrip("? ").strip()
                                raw_defn = pipe_parts[start_i + 1].strip()
                                if _is_valid_concept(raw_term) and _is_valid_definition(raw_defn):
                                    term = _sanitize_concept(raw_term)
                                    defn = raw_defn.strip().rstrip(".,; ")
                                    prop_quote = _clean_source_quote(f"{pipe_parts[start_i]} | {defn}")
                                    candidates.append({
                                        "concept": term,
                                        "question": f"What is {term}?",
                                        "correct": defn[0].upper() + defn[1:] if len(defn) > 1 else defn,
                                        "explanation": f"According to source documentation: '{prop_quote}'.",
                                        "source_quote": prop_quote,
                                        "distractors": [],
                                        "cid": cid,
                                        "page": p_num,
                                        "family": "DEFINITION"
                                    })

                    # Pattern B: "Concept = definition" (e.g. "Sockets = IP address + port number, uniquely identifying an application endpoint.")
                    for m_eq in re.finditer(r"(?:^|(?<=[.?!;]))\s*([A-Z][A-Za-z0-9\s/\-]{1,35}?)\s*=\s*([A-Za-z0-9][^.\n]{18,160})(?:[.?!]|$)", unit):
                        raw_term = m_eq.group(1).strip()
                        raw_defn = m_eq.group(2).strip()
                        if _is_valid_concept(raw_term) and _is_valid_definition(raw_defn):
                            term = _sanitize_concept(raw_term)
                            defn = raw_defn.strip().rstrip(".,; ")
                            prop_quote = _clean_source_quote(m_eq.group(0))
                            candidates.append({
                                "concept": term,
                                "question": f"How is {term} defined in the source material?",
                                "correct": defn[0].upper() + defn[1:] if len(defn) > 1 else defn,
                                "explanation": f"According to source documentation: '{prop_quote}'.",
                                "source_quote": prop_quote,
                                "distractors": [],
                                "cid": cid,
                                "page": p_num,
                                "family": "DEFINITION"
                            })

                    for m_col in re.finditer(r"(?:^|(?<=[.?!;]))\s*([A-Z][A-Za-z0-9\s/\-]{1,35}(?:\s*\([^)]{1,30}\))?):\s*([A-Za-z][^.?!;\n]{18,150})[.?!;]?", unit):
                        raw_term = m_col.group(1).strip()
                        raw_defn = re.sub(r"\s*Data Communication and Networks\s*\|.*$", "", m_col.group(2).strip()).strip()
                        if _is_valid_concept(raw_term) and _is_valid_definition(raw_defn):
                            term = _sanitize_concept(raw_term)
                            defn = raw_defn.strip().rstrip(".,; ")
                            if is_dataviz and term.lower() in {"temporal", "geospatial", "hierarchical", "multidimensional"}:
                                q_stem = f"Which characteristic best describes {term.lower()} visualization?"
                                c_ans = defn.capitalize()
                                dists = [d for d in VISUALIZATION_CATEGORY_DISTRACTORS if d.lower() != c_ans.lower()][:3]
                                family = "VISUALIZATION_CATEGORY"
                            elif is_dataviz and re.search(r"\b(?:chart|map|plot|graph|diagram|table)\b", term, re.I):
                                if term.lower() == "tree maps":
                                    q_stem = "What is the primary structural characteristic of tree maps?"
                                    c_ans = "Hierarchical data is visualized as nested rectangular areas"
                                    dists = [
                                        "Linear observations are plotted as continuous adjacent frequency bins",
                                        "Bivariate coordinate points are scattered across cartesian axes",
                                        "Rotational circular wedges represent proportional percentages of a whole"
                                    ]
                                elif term.lower() == "table":
                                    q_stem = "What is the defining structural characteristic of a table?"
                                    c_ans = "A set of numerical figures or information displayed in rows and columns"
                                    dists = [
                                        "A circular diagram where categories are represented as angular pie slices",
                                        "A coordinate grid where continuous values are grouped into adjacent frequency bins",
                                        "A geographic overlay where regional boundaries are shaded by data values"
                                    ]
                                elif term.lower() in {"heat map", "heat maps"}:
                                    q_stem = "What is a heat map primarily used for?"
                                    c_ans = "Displaying cell values using a gradient color scale from low to high intensity"
                                    dists = [d for d in CHART_PURPOSE_DISTRACTORS if d.lower() != c_ans.lower()][:3]
                                elif term.lower() in {"graph", "graphs"}:
                                    q_stem = "What is the primary structural characteristic of a graph?"
                                    c_ans = "A diagram of points, lines, segments, or curves representing relationships between variables"
                                    dists = [
                                        "A set of numerical figures or information displayed in rows and columns",
                                        "A circular diagram where categories are represented as angular pie slices",
                                        "A coordinate grid where continuous values are grouped into adjacent frequency bins"
                                    ]
                                elif term.lower() in {"pictogram chart", "pictogram"}:
                                    q_stem = "What is a pictogram chart primarily used for?"
                                    c_ans = "Conveying quantitative counts using proportional icons and visual symbols"
                                    dists = [d for d in CHART_PURPOSE_DISTRACTORS if d.lower() != c_ans.lower()][:3]
                                else:
                                    q_stem = f"What is a {term.lower()} primarily used for?" if not term.lower().startswith("a ") else f"What is {term.lower()} primarily used for?"
                                    c_ans = defn.capitalize()
                                    dists = [d for d in CHART_PURPOSE_DISTRACTORS if d.lower() != defn.lower()][:3]
                                family = "CHART_PURPOSE"
                            elif is_dataviz and term.lower() == "infographic":
                                q_stem = "What is the defining characteristic of an infographic?"
                                c_ans = "A combination of visual imagery and explanatory text representing complex data"
                                dists = [
                                    "A set of numerical figures or information displayed in rows and columns",
                                    "A circular diagram where categories are represented as angular pie slices",
                                    "A coordinate grid where continuous values are grouped into adjacent frequency bins"
                                ]
                                family = "CHART_PURPOSE"
                            elif is_dataviz and term.lower() == "interactive data visualizations":
                                q_stem = "What is the primary benefit of interactive data visualizations?"
                                c_ans = "Providing an intuitive interface for exploring and creating data graphics dynamically"
                                dists = [d for d in VISUALIZATION_CATEGORY_DISTRACTORS if d.lower() != c_ans.lower()][:3]
                                family = "VISUALIZATION_CATEGORY"
                            elif is_dataviz and term.lower() in {"predictive visualization", "inferential visualization"}:
                                q_stem = f"What is the primary analytical focus of {term.lower()}?"
                                c_ans = defn.capitalize()
                                dists = [
                                    "Displaying cell values using a gradient color scale from low to high intensity",
                                    "Illustrating sequential task durations, dependencies, and project milestone timelines",
                                    "Mapping geographic movement of information or objects between spatial coordinates"
                                ]
                                family = "CHART_PURPOSE"
                            elif is_dataviz and (re.search(r"\b(?:quantitative data|continuous|discrete|numerical)\b", defn, re.I) or "data" in term.lower()):
                                q_stem = f"Which characteristic best describes {term.lower()}?"
                                c_ans = "Represents quantitative measurable amounts such as height, weight, and age" if "numerical" in term.lower() else defn.capitalize()
                                dists = [d for d in DATA_TYPE_DISTRACTORS if d.lower() != c_ans.lower()][:3]
                                family = "DATA_TYPES"
                            elif re.search(r"\b(?:sampling|survey|census|imputation|error|estimator)\b", term, re.I):
                                if "versus" in term.lower() or "vs" in term.lower():
                                    q_stem = f"Which statement correctly distinguishes {term.lower()}?"
                                else:
                                    q_stem = f"What is the defining characteristic of {term}?"
                                c_ans = defn[0].upper() + defn[1:] if len(defn) > 1 else defn
                                dists = [d for d in SAMPLING_METHOD_DISTRACTORS if term.lower() not in d.lower() and d.lower() not in c_ans.lower() and c_ans.lower() not in d.lower()][:3]
                                family = "STATISTICAL_SAMPLING"
                            else:
                                q_stem = f"What is the defining characteristic of {term}?"
                                c_ans = defn[0].upper() + defn[1:] if len(defn) > 1 else defn
                                dists = []
                                family = "GENERAL"

                            candidates.append({
                                "concept": term,
                                "question": q_stem,
                                "correct": c_ans,
                                "explanation": f"According to source documentation: '{term}: {defn}'.",
                                "source_quote": m_col.group(0).strip(),
                                "distractors": dists,
                                "cid": cid,
                                "page": p_num,
                                "family": family
                            })

                    for m_is in re.finditer(r"(?:^|(?<=[.?!;]))\s*(?:The\s+|A\s+|An\s+)?([A-Z][A-Za-z0-9\s/\-]{1,30}(?:\s*\([^)]{1,30}\))?)\s+(?:is\s+(?:\b(?:a|an|the|also\s+known\s+as|defined\s+as)\b)?\s*|are\s+(?:\b(?:a|an|the)\b)?\s*|was\s+created\s+to\s+|refers\s+to\s+|relies\s+on\s+|displays?\s+|uses?\s+|provides?\s+|runs?\s+|operates?\s+|translates?\s+|maps?\s+|manages?\s+|handles?\s+|supports?\s+|establishes?\s+|identifies?\s+|defines?\s+|extends?\s+|lets?\s+|enables?\s+|allows?\s+|stores?\s+|delivers?\s+|retrieves?\s+|connects?\s+|controls?\s+|bridges?\s+|maintains?\s+|converts?\s+)([^.?!;\n]{18,150})[.?!;]?", unit):
                        raw_term = m_is.group(1).strip()
                        raw_defn = m_is.group(2).strip()
                        if _is_valid_concept(raw_term) and _is_valid_definition(raw_defn):
                            term = _sanitize_concept(raw_term)
                            defn = raw_defn.strip().rstrip(".,; ")

                            if term.lower() == "data science":
                                q_stem = "What is the primary purpose of data science?"
                                c_ans = "Analysing raw data using statistics and machine learning to draw conclusions"
                                dists = [
                                    "Designing physical silicon semiconductor chips and transistor circuitry",
                                    "Drafting administrative personnel policies and legal compliance agreements",
                                    "Managing building facilities maintenance and physical office logistics"
                                ]
                                family = "DISCIPLINE_FIELD"
                            elif term.lower() in {"data visualization", "visualization"}:
                                if "graphical representation" in defn.lower() or "convert" in defn.lower():
                                    q_stem = "What is the primary definition of data visualization?"
                                    c_ans = defn.capitalize()
                                elif "good if" in defn.lower() or ("clear" in defn.lower() and "meaning" in defn.lower()):
                                    q_stem = "What is a key requirement for effective data visualization?"
                                    c_ans = defn.capitalize()
                                else:
                                    q_stem = "What does the term 'data visualization' refer to in statistical analysis?"
                                    c_ans = defn.capitalize()
                                dists = [
                                    "Replacing empirical census records with unverified algorithmic estimates",
                                    "Eliminating standard coordinate labels and reference period documentation",
                                    "Converting continuous numeric metrics into non-standard proprietary codes"
                                ]
                                family = "DISCIPLINE_FIELD"
                            elif re.search(r"\b(?:tool|platform|software|app|library)\b", defn, re.I) or "created to" in unit or term.lower() in {"tableau", "vizhub"}:
                                q_stem = f"What is {term} primarily used for?"
                                if "deliver courses" in defn.lower() and "open-source" in defn.lower():
                                    c_ans = "Hosting open-source code examples and delivering data visualization courses"
                                elif "dashboard" in defn.lower() and "create graphs" in defn.lower():
                                    c_ans = "Creating interactive data dashboards, graphs, charts, and maps"
                                else:
                                    c_ans = defn[0].upper() + defn[1:] if len(defn) > 1 else defn
                                dists = [d for d in SOFTWARE_TOOL_DISTRACTORS if d.lower() != c_ans.lower()][:3]
                                family = "SOFTWARE_TOOLS"
                            elif is_dataviz and (re.search(r"\b(?:graphical representation|chart|diagram|visualization technique|displays?\s+bars|displays?\s+cells|displays?\s+icons)\b", defn, re.I) or re.search(r"\b(?:chart|map|plot|graph|diagram)\b", term, re.I)):
                                q_stem = f"What is a {term.lower()} primarily used for?" if not term.lower().startswith("a ") else f"What is {term.lower()} primarily used for?"
                                if "icons or symbols" in defn.lower():
                                    c_ans = "Uses icons or symbols to convey quantitative information"
                                elif "displays cells" in defn.lower():
                                    c_ans = "Displaying cell values using a gradient color scale from low to high intensity"
                                elif "displays bars" in defn.lower() and "waterfall" in term.lower():
                                    c_ans = "Showing cumulative positive and negative value contributions to an initial total"
                                elif "dots to represent" in defn.lower() or "scatter" in term.lower():
                                    q_stem = "What is the primary visual feature of a scatter plot?"
                                    c_ans = "Plotting coordinate dots to represent individual data points"
                                else:
                                    c_ans = defn.capitalize()
                                dists = [d for d in CHART_PURPOSE_DISTRACTORS if d.lower() != defn.lower()][:3]
                                family = "CHART_PURPOSE"
                            elif term.lower() == "categorical data":
                                q_stem = "Which characteristic best describes categorical data?"
                                if "represents groups" in defn.lower() or "groups" in defn.lower():
                                    c_ans = defn.capitalize()
                                else:
                                    c_ans = "Represents qualitative groups that can be sorted into distinct named categories"
                                dists = [
                                    "Represents quantitative continuous measurements along an infinite real number scale",
                                    "Represents sequential time-series intervals with strictly linear chronology",
                                    "Represents geospatial polygon coordinates with topographic elevation attributes"
                                ]
                                family = "DATA_TYPES"
                            elif term.lower() == "numerical data":
                                q_stem = "Which characteristic best describes numerical data?"
                                c_ans = "Represents quantitative measurable amounts such as height, weight, and age"
                                dists = [d for d in DATA_TYPE_DISTRACTORS if d.lower() != c_ans.lower()][:3]
                                family = "DATA_TYPES"
                            elif is_dataviz and re.search(r"\b(?:data where|measurable|quantitative|qualitative)\b", defn, re.I):
                                q_stem = f"Which characteristic best describes {term.lower()}?"
                                c_ans = defn.capitalize()
                                dists = [d for d in DATA_TYPE_DISTRACTORS if d.lower() != c_ans.lower()][:3]
                                family = "DATA_TYPES"
                            else:
                                q_stem = f"What does {term} represent or describe?"
                                c_ans = defn[0].upper() + defn[1:] if len(defn) > 1 else defn
                                dists = []
                                family = "DEFINITION"

                            candidates.append({
                                "concept": term,
                                "question": q_stem,
                                "correct": c_ans,
                                "explanation": f"According to official documentation: '{m_is.group(0).strip()}'.",
                                "source_quote": _clean_source_quote(m_is.group(0)),
                                "distractors": dists,
                                "cid": cid,
                                "page": p_num,
                                "family": family
                            })

                    # Pattern D: Quantified / declarative factual propositions ("Every resource has a unique URI...", "Each packet contains...")
                    for m_decl in re.finditer(r"(?:^|(?<=[.?!;]))\s*(?:Every|Each)\s+([A-Za-z][A-Za-z0-9\s/\-]{2,28}?)\s+(has|have|uses|contains|requires|maintains|carries|receives|sends)\s+([^.?!;\n]{16,140})[.?!;]?", unit):
                        raw_subj = m_decl.group(1).strip()
                        verb_w = m_decl.group(2).strip().lower()
                        raw_obj = m_decl.group(3).strip().rstrip(".,; ")
                        if _is_valid_concept(raw_subj) and _is_valid_definition(raw_obj):
                            subj = _sanitize_concept(raw_subj)
                            prop_quote = _clean_source_quote(m_decl.group(0))
                            ans_clause = f"{verb_w.capitalize()} {raw_obj}"
                            candidates.append({
                                "concept": subj,
                                "question": f"What structural or functional requirement applies to every {subj.lower()}?",
                                "correct": ans_clause,
                                "explanation": f"According to source documentation: '{prop_quote}'.",
                                "source_quote": prop_quote,
                                "distractors": [],
                                "cid": cid,
                                "page": p_num,
                                "family": "DEFINITION"
                            })

            # Strict Source Grounding Pre-Validation
            # Discard any candidate whose quote is invalid/truncated or whose answer lacks >=40% overlap
            chunk_texts_map = {cid: ctext for cid, _, _, ctext in matches}
            raw_candidates_count = len(candidates)
            grounded_candidates: list[dict[str, Any]] = [
                c for c in candidates
                if _is_grounded_candidate(c, chunk_texts_map.get(c.get("cid", ""), ""))
            ]
            candidates = grounded_candidates

            # Semantic Proposition Deduplication across candidates (Bug 3B)
            # Ensure no two candidates share the same underlying proposition or overlapping concepts
            cand_pool: list[dict[str, Any]] = []
            cand_signatures: list[tuple[str, set[str], set[str], str]] = []  # (concept_norm, ans_tokens, q_tokens, cid)

            for c in candidates:
                if not _is_valid_concept(c["concept"]):
                    continue
                cn = c["concept"].lower().strip()
                ans_tokens = set(re.findall(r"\b\w{3,}\b", c["correct"].lower())) - PROCEDURAL_WORDS - QUESTION_STOPWORDS - {"over", "under", "running", "based", "using", "into", "from", "with", "that", "this"}
                q_tokens = set(re.findall(r"\b\w{3,}\b", c["question"].lower())) - PROCEDURAL_WORDS - QUESTION_STOPWORDS
                cid = c["cid"]

                # Check against existing accepted candidates
                is_duplicate = False
                for ex_cn, ex_ans, ex_q, ex_cid in cand_signatures:
                    # 1. Exact concept or concept substring / superset (e.g. 'raise' vs 'raising an exception raise')
                    if cn == ex_cn or (len(cn) >= 4 and len(ex_cn) >= 4 and (cn in ex_cn or ex_cn in cn)):
                        is_duplicate = True
                        break
                    # 2. Same chunk with high answer token overlap (same source proposition on slide)
                    if cid == ex_cid and ans_tokens and ex_ans:
                        ans_overlap = len(ans_tokens & ex_ans) / max(1, min(len(ans_tokens), len(ex_ans)))
                        if ans_overlap >= 0.70:
                            is_duplicate = True
                            break
                    # 3. High question token overlap (asking the same question)
                    if q_tokens and ex_q:
                        q_overlap = len(q_tokens & ex_q) / max(1, min(len(q_tokens), len(ex_q)))
                        if q_overlap >= 0.75:
                            is_duplicate = True
                            break

                if not is_duplicate:
                    cand_pool.append(c)
                    cand_signatures.append((cn, ans_tokens, q_tokens, cid))

            # Document-Local Semantic Distractor Assignment Pass
            COMPATIBLE_TYPES = {
                "PURPOSE_FUNCTION": ["FUNCTIONALITY", "CAPABILITY", "MODE_SPECIFICATION", "BEHAVIOR_RULE", "DEFINITION"],
                "FUNCTIONALITY": ["PURPOSE_FUNCTION", "CAPABILITY", "MODE_SPECIFICATION", "DEFINITION"],
                "CAPABILITY": ["PURPOSE_FUNCTION", "FUNCTIONALITY", "MODE_SPECIFICATION", "DEFINITION"],
                "BEHAVIOR_RULE": ["OCCURRENCE_CAUSE", "PURPOSE_FUNCTION", "DEFINITION"],
                "OCCURRENCE_CAUSE": ["BEHAVIOR_RULE", "PURPOSE_FUNCTION", "DEFINITION"],
                "MODE_SPECIFICATION": ["PURPOSE_FUNCTION", "CAPABILITY", "FUNCTIONALITY"],
                "DEFINITION": ["GENERAL", "PURPOSE_FUNCTION", "FUNCTIONALITY", "CAPABILITY", "BEHAVIOR_RULE"],
                "GENERAL": ["DEFINITION", "PURPOSE_FUNCTION", "CAPABILITY", "FUNCTIONALITY", "BEHAVIOR_RULE"]
            }

            propositions_pool = []
            for c in cand_pool:
                cor = c["correct"].strip()
                if _is_complete_proposition(cor):
                    propositions_pool.append({
                        "concept": c["concept"].strip().lower(),
                        "correct": cor,
                        "family": c.get("family", "GENERAL")
                    })

            for c in cand_pool:
                existing_dists = [d.lower() for d in c.get("distractors", [])]
                if len(existing_dists) >= 3:
                    continue

                c_ans = c["correct"].strip().lower()
                c_concept = c["concept"].strip().lower()
                c_fam = c.get("family", "GENERAL")

                if c_fam == "MODE_SPECIFICATION":
                    pool_modes = [
                        p["correct"] for p in propositions_pool
                        if p["family"] == "MODE_SPECIFICATION"
                        and p["concept"] != c_concept
                        and p["correct"].strip().lower() != c_ans
                    ]
                    other_pool = [
                        p["correct"] for p in propositions_pool
                        if p["concept"] != c_concept
                        and p["correct"].strip().lower() != c_ans
                        and p["correct"] not in pool_modes
                    ]
                    combined_pool = pool_modes + other_pool
                else:
                    pool_same = [
                        p["correct"] for p in propositions_pool
                        if p["concept"] != c_concept
                        and p["correct"].strip().lower() != c_ans
                        and p["correct"].strip().lower() not in existing_dists
                        and p["family"] == c_fam
                        and c_concept not in p["correct"].lower()
                        and p["concept"] not in c_ans
                    ]

                    comp_families = COMPATIBLE_TYPES.get(c_fam, [])
                    pool_comp = [
                        p["correct"] for p in propositions_pool
                        if p["concept"] != c_concept
                        and p["correct"].strip().lower() != c_ans
                        and p["correct"].strip().lower() not in existing_dists
                        and p["family"] in comp_families
                        and p["correct"] not in pool_same
                        and c_concept not in p["correct"].lower()
                        and p["concept"] not in c_ans
                    ]

                    pool_other = [
                        p["correct"] for p in propositions_pool
                        if p["concept"] != c_concept
                        and p["correct"].strip().lower() != c_ans
                        and p["correct"].strip().lower() not in existing_dists
                        and p["correct"] not in pool_same
                        and p["correct"] not in pool_comp
                        and c_concept not in p["correct"].lower()
                        and p["concept"] not in c_ans
                    ]
                    combined_pool = pool_same + pool_comp + pool_other

                if is_dataviz:
                    combined_pool += [d for d in CHART_PURPOSE_DISTRACTORS if d.lower() != c_ans and d.lower() not in existing_dists]

                distinct_dists = list(c.get("distractors", []))
                for d in combined_pool:
                    if d.lower() != c_ans and d.lower() not in [x.lower() for x in distinct_dists]:
                        d_words = set(d.lower().split())
                        ans_words = set(c_ans.split())
                        overlap = len(d_words & ans_words) / max(1, min(len(d_words), len(ans_words)))
                        if overlap < 0.75:
                            distinct_dists.append(d)
                    if len(distinct_dists) == 3:
                        break

                c["distractors"] = distinct_dists

            candidates = cand_pool

            # Quality Gate & Deduplication
            unique_candidates: list[dict[str, Any]] = []
            seen_concepts: set[str] = set()
            for c in candidates:
                cn = c["concept"].lower()
                if cn not in seen_concepts and len(c.get("distractors", [])) >= 3:
                    if not _is_valid_concept(c["concept"]):
                        continue
                    if not c["question"].endswith("?") or len(c["question"]) < 20:
                        continue
                    if re.search(r"\b[A-Z]{1,4}\d{2,4}\b", c["question"], re.I):
                        continue
                    if any(re.search(r"\b[A-Z]{1,4}\d{2,4}\b", opt, re.I) for opt in [c["correct"]] + c["distractors"][:3]):
                        continue
                    if any(frag in c["question"].lower() for frag in ["make easier", "better question", "most common", "discover unknown"]):
                        continue
                    if any(any(frag in opt.lower() for frag in ["make easier", "better question", "most common", "discover unknown"]) for opt in [c["correct"]] + c["distractors"][:3]):
                        continue
                    # Cross-concept validation
                    if any(is_cross_concept_distractor(c["question"], opt, c.get("concept", "")) for opt in c["distractors"][:3]):
                        continue
                    if len(set([c["correct"]] + c["distractors"][:3])) != 4:
                        continue
                    seen_concepts.add(cn)
                    unique_candidates.append(c)

            if unique_candidates:
                # Exclude previously served questions if enough unused candidates exist
                norm_excluded = {re.sub(r"[^\w\s]", "", q.lower()).strip() for q in excluded_set}
                excluded_word_sets = [set(re.findall(r"\b\w{3,}\b", q.lower())) - PROCEDURAL_WORDS - QUESTION_STOPWORDS for q in excluded_set]

                def is_candidate_excluded(c: dict[str, Any]) -> bool:
                    q_raw = c["question"].strip().lower()
                    if q_raw in excluded_set:
                        return True
                    q_norm = re.sub(r"[^\w\s]", "", q_raw).strip()
                    if q_norm in norm_excluded:
                        return True
                    q_words = set(re.findall(r"\b\w{3,}\b", q_raw)) - PROCEDURAL_WORDS - QUESTION_STOPWORDS
                    c_tokens = set(re.findall(r"\b\w{3,}\b", c["concept"].lower())) - PROCEDURAL_WORDS - QUESTION_STOPWORDS
                    for ex_w in excluded_word_sets:
                        if q_words and ex_w and len(q_words & ex_w) / max(1, min(len(q_words), len(ex_w))) >= 0.75:
                            return True
                        if c_tokens and ex_w and len(c_tokens & ex_w) / max(1, min(len(c_tokens), len(ex_w))) >= 0.75:
                            return True
                    return False

                unused_candidates = [c for c in unique_candidates if not is_candidate_excluded(c)]
                # Provide a buffer of candidates so QuizService can validate alternatives if needed
                cand_buffer_count = max(target_count * 2, min(len(unused_candidates), target_count + 5))
                if len(unused_candidates) >= target_count:
                    selected_concepts = unused_candidates[:cand_buffer_count]
                else:
                    selected_concepts = list(unused_candidates)
                    selected_norms = {re.sub(r"[^\w\s]", "", c["question"].lower()).strip() for c in selected_concepts}
                    for c in unique_candidates:
                        if len(selected_concepts) >= cand_buffer_count:
                            break
                        qn = re.sub(r"[^\w\s]", "", c["question"].lower()).strip()
                        if qn not in selected_norms:
                            selected_norms.add(qn)
                            selected_concepts.append(c)

                # Diagnostic logging per user requirement
                num_fresh = min(len(selected_concepts), len(unused_candidates))
                num_recycled = max(0, len(selected_concepts) - len(unused_candidates))
                logger.info(
                    f"[QUIZ_DIAGNOSTIC] target_topic='{target_topic}' | "
                    f"excluded_count={len(excluded_set)} | "
                    f"raw_candidates={raw_candidates_count} | "
                    f"grounded_candidates={len(grounded_candidates)} | "
                    f"unique_candidates={len(unique_candidates)} | "
                    f"unused_candidates={len(unused_candidates)} | "
                    f"selected_fresh={num_fresh} | "
                    f"selected_recycled={num_recycled}"
                )

                dynamic_questions: list[dict[str, Any]] = []
                offset = len(excluded_set) % 4
                for qi, item in enumerate(selected_concepts):
                    target_pos = (qi * 3 + offset + 2) % 4
                    opts: list[Optional[str]] = [None, None, None, None]
                    opts[target_pos] = item["correct"]
                    other_pos = [p for p in range(4) if p != target_pos]
                    for p, d in zip(other_pos, item["distractors"][:3]):
                        opts[p] = d

                    dynamic_questions.append({
                        "question_id": f"QUIZ-Q{qi + 1:02d}",
                        "question": item["question"],
                        "options": opts,
                        "correct_option": target_pos,
                        "difficulty": "medium",
                        "competency": target_comp,
                        "topic": item.get("concept", target_topic),
                        "explanation": item["explanation"],
                        "source_chunk_ids": [item["cid"]],
                        "page_or_slide": item["page"],
                        "source_quote": item["source_quote"]
                    })

                if dynamic_questions:
                    return {"questions": dynamic_questions}

        # Never fabricate canned fallback MCQs or provenance when grounded candidates cannot be built
        return {"questions": []}

    def _mock_ai_feedback(self, prompt: str) -> dict[str, Any]:
        """Returns structured qualitative feedback on quiz performance derived dynamically from performance data."""
        data: dict[str, Any] = {}
        try:
            m = re.search(r"(\{[\s\S]*\"accuracy_percent\"[\s\S]*?\})\s*(?:\n\nRequirements|\Z)", prompt)
            if m:
                data = json.loads(m.group(1))
            else:
                m2 = re.search(r"(\{[\s\S]*\})", prompt)
                if m2:
                    data = json.loads(m2.group(1))
        except Exception:
            pass

        score_str = data.get("score", "0/5")
        accuracy_percent = float(data.get("accuracy_percent", 0.0))
        topic_scores = data.get("topic_scores", {})
        correct_questions = data.get("correct_questions", [])
        incorrect_questions = data.get("incorrect_questions", [])

        # Strengths: derived ONLY from mastered topics (>= 70%) or correct questions
        strengths: list[str] = []
        for topic, acc in topic_scores.items():
            if acc >= 70.0:
                strengths.append(f"Demonstrated solid mastery in {topic} ({acc:.0f}% accuracy).")

        if not strengths:
            for cq in correct_questions:
                top = cq.get("topic", "")
                q_stem = cq.get("question", "")
                label = f"Accurate comprehension of {top} principles" if top else "Correctly answered concept question"
                if q_stem:
                    label += f": '{q_stem[:60]}...'" if len(q_stem) > 60 else f": '{q_stem}'"
                if label not in strengths:
                    strengths.append(label)

        if not strengths:
            strengths.append("Completed the diagnostic evaluation and identified priority areas for foundational study.")

        # Weaknesses: derived strictly from missed questions
        weaknesses: list[str] = []
        for iq in incorrect_questions:
            top = iq.get("topic", "")
            q_stem = iq.get("question", "")
            w_msg = f"Review needed on {top}" if top else "Review needed on concept"
            if q_stem:
                w_msg += f": '{q_stem[:65]}...'" if len(q_stem) > 65 else f": '{q_stem}'"
            if w_msg not in weaknesses:
                weaknesses.append(w_msg)

        if not weaknesses:
            weaknesses.append("No critical concept gaps identified on this assessment; ready for advanced coursework.")

        # Topics needing practice
        topics_needing_practice: list[str] = []
        for iq in incorrect_questions:
            top = iq.get("topic", "")
            if top and top not in topics_needing_practice:
                topics_needing_practice.append(top)
        for t, acc in topic_scores.items():
            if acc < 70.0 and t not in topics_needing_practice:
                topics_needing_practice.append(t)

        if not topics_needing_practice:
            topics_needing_practice = ["Advanced practical exercises and multi-chart reporting"]

        # Honest summary reflecting actual score and accuracy
        if accuracy_percent < 50.0:
            summary = (
                f"You scored {score_str} ({accuracy_percent:.0f}% accuracy). "
                f"Key foundational concepts in {', '.join(topics_needing_practice[:2]) if topics_needing_practice else 'the topic'} require immediate reinforcement before advancing."
            )
            suggested_next_step = f"Review foundational study material for {', '.join(topics_needing_practice[:2])} before attempting re-assessment."
        elif accuracy_percent < 80.0:
            summary = (
                f"You achieved {score_str} ({accuracy_percent:.0f}% accuracy). "
                f"Solid comprehension shown in mastered topics, with targeted review recommended in {', '.join(topics_needing_practice[:2])}."
            )
            suggested_next_step = "Proceed to the intermediate course 'Statistical Charts and Graphs for MoSPI Publications' to apply these visualization techniques."
        else:
            summary = (
                f"Outstanding performance: {score_str} ({accuracy_percent:.0f}% accuracy). "
                f"You demonstrated strong mastery of the evaluated visualization principles."
            )
            suggested_next_step = "Proceed to advanced statistical visualization coursework and practical casework."

        return {
            "strengths": strengths[:3],
            "weaknesses": weaknesses[:3],
            "topics_needing_practice": topics_needing_practice[:3],
            "suggested_next_step": suggested_next_step,
            "summary": summary
        }


def get_llm_provider(provider_type: Optional[str] = None) -> LLMProvider:
    """Factory function returning active LLM provider based on application configuration or explicit parameter."""
    ptype = (provider_type or settings.LLM_PROVIDER).lower().strip()
    if ptype == "openai":
        return OpenAIProvider()
    elif ptype == "gemini":
        return GeminiProvider()
    elif ptype == "real":
        return RealLLMProvider()
    elif ptype == "mock":
        return MockLLMProvider()
    else:
        logger.warning(f"Unknown LLM_PROVIDER '{ptype}'. Defaulting to MockLLMProvider.")
        return MockLLMProvider()
