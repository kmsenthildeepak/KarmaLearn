package com.karmalearn.dto.auth;

import lombok.*;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class LoginResponse {
    private boolean authenticated;
    private String token;
    private String learnerId;
    private String name;
    private String username;
    private String role;
    private String designation;
    private String department;
    private Integer experienceYears;
    private Boolean profileCompleted;
    private Boolean assessmentCompleted;
}
