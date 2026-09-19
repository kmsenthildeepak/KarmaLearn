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

    public LearningController(LearningService learningService) {
        this.learningService = learningService;
    }

    @PostMapping("/recommend")
    @Operation(summary = "Recommend personalized learning resources", description = "Generates prioritized learning paths combining iGOT and TPAC/NSSTA resources")
    public ResponseEntity<LearningRecommendResponse> recommendLearning(@Valid @RequestBody LearningRecommendAppRequest request) {
        LearningRecommendResponse response = learningService.recommendLearning(request);
        return ResponseEntity.ok(response);
    }
}
