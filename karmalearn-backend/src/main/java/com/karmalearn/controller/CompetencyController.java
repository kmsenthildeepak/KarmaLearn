package com.karmalearn.controller;

import com.karmalearn.dto.competency.CompetencyAnalyzeAppRequest;
import com.karmalearn.dto.competency.CompetencyAnalyzeResponse;
import com.karmalearn.dto.competency.CompetencyUpdateAiRequest;
import com.karmalearn.dto.competency.CompetencyUpdateResponse;
import com.karmalearn.service.CompetencyService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/competencies")
@Tag(name = "Competency Intelligence", description = "Endpoints for analyzing competency gaps and applying evidence-based updates")
public class CompetencyController {

    private final CompetencyService competencyService;
    private final com.karmalearn.service.AuthService authService;

    public CompetencyController(CompetencyService competencyService, com.karmalearn.service.AuthService authService) {
        this.competencyService = competencyService;
        this.authService = authService;
    }

    @PostMapping("/analyze")
    @Operation(summary = "Analyze competency gaps", description = "Computes gaps between learner's current scores and role requirements, classifying priority levels")
    public ResponseEntity<CompetencyAnalyzeResponse> analyzeCompetencies(
            @Valid @RequestBody CompetencyAnalyzeAppRequest request,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.validateLearnerReadAccess(authHeader, request.getLearnerId());
        CompetencyAnalyzeResponse response = competencyService.analyzeCompetencies(request);
        return ResponseEntity.ok(response);
    }

    @PostMapping("/update")
    @Operation(summary = "Update competency score", description = "Applies evidence-based learning gain to a competency score and persists it in the database")
    public ResponseEntity<CompetencyUpdateResponse> updateCompetency(
            @Valid @RequestBody CompetencyUpdateAiRequest request,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.validateLearnerMutationAccess(authHeader, request.getLearnerId());
        CompetencyUpdateResponse response = competencyService.updateCompetency(request);
        return ResponseEntity.ok(response);
    }
}
