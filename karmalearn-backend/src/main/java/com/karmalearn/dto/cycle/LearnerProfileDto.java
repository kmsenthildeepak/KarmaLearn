package com.karmalearn.dto.cycle;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class LearnerProfileDto {

    @JsonProperty("learner_id")
    private String learnerId;

    private String name;
    private String role;
    private String department;

    @JsonProperty("experience_years")
    private Integer experienceYears;

    @JsonProperty("current_competencies")
    private Map<String, Double> currentCompetencies;
}
