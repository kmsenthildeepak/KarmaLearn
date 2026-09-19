package com.karmalearn.dto.competency;

import jakarta.validation.constraints.NotBlank;
import lombok.*;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CompetencyAnalyzeAppRequest {

    @NotBlank(message = "learnerId is required")
    private String learnerId;

    private String role;
    private Map<String, Double> currentScores;
}
