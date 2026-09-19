package com.karmalearn.dto.competency;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
import java.util.List;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CompetencyAnalyzeResponse {

    private String role;

    @JsonProperty("is_demo_threshold")
    private Boolean isDemoThreshold;

    private String disclaimer;
    private List<CompetencyGapItemDto> gaps;

    @JsonProperty("priority_summary")
    private Map<String, List<String>> prioritySummary;

    @JsonProperty("ai_summary")
    private String aiSummary;
}
