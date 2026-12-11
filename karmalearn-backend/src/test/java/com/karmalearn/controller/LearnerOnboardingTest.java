package com.karmalearn.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.assessment.AssessmentEvaluateAppRequest;
import com.karmalearn.dto.assessment.AssessmentEvaluateResponse;
import com.karmalearn.dto.assessment.AssessmentGenerateAppRequest;
import com.karmalearn.dto.assessment.AssessmentResponse;
import com.karmalearn.dto.auth.OnboardingRequest;
import com.karmalearn.entity.CompetencyProfile;
import com.karmalearn.entity.Learner;
import com.karmalearn.repository.CompetencyProfileRepository;
import com.karmalearn.repository.LearnerRepository;
import com.karmalearn.service.AuthService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

import java.util.Collections;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
class LearnerOnboardingTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private LearnerRepository learnerRepository;

    @Autowired
    private CompetencyProfileRepository competencyProfileRepository;

    @Autowired
    private AuthService authService;

    @MockitoBean
    private KarmaLearnAiClient aiClient;

    private String tokenFor(String learnerId) {
        return "Bearer " + authService.generateJwtToken(learnerId, learnerId + "@test.gov.in", "LEARNER", 3600);
    }

    @Test
    void testFirstTimeLearnerOnboardingAndZeroBaseline() throws Exception {
        String learnerId = "LEARNER-DEEPAK-001";

        // 1. Verify before onboarding: profileCompleted is false
        Learner before = learnerRepository.findByLearnerId(learnerId).orElseThrow();
        assertFalse(before.getProfileCompleted());

        // 2. Perform Onboarding
        OnboardingRequest req = OnboardingRequest.builder()
                .role("Subordinate Statistical Service (SSS)")
                .designation("Junior Statistical Officer (JSO)")
                .department("Field Operations Division (FOD)")
                .experienceYears(2)
                .build();

        mockMvc.perform(post("/api/learners/" + learnerId + "/onboarding")
                        .header("Authorization", tokenFor(learnerId))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(req)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.learnerId").value(learnerId))
                .andExpect(jsonPath("$.role").value("Subordinate Statistical Service (SSS)"))
                .andExpect(jsonPath("$.designation").value("Junior Statistical Officer (JSO)"))
                .andExpect(jsonPath("$.profileCompleted").value(true))
                .andExpect(jsonPath("$.assessmentCompleted").value(false))
                .andExpect(jsonPath("$.competencies['Statistical Analysis']").value(0.0))
                .andExpect(jsonPath("$.competencies['Python']").value(0.0))
                .andExpect(jsonPath("$.competencies['Data Management']").value(0.0));

        // 3. Verify DB state
        Learner after = learnerRepository.findByLearnerId(learnerId).orElseThrow();
        assertTrue(after.getProfileCompleted());
        assertFalse(after.getAssessmentCompleted());
        assertEquals("Subordinate Statistical Service (SSS)", after.getRole());

        // 4. Verify History endpoint
        mockMvc.perform(get("/api/learners/" + learnerId + "/history")
                        .header("Authorization", tokenFor(learnerId)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$").isArray())
                .andExpect(jsonPath("$[0].source").value("BASELINE_INITIALIZATION"))
                .andExpect(jsonPath("$[0].new_score").value(0.0));
    }

    @Test
    void testSurveyFieldOfficerRoleAdaptationInitializesSurveyDesign() throws Exception {
        String learnerId = "LEARNER-DIVYA-001";

        OnboardingRequest req = OnboardingRequest.builder()
                .role("Survey Field Officer")
                .designation("Field Statistical Officer")
                .department("Field Operations Division (FOD)")
                .experienceYears(3)
                .build();

        mockMvc.perform(post("/api/learners/" + learnerId + "/onboarding")
                        .header("Authorization", tokenFor(learnerId))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(req)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.competencies['Survey Design']").value(0.0));
    }

    @Test
    void testAssessmentEvaluationUpdatesDatabaseScores() throws Exception {
        String learnerId = "LEARNER-CHANDRU-001";

        // Onboard first
        OnboardingRequest req = OnboardingRequest.builder()
                .role("Data Scientist / Technical Officer")
                .designation("Data Scientist")
                .department("Data Analytics & IT Division")
                .experienceYears(4)
                .build();

        mockMvc.perform(post("/api/learners/" + learnerId + "/onboarding")
                        .header("Authorization", tokenFor(learnerId))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(req)))
                .andExpect(status().isOk());

        // Mock AI generate
        String assessmentId = "ASSESS-MOCK-CHANDRU-01";
        when(aiClient.generateAssessment(any())).thenReturn(
                AssessmentResponse.builder()
                        .assessmentId(assessmentId)
                        .role("Data Scientist / Technical Officer")
                        .department("Data Analytics & IT Division")
                        .totalQuestions(2)
                        .questions(Collections.emptyList())
                        .build()
        );

        AssessmentGenerateAppRequest genReq = AssessmentGenerateAppRequest.builder()
                .learnerId(learnerId)
                .questionCount(2)
                .build();

        mockMvc.perform(post("/api/assessments/generate")
                        .header("Authorization", tokenFor(learnerId))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(genReq)))
                .andExpect(status().isOk());

        // Mock AI evaluate with measured scores
        when(aiClient.evaluateAssessment(any())).thenReturn(
                AssessmentEvaluateResponse.builder()
                        .assessmentId(assessmentId)
                        .totalQuestions(2)
                        .totalScore(2.0)
                        .maxScore(2.0)
                        .accuracyPercent(100.0)
                        .competencyScores(Map.of(
                                "Python", 75.0,
                                "Data Management", 80.0
                        ))
                        .build()
        );

        AssessmentEvaluateAppRequest evalReq = AssessmentEvaluateAppRequest.builder()
                .answers(Map.of("Q1", 0, "Q2", 1))
                .build();

        mockMvc.perform(post("/api/assessments/" + assessmentId + "/evaluate")
                        .header("Authorization", tokenFor(learnerId))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(evalReq)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.accuracy_percent").value(100.0));

        // Verify DB now holds measured scores (> 0) and assessmentCompleted is true!
        Learner evaluatedLearner = learnerRepository.findByLearnerId(learnerId).orElseThrow();
        assertTrue(evaluatedLearner.getAssessmentCompleted());

        CompetencyProfile pythonProfile = competencyProfileRepository
                .findByLearnerIdAndCompetency(learnerId, "Python").orElseThrow();
        assertEquals(75.0, pythonProfile.getScore());

        // Check history
        mockMvc.perform(get("/api/learners/" + learnerId + "/history")
                        .header("Authorization", tokenFor(learnerId)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[?(@.source == 'BASELINE_ASSESSMENT')].new_score").isNotEmpty());
    }

    @Test
    void testInvalidOnboardingValidation() throws Exception {
        OnboardingRequest invalidReq = OnboardingRequest.builder()
                .role("") // blank role
                .designation("Officer")
                .department("FOD")
                .experienceYears(-5) // invalid negative
                .build();

        mockMvc.perform(post("/api/learners/LEARNER-VELMANI-001/onboarding")
                        .header("Authorization", tokenFor("LEARNER-VELMANI-001"))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(invalidReq)))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.errors.role").isNotEmpty())
                .andExpect(jsonPath("$.errors.experienceYears").isNotEmpty());
    }

    @Test
    void testReOnboardingAndRoleSwitchingDoesNotThrowConstraintViolation() throws Exception {
        String learnerId = "LEARNER-AJAY-001";

        // 1. First Onboarding: SSS Cadre (5 competencies)
        OnboardingRequest firstReq = OnboardingRequest.builder()
                .role("Subordinate Statistical Service (SSS)")
                .designation("Junior Statistical Officer (JSO)")
                .department("Field Operations Division (FOD)")
                .experienceYears(2)
                .build();

        mockMvc.perform(post("/api/learners/" + learnerId + "/onboarding")
                        .header("Authorization", tokenFor(learnerId))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(firstReq)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.role").value("Subordinate Statistical Service (SSS)"))
                .andExpect(jsonPath("$.competencies['Communication']").value(0.0));

        // 2. Second Onboarding (Role Switching / Re-onboarding): Data Scientist (4 competencies)
        OnboardingRequest secondReq = OnboardingRequest.builder()
                .role("Data Scientist / Technical Officer")
                .designation("Data Scientist")
                .department("Data Informatics & Innovation Division (DIID)")
                .experienceYears(3)
                .build();

        mockMvc.perform(post("/api/learners/" + learnerId + "/onboarding")
                        .header("Authorization", tokenFor(learnerId))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(secondReq)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.role").value("Data Scientist / Technical Officer"))
                .andExpect(jsonPath("$.designation").value("Data Scientist"))
                .andExpect(jsonPath("$.department").value("Data Informatics & Innovation Division (DIID)"))
                .andExpect(jsonPath("$.experienceYears").value(3))
                .andExpect(jsonPath("$.competencies['Python']").value(0.0))
                .andExpect(jsonPath("$.competencies['Data Management']").value(0.0))
                .andExpect(jsonPath("$.competencies['Data Visualization']").value(0.0))
                .andExpect(jsonPath("$.competencies['Statistical Analysis']").value(0.0))
                .andExpect(jsonPath("$.competencies['Communication']").doesNotExist());
    }

    @Test
    void testStateDesRoleMapsToStatisticalCadreNotDirector() throws Exception {
        String learnerId = "LEARNER-VELMANI-001";

        OnboardingRequest req = OnboardingRequest.builder()
                .role("State Directorate of Economics & Statistics (State DES)")
                .designation("Statistical Officer")
                .department("State Directorate of Economics & Statistics (State DES)")
                .experienceYears(3)
                .build();

        mockMvc.perform(post("/api/learners/" + learnerId + "/onboarding")
                        .header("Authorization", tokenFor(learnerId))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(req)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.competencies['Python']").value(0.0))
                .andExpect(jsonPath("$.competencies['Data Visualization']").value(0.0))
                .andExpect(jsonPath("$.competencies['National Accounts']").doesNotExist());
    }
}
