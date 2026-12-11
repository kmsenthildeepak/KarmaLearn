package com.karmalearn.dto.cycle;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.karmalearn.dto.assessment.AssessmentEvaluateResponse;
import com.karmalearn.dto.assessment.AssessmentResponse;
import com.karmalearn.dto.competency.CompetencyAnalyzeResponse;
import com.karmalearn.dto.competency.CompetencyUpdateResponse;
import com.karmalearn.dto.document.DocumentAnalysisResponse;
import com.karmalearn.dto.learning.LearningRecommendResponse;
import com.karmalearn.dto.quiz.AIFeedbackDto;
import com.karmalearn.dto.quiz.QuizEvaluateResponse;
import com.karmalearn.dto.quiz.QuizGenerateResponse;
import lombok.*;

import java.util.List;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CycleResponse {

    @JsonProperty("cycle_id")
    private String cycleId;

    @JsonProperty("learner_profile")
    private LearnerProfileDto learnerProfile;

    @JsonProperty("baseline_competencies")
    private Map<String, Double> baselineCompetencies;

    @JsonProperty("assessed_competencies")
    private Map<String, Double> assessedCompetencies;

    private AssessmentResponse assessment;

    @JsonProperty("assessment_result")
    private AssessmentEvaluateResponse assessmentResult;

    @JsonProperty("initial_competency_analysis")
    private CompetencyAnalyzeResponse initialCompetencyAnalysis;

    @JsonProperty("initial_learning_path")
    private LearningRecommendResponse initialLearningPath;

    @JsonProperty("selected_document")
    private String selectedDocument;

    @JsonProperty("document_analysis")
    private DocumentAnalysisResponse documentAnalysis;

    @JsonProperty("rag_retrieval")
    private List<RAGRetrievalItemDto> ragRetrieval;

    private QuizGenerateResponse quiz;

    @JsonProperty("quiz_result")
    private QuizEvaluateResponse quizResult;

    @JsonProperty("ai_feedback")
    private AIFeedbackDto aiFeedback;

    @JsonProperty("competency_update")
    private CompetencyUpdateResponse competencyUpdate;

    @JsonProperty("updated_competency_profile")
    private Map<String, Double> updatedCompetencyProfile;

    @JsonProperty("final_competency_analysis")
    private CompetencyAnalyzeResponse finalCompetencyAnalysis;

    @JsonProperty("updated_learning_path")
    private LearningRecommendResponse updatedLearningPath;

    @JsonProperty("cycle_summary")
    private String cycleSummary;

    @JsonProperty("cycle_status")
    private String cycleStatus;

    @JsonProperty("stage_records")
    private List<StageRecordDto> stageRecords;

    private Map<String, Double> timings;

    @JsonProperty("orchestration_metadata")
    private Map<String, Object> orchestrationMetadata;

    @JsonProperty("failed_stage")
    private String failedStage;

    @JsonProperty("error_message")
    private String errorMessage;
}
