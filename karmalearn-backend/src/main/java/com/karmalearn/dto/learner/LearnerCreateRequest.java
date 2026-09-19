package com.karmalearn.dto.learner;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.*;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class LearnerCreateRequest {

    @NotBlank(message = "Learner ID cannot be blank")
    private String learnerId;

    @NotBlank(message = "Name cannot be blank")
    private String name;

    @NotBlank(message = "Designation cannot be blank")
    private String designation;

    @NotBlank(message = "Department cannot be blank")
    private String department;

    @NotNull(message = "Experience years cannot be null")
    private Integer experienceYears;
}
