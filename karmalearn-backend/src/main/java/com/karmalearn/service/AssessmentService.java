package com.karmalearn.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.assessment.*;
import com.karmalearn.entity.*;
import com.karmalearn.exception.ResourceNotFoundException;
import com.karmalearn.repository.*;
import lombok.RequiredArgsConstructor;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class AssessmentService {

    private static final Logger logger = LoggerFactory.getLogger(AssessmentService.class);

    private final KarmaLearnAiClient aiClient;
    private final LearnerRepository learnerRepository;
    private final CompetencyProfileRepository competencyProfileRepository;
    private final CompetencyHistoryRepository competencyHistoryRepository;
    private final AssessmentSessionRepository assessmentSessionRepository;
    private final AssessmentQuestionRepository assessmentQuestionRepository;
    private final AssessmentAnswerRepository assessmentAnswerRepository;
    private final LearnerService learnerService;
    private final ObjectMapper objectMapper;

    @Transactional
    public AssessmentResponse generateAssessment(AssessmentGenerateAppRequest request) {
        String learnerId = request.getLearnerId();
        Learner learner = learnerRepository.findByLearnerId(learnerId)
                .orElseThrow(() -> new ResourceNotFoundException("Learner not found with ID: " + learnerId));

        Map<String, Double> currentCompetencies = learnerService.getLearnerCompetencyMap(learnerId);

        String effectiveRole = learner.getRole() != null && !learner.getRole().isBlank()
                ? learner.getRole()
                : learner.getDesignation();

        AssessmentGenerateAiRequest aiRequest = AssessmentGenerateAiRequest.builder()
                .role(effectiveRole)
                .designation(learner.getDesignation())
                .learnerId(learnerId)
                .department(learner.getDepartment())
                .experienceYears(learner.getExperienceYears())
                .currentCompetencies(currentCompetencies)
                .questionCount(request.getQuestionCount() != null ? request.getQuestionCount() : 10)
                .build();

        AssessmentResponse response = aiClient.generateAssessment(aiRequest);

        String blueprintJson = "";
        try {
            blueprintJson = objectMapper.writeValueAsString(response.getBlueprint());
        } catch (JsonProcessingException e) {
            logger.warn("Failed to serialize blueprint JSON: {}", e.getMessage());
        }

        AssessmentSession session = AssessmentSession.builder()
                .assessmentId(response.getAssessmentId())
                .learnerId(learnerId)
                .role(response.getRole())
                .department(response.getDepartment())
                .totalQuestions(response.getTotalQuestions())
                .blueprintJson(blueprintJson)
                .status("GENERATED")
                .build();

        assessmentSessionRepository.save(session);

        if (response.getQuestions() != null) {
            for (AssessmentQuestionDto qDto : response.getQuestions()) {
                String optionsJson = "";
                try {
                    optionsJson = objectMapper.writeValueAsString(qDto.getOptions());
                } catch (JsonProcessingException e) {
                    logger.warn("Failed to serialize options JSON for question {}: {}", qDto.getQuestionId(), e.getMessage());
                }

                AssessmentQuestion question = AssessmentQuestion.builder()
                        .assessmentId(response.getAssessmentId())
                        .questionId(qDto.getQuestionId())
                        .questionText(qDto.getQuestion())
                        .optionsJson(optionsJson)
                        .correctOption(qDto.getCorrectOption() != null ? qDto.getCorrectOption() : 0)
                        .competency(qDto.getCompetency())
                        .difficulty(qDto.getDifficulty())
                        .build();

                assessmentQuestionRepository.save(question);
            }
        }

        return response;
    }

    @Transactional(readOnly = true)
    public AssessmentResponse getAssessment(String assessmentId) {
        assessmentSessionRepository.findByAssessmentId(assessmentId)
                .orElseThrow(() -> new ResourceNotFoundException("Assessment session not found with ID: " + assessmentId));

        return aiClient.getAssessment(assessmentId);
    }

    @Transactional(readOnly = true)
    public List<AssessmentHistoryDto> getLearnerAssessmentHistory(String learnerId) {
        return assessmentSessionRepository.findByLearnerId(learnerId).stream()
                .map(s -> AssessmentHistoryDto.builder()
                        .assessmentId(s.getAssessmentId())
                        .learnerId(s.getLearnerId())
                        .role(s.getRole())
                        .status(s.getStatus())
                        .score(s.getScore())
                        .maxScore(s.getMaxScore())
                        .accuracyPercent(s.getAccuracyPercent())
                        .createdAt(s.getCreatedAt())
                        .evaluatedAt(s.getEvaluatedAt())
                        .build())
                .collect(Collectors.toList());
    }

    @Transactional
    public AssessmentEvaluateResponse evaluateAssessment(String assessmentId, AssessmentEvaluateAppRequest request) {
        AssessmentSession session = assessmentSessionRepository.findByAssessmentId(assessmentId)
                .orElseThrow(() -> new ResourceNotFoundException("Assessment session not found with ID: " + assessmentId));

        AssessmentEvaluateAiRequest aiRequest = AssessmentEvaluateAiRequest.builder()
                .assessmentId(assessmentId)
                .answers(request.getAnswers())
                .build();

        AssessmentEvaluateResponse evalResponse = aiClient.evaluateAssessment(aiRequest);

        session.setStatus("EVALUATED");
        session.setScore(evalResponse.getTotalScore());
        session.setMaxScore(evalResponse.getMaxScore());
        session.setAccuracyPercent(evalResponse.getAccuracyPercent());
        session.setEvaluatedAt(LocalDateTime.now());
        assessmentSessionRepository.save(session);

        if (request.getAnswers() != null) {
            List<QuestionResultDto> results = evalResponse.getQuestionResults();
            for (Map.Entry<String, Integer> entry : request.getAnswers().entrySet()) {
                String qId = entry.getKey();
                Integer selectedOpt = entry.getValue();

                Boolean isCorrect = null;
                Integer correctOpt = null;
                if (results != null) {
                    for (QuestionResultDto r : results) {
                        if (qId.equals(r.getQuestionId())) {
                            isCorrect = r.getIsCorrect();
                            correctOpt = r.getCorrectOption();
                            break;
                        }
                    }
                }

                AssessmentAnswer answer = AssessmentAnswer.builder()
                        .assessmentId(assessmentId)
                        .learnerId(session.getLearnerId())
                        .questionId(qId)
                        .selectedOption(selectedOpt)
                        .correctOption(correctOpt)
                        .isCorrect(isCorrect)
                        .build();

                assessmentAnswerRepository.save(answer);
            }
        }

        // Persist evaluated competency scores to DB
        Map<String, Double> competencyScores = evalResponse.getCompetencyScores();
        if (competencyScores != null && !competencyScores.isEmpty()) {
            for (Map.Entry<String, Double> entry : competencyScores.entrySet()) {
                String comp = entry.getKey();
                Double newScore = entry.getValue();

                CompetencyProfile profile = competencyProfileRepository
                        .findByLearnerIdAndCompetency(session.getLearnerId(), comp)
                        .orElse(CompetencyProfile.builder()
                                .learnerId(session.getLearnerId())
                                .competency(comp)
                                .build());

                Double prevScore = profile.getScore() != null ? profile.getScore() : 0.0;
                profile.setScore(newScore);
                competencyProfileRepository.save(profile);

                CompetencyHistory history = CompetencyHistory.builder()
                        .learnerId(session.getLearnerId())
                        .competency(comp)
                        .previousScore(prevScore)
                        .newScore(newScore)
                        .source("BASELINE_ASSESSMENT")
                        .timestamp(LocalDateTime.now())
                        .build();
                competencyHistoryRepository.save(history);
            }
        }

        // Mark learner assessment as completed
        learnerRepository.findByLearnerId(session.getLearnerId()).ifPresent(l -> {
            l.setAssessmentCompleted(true);
            learnerRepository.save(l);
        });

        return evalResponse;
    }
}
