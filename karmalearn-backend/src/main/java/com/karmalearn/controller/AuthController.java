package com.karmalearn.controller;

import com.karmalearn.dto.auth.LoginRequest;
import com.karmalearn.dto.auth.LoginResponse;
import com.karmalearn.dto.auth.RegisterRequest;
import com.karmalearn.entity.Learner;
import com.karmalearn.service.AuthRateLimiter;
import com.karmalearn.service.AuthService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api/auth")
@RequiredArgsConstructor
@Tag(name = "Authentication", description = "Endpoints for learner/admin JWT authentication, registration, and session management")
public class AuthController {

    private final AuthService authService;
    private final AuthRateLimiter authRateLimiter;

    @PostMapping("/login")
    @Operation(summary = "Learner Login", description = "Authenticates learner using username and password with BCrypt verification and issues signed JWT")
    public ResponseEntity<LoginResponse> login(
            @Valid @RequestBody LoginRequest request,
            HttpServletRequest httpRequest) {
        authRateLimiter.checkLimit("login:" + extractClientIp(httpRequest));
        LoginResponse response = authService.login(request);
        return ResponseEntity.ok(response);
    }

    @PostMapping("/admin/login")
    @Operation(summary = "Administrator Login", description = "Authenticates administrator credentials and issues ADMIN-scoped JWT")
    public ResponseEntity<LoginResponse> adminLogin(
            @Valid @RequestBody LoginRequest request,
            HttpServletRequest httpRequest) {
        authRateLimiter.checkLimit("admin-login:" + extractClientIp(httpRequest));
        LoginResponse response = authService.adminLogin(request);
        return ResponseEntity.ok(response);
    }

    @PostMapping("/register")
    @Operation(summary = "Learner Registration", description = "Registers a new learner account with BCrypt password hashing and issues signed JWT")
    public ResponseEntity<LoginResponse> register(
            @Valid @RequestBody RegisterRequest request,
            HttpServletRequest httpRequest) {
        authRateLimiter.checkLimit("register:" + extractClientIp(httpRequest));
        LoginResponse response = authService.register(request);
        return ResponseEntity.status(HttpStatus.CREATED).body(response);
    }

    private String extractClientIp(HttpServletRequest request) {
        String forwarded = request.getHeader("X-Forwarded-For");
        if (forwarded != null && !forwarded.isBlank()) {
            return forwarded.split(",")[0].trim();
        }
        return request.getRemoteAddr() != null ? request.getRemoteAddr() : "unknown";
    }

    @PostMapping("/logout")
    @Operation(summary = "Learner Logout", description = "Revokes active JWT session token")
    public ResponseEntity<Map<String, String>> logout(@RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.logout(authHeader);
        return ResponseEntity.ok(Map.of("message", "Logged out successfully"));
    }

    @GetMapping("/me")
    @Operation(summary = "Get Current Authenticated Session", description = "Verifies JWT and returns active session profile and completion state")
    public ResponseEntity<LoginResponse> me(@RequestHeader(value = "Authorization", required = false) String authHeader) {
        Learner learner = authService.getAuthenticatedLearner(authHeader);
        String token = authHeader != null && authHeader.startsWith("Bearer ")
                ? authHeader.substring(7).trim()
                : (authHeader != null ? authHeader.trim() : "");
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
