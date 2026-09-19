package com.karmalearn.dto.quiz;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.List;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class QuizEvaluateAiRequest {

    @JsonProperty("quiz_id")
    private String quizId;

    @JsonProperty("learner_id")
    private String learnerId;

    @JsonProperty("previous_score")
    private Double previousScore;

    private Map<String, Integer> answers;

    private List<QuizMCQDto> questions;
}
