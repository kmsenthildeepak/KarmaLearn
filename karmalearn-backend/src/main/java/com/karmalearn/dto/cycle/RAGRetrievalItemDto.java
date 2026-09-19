package com.karmalearn.dto.cycle;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class RAGRetrievalItemDto {

    @JsonProperty("chunk_id")
    private String chunkId;

    @JsonProperty("page_or_slide")
    private Integer pageOrSlide;

    @JsonProperty("similarity_score")
    private Double similarityScore;

    @JsonProperty("text_snippet")
    private String textSnippet;
}
