package com.karmalearn.dto.assessment;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import lombok.*;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class AssessmentGenerateAppRequest {

    @NotBlank(message = "learnerId is required")
    private String learnerId;

    @Min(value = 1, message = "questionCount must be at least 1")
    @Max(value = 20, message = "questionCount must not exceed 20")
    @Builder.Default
    private Integer questionCount = 10;
}
