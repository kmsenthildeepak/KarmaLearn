package com.karmalearn.controller;

import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.repository.LearnerRepository;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/health")
@Tag(name = "System Health", description = "Endpoints for monitoring backend, AI microservice, and database health")
public class HealthController {

    private final KarmaLearnAiClient aiClient;
    private final LearnerRepository learnerRepository;

    public HealthController(KarmaLearnAiClient aiClient, LearnerRepository learnerRepository) {
        this.aiClient = aiClient;
        this.learnerRepository = learnerRepository;
    }

    @GetMapping
    @Operation(summary = "Get system health status", description = "Checks status of backend, database connection, and Python AI microservice")
    public ResponseEntity<Map<String, Object>> getHealth() {
        Map<String, Object> health = new LinkedHashMap<>();
        health.put("status", "UP");
        health.put("backend", "UP");

        boolean aiHealthy = false;
        try {
            aiHealthy = aiClient.checkAiHealth();
        } catch (Exception ignored) {
        }
        health.put("aiService", aiHealthy ? "UP" : "DOWN");

        boolean dbHealthy = false;
        try {
            learnerRepository.count();
            dbHealthy = true;
        } catch (Exception ignored) {
        }
        health.put("database", dbHealthy ? "UP" : "DOWN");

        health.put("timestamp", Instant.now().toString());

        return ResponseEntity.ok(health);
    }
}
