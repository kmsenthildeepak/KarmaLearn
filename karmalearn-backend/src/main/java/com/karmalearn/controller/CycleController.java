package com.karmalearn.controller;

import com.karmalearn.dto.cycle.CycleAppRequest;
import com.karmalearn.dto.cycle.CycleResponse;
import com.karmalearn.entity.LearningCycle;
import com.karmalearn.service.AuthService;
import com.karmalearn.service.CycleService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/learning/cycle")
@Tag(name = "Continuous Learning Orchestration", description = "Endpoints for executing and tracking the 12-stage end-to-end continuous capacity building cycle")
public class CycleController {

    private final CycleService cycleService;
    private final AuthService authService;

    public CycleController(CycleService cycleService, AuthService authService) {
        this.cycleService = cycleService;
        this.authService = authService;
    }

    @PostMapping
    @Operation(summary = "Execute continuous learning cycle", description = "Orchestrates assessment, gap analysis, recommendation, document analysis, RAG, quiz, feedback, and competency update")
    public ResponseEntity<CycleResponse> runCycle(
            @Valid @RequestBody CycleAppRequest request,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.validateLearnerMutationAccess(authHeader, request.getLearnerId());
        CycleResponse response = cycleService.runCycle(request);
        return ResponseEntity.ok(response);
    }

    @GetMapping("/{cycleId}")
    @Operation(summary = "Get learning cycle record", description = "Retrieves persisted telemetry and execution stages for a learning cycle")
    public ResponseEntity<LearningCycle> getCycle(
            @PathVariable String cycleId,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.parseAndVerifyJwt(authHeader);
        LearningCycle cycle = cycleService.getCycle(cycleId);
        authService.validateLearnerReadAccess(authHeader, cycle.getLearnerId());
        return ResponseEntity.ok(cycle);
    }
}
