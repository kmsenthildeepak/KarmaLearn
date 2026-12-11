package com.karmalearn.dto.quiz;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import lombok.*;
import java.util.List;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class QuizGenerateAppRequest {

    private String learnerId;

    @NotBlank(message = "documentId is required")
    private String documentId;

    @NotBlank(message = "topic is required")
    private String topic;

    @NotBlank(message = "competency is required")
    private String competency;

    @Builder.Default
    private String difficulty = "medium";

    @Min(value = 1, message = "questionCount must be at least 1")
    @Max(value = 20, message = "questionCount must not exceed 20")
    @Builder.Default
    private Integer questionCount = 5;

    private List<String> excludedQuestions;
}

