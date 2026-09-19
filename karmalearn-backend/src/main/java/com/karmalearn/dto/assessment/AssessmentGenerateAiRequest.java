package com.karmalearn.dto.assessment;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class AssessmentGenerateAiRequest {

    private String role;
    private String designation;

    @JsonProperty("learner_id")
    private String learnerId;

    private String department;

    @JsonProperty("experience_years")
    private Integer experienceYears;

    @JsonProperty("current_competencies")
    private Map<String, Double> currentCompetencies;

    @JsonProperty("question_count")
    private Integer questionCount;
}
