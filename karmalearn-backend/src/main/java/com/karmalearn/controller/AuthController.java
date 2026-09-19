package com.karmalearn.controller;

import com.karmalearn.dto.auth.LoginRequest;
import com.karmalearn.dto.auth.LoginResponse;
import com.karmalearn.entity.Learner;
import com.karmalearn.service.AuthService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api/auth")
@RequiredArgsConstructor
@Tag(name = "Authentication", description = "Endpoints for learner authentication and session management")
public class AuthController {

    private final AuthService authService;

    @PostMapping("/login")
    @Operation(summary = "Learner Login", description = "Authenticates learner using username and password with BCrypt hash verification")
    public ResponseEntity<LoginResponse> login(@Valid @RequestBody LoginRequest request) {
        LoginResponse response = authService.login(request);
        return ResponseEntity.ok(response);
    }

    @PostMapping("/logout")
    @Operation(summary = "Learner Logout", description = "Invalidates active session token")
    public ResponseEntity<Map<String, String>> logout(@RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.logout(authHeader);
        return ResponseEntity.ok(Map.of("message", "Logged out successfully"));
    }

    @GetMapping("/me")
    @Operation(summary = "Get Current Authenticated Learner", description = "Returns active session profile and completion state")
    public ResponseEntity<LoginResponse> me(@RequestHeader(value = "Authorization", required = false) String authHeader) {
        Learner learner = authService.getAuthenticatedLearner(authHeader);
        String token = authHeader.startsWith("Bearer ") ? authHeader.substring(7).trim() : authHeader.trim();
        LoginResponse response = LoginResponse.builder()
                .authenticated(true)
                .token(token)
                .learnerId(learner.getLearnerId())
                .name(learner.getName())
                .username(learner.getUsername())
                .role(learner.getRole())
                .designation(learner.getDesignation())
                .department(learner.getDepartment())
                .experienceYears(learner.getExperienceYears())
                .profileCompleted(Boolean.TRUE.equals(learner.getProfileCompleted()))
                .assessmentCompleted(Boolean.TRUE.equals(learner.getAssessmentCompleted()))
                .build();
        return ResponseEntity.ok(response);
    }
}
