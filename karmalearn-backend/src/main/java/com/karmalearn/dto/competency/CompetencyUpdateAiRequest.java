package com.karmalearn.dto.competency;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CompetencyUpdateAiRequest {

    @JsonProperty("learner_id")
    private String learnerId;

    private String competency;

    @JsonProperty("previous_score")
    private Double previousScore;

    @JsonProperty("quiz_accuracy")
    private Double quizAccuracy;

    @JsonProperty("question_difficulty")
    private String questionDifficulty;

    @JsonProperty("topic_coverage")
    private Double topicCoverage;

    @JsonProperty("question_count")
    private Integer questionCount;

    @JsonProperty("learning_activity")
    private String learningActivity;
}
