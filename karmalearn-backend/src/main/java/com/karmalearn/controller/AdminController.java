package com.karmalearn.controller;

import com.karmalearn.repository.*;
import com.karmalearn.service.AuthService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.LinkedHashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/admin")
@RequiredArgsConstructor
@Tag(name = "Administrator Dashboard", description = "Admin-only analytics and database telemetry endpoints")
public class AdminController {

    private final AuthService authService;
    private final LearnerRepository learnerRepository;
    private final AssessmentSessionRepository assessmentSessionRepository;
    private final QuizSessionRepository quizSessionRepository;
    private final LearningCycleRepository learningCycleRepository;

    @GetMapping("/overview")
    @Operation(summary = "Get Admin Overview Metrics", description = "Requires ADMIN role JWT token")
    public ResponseEntity<Map<String, Object>> getOverview(
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.validateAdminAccess(authHeader);

        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("total_learners", learnerRepository.count());
        payload.put("total_assessments", assessmentSessionRepository.count());
        payload.put("total_quizzes", quizSessionRepository.count());
        payload.put("total_learning_cycles", learningCycleRepository.count());
        payload.put("prototype_note", "Database counts are live; cadre-wide charts represent SIH26101 prototype aggregates.");
        return ResponseEntity.ok(payload);
    }
}
