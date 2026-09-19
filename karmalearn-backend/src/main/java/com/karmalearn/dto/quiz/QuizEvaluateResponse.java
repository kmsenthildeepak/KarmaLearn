package com.karmalearn.dto.quiz;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.karmalearn.dto.competency.CompetencyUpdateResponse;
import lombok.*;
import java.util.List;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class QuizEvaluateResponse {

    @JsonProperty("quiz_id")
    private String quizId;

    @JsonProperty("total_questions")
    private Integer totalQuestions;

    @JsonProperty("correct_count")
    private Integer correctCount;

    @JsonProperty("incorrect_count")
    private Integer incorrectCount;

    private Double score;

    @JsonProperty("accuracy_percent")
    private Double accuracyPercent;

    @JsonProperty("competency_scores")
    private Map<String, Double> competencyScores;

    @JsonProperty("topic_scores")
    private Map<String, Double> topicScores;

    @JsonProperty("difficulty_scores")
    private Map<String, Double> difficultyScores;

    private AIFeedbackDto feedback;

    @JsonProperty("question_breakdown")
    private List<QuizQuestionResultDto> questionBreakdown;

    @JsonProperty("competency_update")
    private CompetencyUpdateResponse competencyUpdate;
}
