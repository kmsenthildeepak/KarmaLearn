package com.karmalearn.controller;

import com.karmalearn.dto.learner.CompetencyProfileDto;
import com.karmalearn.dto.learner.LearnerCreateRequest;
import com.karmalearn.dto.learner.LearnerResponse;
import com.karmalearn.service.AuthService;
import com.karmalearn.service.LearnerService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/learners")
@Tag(name = "Learner Management", description = "Endpoints for managing government learners and competency profiles")
public class LearnerController {

    private final LearnerService learnerService;
    private final AuthService authService;

    public LearnerController(LearnerService learnerService, AuthService authService) {
        this.learnerService = learnerService;
        this.authService = authService;
    }

    @GetMapping("/{learnerId}")
    @Operation(summary = "Get learner profile", description = "Retrieves learner demographic and competency details from the database")
    public ResponseEntity<LearnerResponse> getLearner(
            @PathVariable String learnerId,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.validateLearnerReadAccess(authHeader, learnerId);
        LearnerResponse response = learnerService.getLearner(learnerId);
        return ResponseEntity.ok(response);
    }

    @PostMapping
    @Operation(summary = "Create a new learner", description = "Registers a new civil service learner with baseline parameters (Admin only)")
    public ResponseEntity<LearnerResponse> createLearner(
            @Valid @RequestBody LearnerCreateRequest request,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.validateAdminAccess(authHeader);
        LearnerResponse response = learnerService.createLearner(request);
        return ResponseEntity.status(HttpStatus.CREATED).body(response);
    }

    @GetMapping("/{learnerId}/competencies")
    @Operation(summary = "Get learner competencies", description = "Retrieves current assessed competency scores for the specified learner")
    public ResponseEntity<List<CompetencyProfileDto>> getLearnerCompetencies(
            @PathVariable String learnerId,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.validateLearnerReadAccess(authHeader, learnerId);
        List<CompetencyProfileDto> competencies = learnerService.getLearnerCompetencies(learnerId);
        return ResponseEntity.ok(competencies);
    }

    @PostMapping("/{learnerId}/onboarding")
    @Operation(summary = "Complete learner onboarding", description = "Submits role, designation, department, and initializes zero-baseline competencies")
    public ResponseEntity<LearnerResponse> completeOnboarding(
            @PathVariable String learnerId,
            @Valid @RequestBody com.karmalearn.dto.auth.OnboardingRequest request,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.validateLearnerMutationAccess(authHeader, learnerId);
        LearnerResponse response = learnerService.completeOnboarding(learnerId, request);
        return ResponseEntity.ok(response);
    }

    @GetMapping("/{learnerId}/history")
    @Operation(summary = "Get learner competency history", description = "Retrieves chronological audit trail of all competency adjustments")
    public ResponseEntity<List<com.karmalearn.dto.competency.CompetencyHistoryDto>> getCompetencyHistory(
            @PathVariable String learnerId,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.validateLearnerReadAccess(authHeader, learnerId);
        List<com.karmalearn.dto.competency.CompetencyHistoryDto> history = learnerService.getCompetencyHistory(learnerId);
        return ResponseEntity.ok(history);
    }
}
