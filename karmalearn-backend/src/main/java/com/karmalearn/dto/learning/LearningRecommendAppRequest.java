package com.karmalearn.dto.learning;

import jakarta.validation.constraints.NotBlank;
import lombok.*;
import java.util.List;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class LearningRecommendAppRequest {

    @NotBlank(message = "learnerId is required")
    private String learnerId;

    private String role;
    private String department;
    private Map<String, Double> gaps;
    private List<String> completedResourceIds;
    private Double preferredMaxDurationHours;
}
