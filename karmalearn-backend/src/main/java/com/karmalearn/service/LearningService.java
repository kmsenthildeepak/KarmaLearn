package com.karmalearn.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.learning.LearningRecommendAiRequest;
import com.karmalearn.dto.learning.LearningRecommendAppRequest;
import com.karmalearn.dto.learning.LearningRecommendResponse;
import com.karmalearn.entity.Learner;
import com.karmalearn.entity.LearningRecommendation;
import com.karmalearn.exception.ResourceNotFoundException;
import com.karmalearn.repository.LearnerRepository;
import com.karmalearn.repository.LearningRecommendationRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Map;

@Service
public class LearningService {

    private static final Logger logger = LoggerFactory.getLogger(LearningService.class);

    private final KarmaLearnAiClient aiClient;
    private final LearnerRepository learnerRepository;
    private final LearningRecommendationRepository learningRecommendationRepository;
    private final LearnerService learnerService;
    private final ObjectMapper objectMapper;

    public LearningService(
            KarmaLearnAiClient aiClient,
            LearnerRepository learnerRepository,
            LearningRecommendationRepository learningRecommendationRepository,
            LearnerService learnerService,
            ObjectMapper objectMapper) {
        this.aiClient = aiClient;
        this.learnerRepository = learnerRepository;
        this.learningRecommendationRepository = learningRecommendationRepository;
        this.learnerService = learnerService;
        this.objectMapper = objectMapper;
    }

    @Transactional
    public LearningRecommendResponse recommendLearning(LearningRecommendAppRequest request) {
        String learnerId = request.getLearnerId();
        Learner learner = learnerRepository.findByLearnerId(learnerId)
                .orElseThrow(() -> new ResourceNotFoundException("Learner not found with ID: " + learnerId));

        String role = (request.getRole() != null && !request.getRole().isBlank())
                ? request.getRole()
                : (learner.getRole() != null && !learner.getRole().isBlank() ? learner.getRole() : learner.getDesignation());

        String department = (request.getDepartment() != null && !request.getDepartment().isBlank())
                ? request.getDepartment()
                : learner.getDepartment();

        Map<String, Double> currentScores = learnerService.getLearnerCompetencyMap(learnerId);

        LearningRecommendAiRequest aiRequest = LearningRecommendAiRequest.builder()
                .role(role)
                .department(department)
                .gaps(request.getGaps())
                .currentScores(currentScores)
                .completedResourceIds(request.getCompletedResourceIds() != null ? request.getCompletedResourceIds() : java.util.Collections.emptyList())
                .preferredMaxDurationHours(request.getPreferredMaxDurationHours() != null ? request.getPreferredMaxDurationHours() : 20.0)
                .build();

        LearningRecommendResponse response = aiClient.recommendLearning(aiRequest);

        String recommendationsJson = "";
        try {
            recommendationsJson = objectMapper.writeValueAsString(response.getLearningPaths());
        } catch (JsonProcessingException e) {
            logger.warn("Failed to serialize learning paths JSON: {}", e.getMessage());
        }

        LearningRecommendation record = LearningRecommendation.builder()
                .learnerId(learnerId)
                .role(role)
                .department(department)
                .totalRecommendedHours(response.getTotalRecommendedHours())
                .recommendationsJson(recommendationsJson)
                .build();

        learningRecommendationRepository.save(record);

        return response;
    }
}
