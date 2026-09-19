package com.karmalearn.dto.document;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.List;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class DocumentAnalysisResponse {

    @JsonProperty("document_id")
    private String documentId;

    private String filename;

    @JsonProperty("file_type")
    private String fileType;

    @JsonProperty("file_size_bytes")
    private Long fileSizeBytes;

    @JsonProperty("page_or_slide_count")
    private Integer pageOrSlideCount;

    @JsonProperty("total_chunks")
    private Integer totalChunks;

    @JsonProperty("topics_detected")
    private List<String> topicsDetected;

    @JsonProperty("competency_mappings")
    private List<CompetencyMappingDto> competencyMappings;

    private String message;
}
