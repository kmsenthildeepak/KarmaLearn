package com.karmalearn.dto.learner;

import lombok.*;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class LearnerResponse {
    private String learnerId;
    private String name;
    private String designation;
    private String department;
    private Integer experienceYears;
    private String role;
    private String username;
    private Boolean profileCompleted;
    private Boolean assessmentCompleted;
    private Map<String, Double> competencies;
}
