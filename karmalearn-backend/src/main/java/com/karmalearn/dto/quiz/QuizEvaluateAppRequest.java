package com.karmalearn.dto.quiz;

import jakarta.validation.constraints.NotEmpty;
import lombok.*;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class QuizEvaluateAppRequest {

    private String learnerId;

    @NotEmpty(message = "answers map cannot be empty")
    private Map<String, Integer> answers;
}
