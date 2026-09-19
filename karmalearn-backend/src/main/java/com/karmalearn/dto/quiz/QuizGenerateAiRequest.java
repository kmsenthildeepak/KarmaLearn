package com.karmalearn.dto.quiz;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.List;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class QuizGenerateAiRequest {

    @JsonProperty("document_id")
    private String documentId;

    private String topic;
    private String competency;
    private String difficulty;

    @JsonProperty("question_count")
    private Integer questionCount;

    @JsonProperty("excluded_questions")
    private List<String> excludedQuestions;

    @JsonProperty("learner_id")
    private String learnerId;
}

