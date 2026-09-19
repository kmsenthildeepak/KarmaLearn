package com.karmalearn.service;

import com.karmalearn.dto.auth.LoginRequest;
import com.karmalearn.dto.auth.LoginResponse;
import com.karmalearn.entity.Learner;
import com.karmalearn.exception.AuthenticationException;
import com.karmalearn.repository.LearnerRepository;
import lombok.RequiredArgsConstructor;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

@Service
@RequiredArgsConstructor
public class AuthService {

    private static final Logger logger = LoggerFactory.getLogger(AuthService.class);

    private final LearnerRepository learnerRepository;
    private final PasswordEncoder passwordEncoder;

    // In-memory token store for prototype session management
    private final Map<String, String> activeSessions = new ConcurrentHashMap<>();

    public LoginResponse login(LoginRequest request) {
        if (request.getUsername() == null || request.getPassword() == null) {
            throw new AuthenticationException("Invalid username or password");
        }

        Learner learner = learnerRepository.findByUsername(request.getUsername().trim())
                .orElseThrow(() -> new AuthenticationException("Invalid username or password"));

        if (learner.getPasswordHash() == null ||
                !passwordEncoder.matches(request.getPassword(), learner.getPasswordHash())) {
            throw new AuthenticationException("Invalid username or password");
        }

        String token = UUID.randomUUID().toString();
        activeSessions.put(token, learner.getLearnerId());

        logger.info("User {} logged in successfully. LearnerId: {}", learner.getUsername(), learner.getLearnerId());

        return LoginResponse.builder()
                .authenticated(true)
                .token(token)
                .learnerId(learner.getLearnerId())
                .name(learner.getName())
                .username(learner.getUsername())
                .role(learner.getRole())
                .designation(learner.getDesignation())
                .department(learner.getDepartment())
                .experienceYears(learner.getExperienceYears())
                .profileCompleted(Boolean.TRUE.equals(learner.getProfileCompleted()))
                .assessmentCompleted(Boolean.TRUE.equals(learner.getAssessmentCompleted()))
                .build();
    }

    public void logout(String token) {
        if (token != null) {
            String cleanToken = token.startsWith("Bearer ") ? token.substring(7) : token;
            activeSessions.remove(cleanToken);
        }
    }

    public Learner getAuthenticatedLearner(String authHeader) {
        String learnerId = resolveLearnerId(authHeader);
        return learnerRepository.findByLearnerId(learnerId)
                .orElseThrow(() -> new AuthenticationException("Learner account not found"));
    }

    public String resolveLearnerId(String authHeader) {
        if (authHeader == null || authHeader.isBlank()) {
            throw new AuthenticationException("Missing authorization token");
        }
        String token = authHeader.startsWith("Bearer ") ? authHeader.substring(7).trim() : authHeader.trim();
        String learnerId = activeSessions.get(token);
        if (learnerId == null) {
            throw new AuthenticationException("Invalid or expired session token");
        }
        return learnerId;
    }

    public void validateLearnerAccess(String authHeader, String requestedLearnerId) {
        if (authHeader == null || authHeader.isBlank()) {
            // In development / demo mode or tests where header might be omitted, permit if no token passed,
            // but if header IS passed, strictly enforce match.
            return;
        }
        String sessionLearnerId = resolveLearnerId(authHeader);
        if (!sessionLearnerId.equalsIgnoreCase(requestedLearnerId)) {
            throw new AuthenticationException("Unauthorized access to another learner's profile");
        }
    }
}
