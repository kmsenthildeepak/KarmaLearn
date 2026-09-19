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
        String learnerId = request.getLearnerId();
        Learner learner = learnerRepository.findByLearnerId(learnerId)
                .orElseThrow(() -> new ResourceNotFoundException("Learner not found with ID: " + learnerId));

        Map<String, Double> currentCompetencies = learnerService.getLearnerCompetencyMap(learnerId);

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

        CycleResponse response = aiClient.runLearningCycle(aiRequest);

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
            timingsJson = objectMapper.writeValueAsString(response.getTimings());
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

        if (response.getUpdatedCompetencyProfile() != null) {
            for (Map.Entry<String, Double> entry : response.getUpdatedCompetencyProfile().entrySet()) {
                learnerService.updateLearnerCompetency(learnerId, entry.getKey(), entry.getValue());
            }
            logger.info("Updated competencies for learner '{}' from cycle results", learnerId);
        }

        return response;
    }

    @Transactional(readOnly = true)
    public LearningCycle getCycle(String cycleId) {
        return learningCycleRepository.findByCycleId(cycleId)
                .orElseThrow(() -> new ResourceNotFoundException("Learning cycle not found with ID: " + cycleId));
    }
}
