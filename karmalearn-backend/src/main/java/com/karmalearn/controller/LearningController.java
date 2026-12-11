package com.karmalearn.controller;

import com.karmalearn.dto.learning.LearningRecommendAppRequest;
import com.karmalearn.dto.learning.LearningRecommendResponse;
import com.karmalearn.service.LearningService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/learning")
@Tag(name = "Learning Recommendations", description = "Endpoints for personalized learning paths and multi-source curriculum recommendations")
public class LearningController {

    private final LearningService learningService;
    private final com.karmalearn.service.AuthService authService;

    public LearningController(LearningService learningService, com.karmalearn.service.AuthService authService) {
        this.learningService = learningService;
        this.authService = authService;
    }

    @PostMapping("/recommend")
    @Operation(summary = "Recommend personalized learning resources", description = "Generates prioritized learning paths combining iGOT and TPAC/NSSTA resources")
    public ResponseEntity<LearningRecommendResponse> recommendLearning(
            @Valid @RequestBody LearningRecommendAppRequest request,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.validateLearnerReadAccess(authHeader, request.getLearnerId());
        LearningRecommendResponse response = learningService.recommendLearning(request);
        return ResponseEntity.ok(response);
    }
}
