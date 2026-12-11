package com.karmalearn.dto.auth;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import lombok.*;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class RegisterRequest {

    @NotBlank(message = "Full name is required")
    @Size(min = 2, max = 120, message = "Full name must be between 2 and 120 characters")
    private String name;

    @NotBlank(message = "Username / email is required")
    @Email(message = "Please enter a valid email address")
    private String username;

    @NotBlank(message = "Password is required")
    @Size(min = 6, max = 100, message = "Password must be at least 6 characters")
    private String password;

    private String role;
    private String designation;
    private String department;

    @Min(value = 0, message = "Experience years must be 0 or greater")
    @Max(value = 50, message = "Experience years must be 50 or less")
    private Integer experienceYears;
}
