package com.karmalearn.dto.document;

import lombok.*;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class CompetencyMappingDto {
    private String competency;
    private Double confidence;
}
