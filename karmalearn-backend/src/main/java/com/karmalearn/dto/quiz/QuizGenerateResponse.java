package com.karmalearn.dto.quiz;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.List;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class QuizGenerateResponse {

    @JsonProperty("quiz_id")
    private String quizId;

    @JsonProperty("document_id")
    private String documentId;

    private String competency;
    private String topic;

    @JsonProperty("total_questions")
    private Integer totalQuestions;

    private List<QuizMCQDto> questions;
}
