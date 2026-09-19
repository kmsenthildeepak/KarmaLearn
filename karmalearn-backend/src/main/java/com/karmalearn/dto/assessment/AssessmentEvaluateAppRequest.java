package com.karmalearn.dto.assessment;

import jakarta.validation.constraints.NotEmpty;
import lombok.*;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class AssessmentEvaluateAppRequest {

    @NotEmpty(message = "answers map cannot be empty")
    private Map<String, Integer> answers;
}
