package com.karmalearn.dto.cycle;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CycleAiRequest {

    @JsonProperty("learner_id")
    private String learnerId;

    @JsonProperty("learner_name")
    private String learnerName;

    private String role;
    private String department;

    @JsonProperty("experience_years")
    private Integer experienceYears;

    @JsonProperty("current_competencies")
    private Map<String, Double> currentCompetencies;

    @JsonProperty("assessment_question_count")
    private Integer assessmentQuestionCount;

    @JsonProperty("quiz_question_count")
    private Integer quizQuestionCount;

    @JsonProperty("demo_document")
    private String demoDocument;

    @JsonProperty("answer_strategy")
    private String answerStrategy;

    @JsonProperty("quiz_answer_strategy")
    private String quizAnswerStrategy;
}
