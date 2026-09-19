package com.karmalearn.service;

import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.competency.CompetencyAnalyzeAiRequest;
import com.karmalearn.dto.competency.CompetencyAnalyzeAppRequest;
import com.karmalearn.dto.competency.CompetencyAnalyzeResponse;
import com.karmalearn.dto.competency.CompetencyUpdateAiRequest;
import com.karmalearn.dto.competency.CompetencyUpdateResponse;
import com.karmalearn.entity.Learner;
import com.karmalearn.exception.ResourceNotFoundException;
import com.karmalearn.repository.LearnerRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Map;

@Service
public class CompetencyService {

    private static final Logger logger = LoggerFactory.getLogger(CompetencyService.class);

    private final KarmaLearnAiClient aiClient;
    private final LearnerRepository learnerRepository;
    private final LearnerService learnerService;

    public CompetencyService(KarmaLearnAiClient aiClient, LearnerRepository learnerRepository, LearnerService learnerService) {
        this.aiClient = aiClient;
        this.learnerRepository = learnerRepository;
        this.learnerService = learnerService;
    }

    @Transactional(readOnly = true)
    public CompetencyAnalyzeResponse analyzeCompetencies(CompetencyAnalyzeAppRequest request) {
        String learnerId = request.getLearnerId();
        Learner learner = learnerRepository.findByLearnerId(learnerId)
                .orElseThrow(() -> new ResourceNotFoundException("Learner not found with ID: " + learnerId));

        String role = (request.getRole() != null && !request.getRole().isBlank())
                ? request.getRole()
                : (learner.getRole() != null && !learner.getRole().isBlank() ? learner.getRole() : learner.getDesignation());

        Map<String, Double> currentScores = (request.getCurrentScores() != null && !request.getCurrentScores().isEmpty())
                ? request.getCurrentScores()
                : learnerService.getLearnerCompetencyMap(learnerId);

        CompetencyAnalyzeAiRequest aiRequest = CompetencyAnalyzeAiRequest.builder()
                .role(role)
                .currentScores(currentScores)
                .build();

        return aiClient.analyzeCompetencies(aiRequest);
    }

    @Transactional
    public CompetencyUpdateResponse updateCompetency(CompetencyUpdateAiRequest request) {
        CompetencyUpdateResponse response = aiClient.updateCompetency(request);

        if (request.getLearnerId() != null && learnerRepository.existsByLearnerId(request.getLearnerId())) {
            learnerService.updateLearnerCompetency(
                    request.getLearnerId(),
                    response.getCompetency(),
                    response.getNewScore()
            );
            logger.info("Updated DB competency '{}' for learner '{}' to score {}",
                    response.getCompetency(), request.getLearnerId(), response.getNewScore());
        }

        return response;
    }
}
