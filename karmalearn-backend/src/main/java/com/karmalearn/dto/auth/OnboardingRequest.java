package com.karmalearn.dto.auth;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.*;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class OnboardingRequest {

    @NotBlank(message = "Role / Cadre is required")
    private String role;

    @NotBlank(message = "Designation is required")
    private String designation;

    @NotBlank(message = "Department / Division is required")
    private String department;

    @NotNull(message = "Years of experience is required")
    @Min(value = 0, message = "Years of experience must be 0 or greater")
    @Max(value = 50, message = "Years of experience must be 50 or less")
    private Integer experienceYears;
}
