package com.karmalearn.service;

import com.karmalearn.dto.auth.OnboardingRequest;
import com.karmalearn.dto.competency.CompetencyHistoryDto;
import com.karmalearn.dto.learner.CompetencyProfileDto;
import com.karmalearn.dto.learner.LearnerCreateRequest;
import com.karmalearn.dto.learner.LearnerResponse;
import com.karmalearn.entity.CompetencyHistory;
import com.karmalearn.entity.CompetencyProfile;
import com.karmalearn.entity.Learner;
import com.karmalearn.exception.ResourceNotFoundException;
import com.karmalearn.repository.CompetencyHistoryRepository;
import com.karmalearn.repository.CompetencyProfileRepository;
import com.karmalearn.repository.LearnerRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class LearnerService {

    private final LearnerRepository learnerRepository;
    private final CompetencyProfileRepository competencyProfileRepository;
    private final CompetencyHistoryRepository competencyHistoryRepository;

    @Transactional(readOnly = true)
    public LearnerResponse getLearner(String learnerId) {
        Learner learner = learnerRepository.findByLearnerId(learnerId)
                .orElseThrow(() -> new ResourceNotFoundException("Learner not found with ID: " + learnerId));

        Map<String, Double> compMap = getLearnerCompetencyMap(learnerId);

        return LearnerResponse.builder()
                .learnerId(learner.getLearnerId())
                .name(learner.getName())
                .designation(learner.getDesignation())
                .department(learner.getDepartment())
                .experienceYears(learner.getExperienceYears())
                .role(learner.getRole())
                .username(learner.getUsername())
                .profileCompleted(Boolean.TRUE.equals(learner.getProfileCompleted()))
                .assessmentCompleted(Boolean.TRUE.equals(learner.getAssessmentCompleted()))
                .competencies(compMap)
                .build();
    }

    @Transactional
    public LearnerResponse createLearner(LearnerCreateRequest request) {
        if (learnerRepository.existsByLearnerId(request.getLearnerId())) {
            throw new IllegalArgumentException("Learner already exists with ID: " + request.getLearnerId());
        }

        Learner learner = Learner.builder()
                .learnerId(request.getLearnerId())
                .name(request.getName())
                .designation(request.getDesignation())
                .department(request.getDepartment())
                .experienceYears(request.getExperienceYears())
                .profileCompleted(false)
                .assessmentCompleted(false)
                .build();

        learnerRepository.save(learner);

        return getLearner(request.getLearnerId());
    }

    @Transactional
    public LearnerResponse completeOnboarding(String learnerId, OnboardingRequest request) {
        Learner learner = learnerRepository.findByLearnerId(learnerId)
                .orElseThrow(() -> new ResourceNotFoundException("Learner not found with ID: " + learnerId));

        learner.setRole(request.getRole());
        learner.setDesignation(request.getDesignation());
        learner.setDepartment(request.getDepartment());
        learner.setExperienceYears(request.getExperienceYears());
        learner.setProfileCompleted(true);
        learner.setAssessmentCompleted(false);
        learnerRepository.save(learner);

        List<String> targetCompetencies = getCompetenciesForRole(request.getRole(), request.getDepartment());

        // Upsert target competencies and cleanly prune obsolete ones without constraint violations
        List<CompetencyProfile> existingProfiles = competencyProfileRepository.findByLearnerId(learnerId);
        Map<String, CompetencyProfile> existingMap = existingProfiles.stream()
                .collect(Collectors.toMap(CompetencyProfile::getCompetency, cp -> cp, (a, b) -> a));

        // Delete competencies no longer in the target role framework
        for (CompetencyProfile existing : existingProfiles) {
            if (!targetCompetencies.contains(existing.getCompetency())) {
                competencyProfileRepository.delete(existing);
            }
        }
        competencyProfileRepository.flush();

        for (String comp : targetCompetencies) {
            CompetencyProfile profile = existingMap.get(comp);
            if (profile != null) {
                profile.setScore(0.0);
                competencyProfileRepository.save(profile);
            } else {
                profile = CompetencyProfile.builder()
                        .learnerId(learnerId)
                        .competency(comp)
                        .score(0.0)
                        .build();
                competencyProfileRepository.save(profile);
            }

            CompetencyHistory history = CompetencyHistory.builder()
                    .learnerId(learnerId)
                    .competency(comp)
                    .previousScore(0.0)
                    .newScore(0.0)
                    .source("BASELINE_INITIALIZATION")
                    .timestamp(LocalDateTime.now())
                    .build();
            competencyHistoryRepository.save(history);
        }

        return getLearner(learnerId);
    }

    public List<String> getCompetenciesForRole(String role, String department) {
        String r = role != null ? role.toLowerCase() : "";
        String d = department != null ? department.toLowerCase() : "";

        // Match State DES before "director" so "State Directorate" never matches "director"
        if (r.contains("state des") || r.contains("state directorate")) {
            return List.of("Statistical Analysis", "Data Visualization", "Python", "Data Management", "Communication");
        } else if (r.contains("survey") || r.contains("field")) {
            return List.of("Survey Design", "Statistical Analysis", "Data Management", "Communication");
        } else if (r.contains("data scientist") || r.contains("technical") || d.contains("analytics") || d.contains("it division") || d.contains("diid")) {
            return List.of("Python", "Data Management", "Data Visualization", "Statistical Analysis");
        } else if (r.contains("director / joint director") || r.equals("director") || r.contains("joint director") || d.contains("coordination")) {
            return List.of("Communication", "Statistical Analysis", "National Accounts", "Data Management");
        } else if (r.contains("sso") || r.contains("senior statistical officer") || d.contains("national accounts") || d.contains("nad")) {
            return List.of("Statistical Analysis", "National Accounts", "Data Visualization", "Python", "Data Management", "Communication");
        } else {
            // Default ISS, SSS, Statistical Officer, Junior Statistical Officer
            return List.of("Statistical Analysis", "Data Visualization", "Python", "Data Management", "Communication");
        }
    }

    @Transactional(readOnly = true)
    public List<CompetencyProfileDto> getLearnerCompetencies(String learnerId) {
        if (!learnerRepository.existsByLearnerId(learnerId)) {
            throw new ResourceNotFoundException("Learner not found with ID: " + learnerId);
        }

        return competencyProfileRepository.findByLearnerId(learnerId).stream()
                .map(cp -> CompetencyProfileDto.builder()
                        .competency(cp.getCompetency())
                        .score(cp.getScore())
                        .updatedAt(cp.getUpdatedAt())
                        .build())
                .collect(Collectors.toList());
    }

    @Transactional(readOnly = true)
    public List<CompetencyHistoryDto> getCompetencyHistory(String learnerId) {
        if (!learnerRepository.existsByLearnerId(learnerId)) {
            throw new ResourceNotFoundException("Learner not found with ID: " + learnerId);
        }

        return competencyHistoryRepository.findByLearnerIdOrderByTimestampDesc(learnerId).stream()
                .map(ch -> CompetencyHistoryDto.builder()
                        .competency(ch.getCompetency())
                        .previousScore(ch.getPreviousScore())
                        .newScore(ch.getNewScore())
                        .source(ch.getSource())
                        .timestamp(ch.getTimestamp())
                        .build())
                .collect(Collectors.toList());
    }

    @Transactional(readOnly = true)
    public Map<String, Double> getLearnerCompetencyMap(String learnerId) {
        List<CompetencyProfile> profiles = competencyProfileRepository.findByLearnerId(learnerId);
        Map<String, Double> map = new HashMap<>();
        for (CompetencyProfile cp : profiles) {
            map.put(cp.getCompetency(), cp.getScore());
        }
        return map;
    }

    @Transactional
    public void updateLearnerCompetency(String learnerId, String competency, Double score) {
        updateLearnerCompetency(learnerId, competency, score, "MANUAL_UPDATE");
    }

    @Transactional
    public void updateLearnerCompetency(String learnerId, String competency, Double score, String source) {
        List<CompetencyProfile> matches = competencyProfileRepository.findAllByLearnerIdAndCompetency(learnerId, competency);
        CompetencyProfile profile;
        if (matches.isEmpty()) {
            profile = CompetencyProfile.builder()
                    .learnerId(learnerId)
                    .competency(competency)
                    .build();
        } else {
            profile = matches.get(0);
            for (int i = 1; i < matches.size(); i++) {
                competencyProfileRepository.delete(matches.get(i));
            }
        }
        Double prevScore = profile.getScore() != null ? profile.getScore() : 0.0;
        profile.setScore(score);
        competencyProfileRepository.save(profile);

        CompetencyHistory history = CompetencyHistory.builder()
                .learnerId(learnerId)
                .competency(competency)
                .previousScore(prevScore)
                .newScore(score)
                .source(source != null ? source : "MANUAL_UPDATE")
                .timestamp(LocalDateTime.now())
                .build();
        competencyHistoryRepository.save(history);
    }
}
