package com.karmalearn.dto.assessment;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.List;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
@JsonIgnoreProperties(ignoreUnknown = true)
public class AssessmentEvaluateResponse {

    @JsonProperty("assessment_id")
    private String assessmentId;

    @JsonProperty("total_questions")
    private Integer totalQuestions;

    @JsonProperty("answered_count")
    private Integer answeredCount;

    @JsonProperty("unanswered_count")
    private Integer unansweredCount;

    @JsonProperty("correct_count")
    private Integer correctCount;

    @JsonProperty("incorrect_count")
    private Integer incorrectCount;

    @JsonProperty("total_score")
    private Double totalScore;

    @JsonProperty("max_score")
    private Double maxScore;

    @JsonProperty("accuracy_percent")
    private Double accuracyPercent;

    @JsonProperty("competency_scores")
    private Map<String, Double> competencyScores;

    @JsonProperty("difficulty_scores")
    private Map<String, Double> difficultyScores;

    @JsonProperty("question_results")
    private List<QuestionResultDto> questionResults;

    @JsonProperty("question_breakdown")
    public List<QuestionResultDto> getQuestionBreakdown() {
        return questionResults;
    }

    public void setQuestionBreakdown(List<QuestionResultDto> questionBreakdown) {
        if (this.questionResults == null) {
            this.questionResults = questionBreakdown;
        }
    }
}
