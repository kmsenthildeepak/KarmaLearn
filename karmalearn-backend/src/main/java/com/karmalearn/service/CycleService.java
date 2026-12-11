package com.karmalearn.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.cycle.CycleAiRequest;
import com.karmalearn.dto.cycle.CycleAppRequest;
import com.karmalearn.dto.cycle.CycleResponse;
import com.karmalearn.entity.Learner;
import com.karmalearn.entity.LearningCycle;
import com.karmalearn.exception.ResourceNotFoundException;
import com.karmalearn.repository.LearnerRepository;
import com.karmalearn.repository.LearningCycleRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.LinkedHashMap;
import java.util.Map;

@Service
public class CycleService {

    private static final Logger logger = LoggerFactory.getLogger(CycleService.class);

    private final KarmaLearnAiClient aiClient;
    private final LearnerRepository learnerRepository;
    private final LearningCycleRepository learningCycleRepository;
    private final LearnerService learnerService;
    private final ObjectMapper objectMapper;

    public CycleService(
            KarmaLearnAiClient aiClient,
            LearnerRepository learnerRepository,
            LearningCycleRepository learningCycleRepository,
            LearnerService learnerService,
            ObjectMapper objectMapper) {
        this.aiClient = aiClient;
        this.learnerRepository = learnerRepository;
        this.learningCycleRepository = learningCycleRepository;
        this.learnerService = learnerService;
        this.objectMapper = objectMapper;
    }

    @Transactional
    public CycleResponse runCycle(CycleAppRequest request) {
        long cycleWallStartNs = System.nanoTime();
        String learnerId = request.getLearnerId();
        Learner learner = learnerRepository.findByLearnerId(learnerId)
                .orElseThrow(() -> new ResourceNotFoundException("Learner not found with ID: " + learnerId));

        Map<String, Double> currentCompetencies = learnerService.getLearnerCompetencyMap(learnerId);
        double dbReadMs = roundMs(System.nanoTime() - cycleWallStartNs);

        String effectiveRole = learner.getRole() != null && !learner.getRole().isBlank()
                ? learner.getRole()
                : learner.getDesignation();

        CycleAiRequest aiRequest = CycleAiRequest.builder()
                .learnerId(learnerId)
                .learnerName(learner.getName())
                .role(effectiveRole)
                .department(learner.getDepartment())
                .experienceYears(learner.getExperienceYears())
                .currentCompetencies(currentCompetencies)
                .assessmentQuestionCount(request.getAssessmentQuestionCount() != null ? request.getAssessmentQuestionCount() : 10)
                .quizQuestionCount(request.getQuizQuestionCount() != null ? request.getQuizQuestionCount() : 5)
                .demoDocument(request.getDemoDocument() != null ? request.getDemoDocument() : "sample_docs/Introduction_to_Data_Visualization.pdf")
                .answerStrategy(request.getAnswerStrategy() != null ? request.getAnswerStrategy() : "mixed")
                .quizAnswerStrategy(request.getQuizAnswerStrategy() != null ? request.getQuizAnswerStrategy() : "perfect")
                .build();

        long aiHttpStartNs = System.nanoTime();
        CycleResponse response = aiClient.runLearningCycle(aiRequest);
        double aiHttpMs = roundMs(System.nanoTime() - aiHttpStartNs);

        long dbWriteStartNs = System.nanoTime();
        Map<String, Double> mergedTimings = new LinkedHashMap<>();
        if (response.getTimings() != null) {
            mergedTimings.putAll(response.getTimings());
        }
        mergedTimings.putIfAbsent("ai_internal_duration_ms", mergedTimings.getOrDefault("total_duration_ms", 0.0));
        mergedTimings.put("ai_service_http_ms", aiHttpMs);
        mergedTimings.put("spring_boot_db_read_ms", dbReadMs);

        if ("completed".equalsIgnoreCase(response.getCycleStatus()) && response.getUpdatedCompetencyProfile() != null) {
            for (Map.Entry<String, Double> entry : response.getUpdatedCompetencyProfile().entrySet()) {
                learnerService.updateLearnerCompetency(learnerId, entry.getKey(), entry.getValue(), "CONTINUOUS_CYCLE");
            }
            logger.info("Updated competencies for learner '{}' from cycle results", learnerId);
        }

        double dbWriteMs = roundMs(System.nanoTime() - dbWriteStartNs);
        double totalSpringMs = roundMs(System.nanoTime() - cycleWallStartNs);
        mergedTimings.put("spring_boot_db_write_ms", dbWriteMs);
        mergedTimings.put("spring_boot_total_ms", totalSpringMs);
        mergedTimings.put("total_duration_ms", totalSpringMs);
        response.setTimings(mergedTimings);

        String initialCompJson = "";
        String updatedCompJson = "";
        String initialRecJson = "";
        String finalRecJson = "";
        String stagesJson = "";
        String timingsJson = "";

        try {
            initialCompJson = objectMapper.writeValueAsString(response.getInitialCompetencyAnalysis());
            updatedCompJson = objectMapper.writeValueAsString(response.getUpdatedCompetencyProfile());
            initialRecJson = objectMapper.writeValueAsString(response.getInitialLearningPath());
            finalRecJson = objectMapper.writeValueAsString(response.getUpdatedLearningPath());
            stagesJson = objectMapper.writeValueAsString(response.getStageRecords());
            timingsJson = objectMapper.writeValueAsString(mergedTimings);
        } catch (JsonProcessingException e) {
            logger.warn("Failed to serialize learning cycle JSON fields: {}", e.getMessage());
        }

        LearningCycle cycle = LearningCycle.builder()
                .cycleId(response.getCycleId())
                .learnerId(learnerId)
                .cycleStatus(response.getCycleStatus() != null ? response.getCycleStatus() : "completed")
                .initialCompetenciesJson(initialCompJson)
                .updatedCompetenciesJson(updatedCompJson)
                .initialRecommendationsJson(initialRecJson)
                .finalRecommendationsJson(finalRecJson)
                .cycleSummary(response.getCycleSummary())
                .stageRecordsJson(stagesJson)
                .timingsJson(timingsJson)
                .completedAt(LocalDateTime.now())
                .build();

        learningCycleRepository.save(cycle);

        return response;
    }

    private double roundMs(long nanos) {
        return Math.round((nanos / 1_000_000.0) * 100.0) / 100.0;
    }

    @Transactional(readOnly = true)
    public LearningCycle getCycle(String cycleId) {
        return learningCycleRepository.findByCycleId(cycleId)
                .orElseThrow(() -> new ResourceNotFoundException("Learning cycle not found with ID: " + cycleId));
    }
}
