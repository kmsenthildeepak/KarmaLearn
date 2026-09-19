package com.karmalearn.dto.cycle;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import lombok.*;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CycleAppRequest {

    @NotBlank(message = "learnerId is required")
    private String learnerId;

    @Min(value = 1, message = "assessmentQuestionCount must be at least 1")
    @Max(value = 20, message = "assessmentQuestionCount must not exceed 20")
    @Builder.Default
    private Integer assessmentQuestionCount = 10;

    @Min(value = 1, message = "quizQuestionCount must be at least 1")
    @Max(value = 20, message = "quizQuestionCount must not exceed 20")
    @Builder.Default
    private Integer quizQuestionCount = 5;

    @Builder.Default
    private String demoDocument = "sample_docs/Introduction_to_Data_Visualization.pdf";

    @Builder.Default
    private String answerStrategy = "mixed";

    @Builder.Default
    private String quizAnswerStrategy = "perfect";
}
