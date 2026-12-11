package com.karmalearn.controller;

import com.karmalearn.dto.assessment.AssessmentEvaluateAppRequest;
import com.karmalearn.dto.assessment.AssessmentEvaluateResponse;
import com.karmalearn.dto.assessment.AssessmentGenerateAppRequest;
import com.karmalearn.dto.assessment.AssessmentResponse;
import com.karmalearn.service.AssessmentService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/assessments")
@Tag(name = "Assessment Intelligence", description = "Endpoints for generating and evaluating role-based competency assessments")
public class AssessmentController {

    private final AssessmentService assessmentService;
    private final com.karmalearn.service.AuthService authService;

    public AssessmentController(AssessmentService assessmentService, com.karmalearn.service.AuthService authService) {
        this.assessmentService = assessmentService;
        this.authService = authService;
    }

    @PostMapping("/generate")
    @Operation(summary = "Generate competency assessment", description = "Creates a role-aligned assessment blueprint and generates questions using AI")
    public ResponseEntity<AssessmentResponse> generateAssessment(
            @Valid @RequestBody AssessmentGenerateAppRequest request,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.validateLearnerMutationAccess(authHeader, request.getLearnerId());
        AssessmentResponse response = assessmentService.generateAssessment(request);
        return ResponseEntity.ok(response);
    }

    @GetMapping("/{assessmentId}")
    @Operation(summary = "Get assessment by ID", description = "Retrieves stored assessment blueprint and questions")
    public ResponseEntity<AssessmentResponse> getAssessment(
            @PathVariable String assessmentId,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.parseAndVerifyJwt(authHeader);
        com.karmalearn.entity.AssessmentSession session = assessmentService.getAssessmentSession(assessmentId);
        authService.validateLearnerReadAccess(authHeader, session.getLearnerId());
        AssessmentResponse response = assessmentService.getAssessment(assessmentId);
        return ResponseEntity.ok(response);
    }

    @PostMapping("/{assessmentId}/evaluate")
    @Operation(summary = "Evaluate assessment answers", description = "Scoring is performed deterministically against stored questions")
    public ResponseEntity<AssessmentEvaluateResponse> evaluateAssessment(
            @PathVariable String assessmentId,
            @Valid @RequestBody AssessmentEvaluateAppRequest request,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.parseAndVerifyJwt(authHeader);
        com.karmalearn.entity.AssessmentSession session = assessmentService.getAssessmentSession(assessmentId);
        authService.validateLearnerMutationAccess(authHeader, session.getLearnerId());
        AssessmentEvaluateResponse response = assessmentService.evaluateAssessment(assessmentId, request);
        return ResponseEntity.ok(response);
    }

    @GetMapping("/learner/{learnerId}")
    @Operation(summary = "Get assessment history by learner", description = "Retrieves all previous assessment sessions for a specific learner")
    public ResponseEntity<java.util.List<com.karmalearn.dto.assessment.AssessmentHistoryDto>> getLearnerAssessmentHistory(
            @PathVariable String learnerId,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.validateLearnerReadAccess(authHeader, learnerId);
        java.util.List<com.karmalearn.dto.assessment.AssessmentHistoryDto> history = assessmentService.getLearnerAssessmentHistory(learnerId);
        return ResponseEntity.ok(history);
    }
}
