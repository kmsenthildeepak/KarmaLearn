package com.karmalearn.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.cycle.CycleAppRequest;
import com.karmalearn.dto.cycle.CycleResponse;
import com.karmalearn.dto.cycle.LearnerProfileDto;
import com.karmalearn.entity.CompetencyProfile;
import com.karmalearn.entity.LearningCycle;
import com.karmalearn.repository.CompetencyProfileRepository;
import com.karmalearn.repository.LearningCycleRepository;
import com.karmalearn.service.AuthService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
class CycleControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private LearningCycleRepository learningCycleRepository;

    @Autowired
    private CompetencyProfileRepository competencyProfileRepository;

    @Autowired
    private AuthService authService;

    @MockitoBean
    private KarmaLearnAiClient aiClient;

    private String arunToken() {
        return "Bearer " + authService.generateJwtToken("LEARNER-ARUN-001", "arun@gmail.com", "LEARNER", 3600);
    }

    @Test
    void testRunCycleSuccess() throws Exception {
        LearnerProfileDto profile = LearnerProfileDto.builder()
                .learnerId("LEARNER-ARUN-001")
                .name("Arun Kumar")
                .role("Statistical Officer")
                .department("Official Statistics")
                .experienceYears(4)
                .build();

        CycleResponse mockResponse = CycleResponse.builder()
                .cycleId("CYCLE-TEST-001")
                .learnerProfile(profile)
                .cycleStatus("completed")
                .cycleSummary("End-to-end continuous learning completed with significant competency gain.")
                .updatedCompetencyProfile(Map.of(
                        "Statistical Analysis", 72.0,
                        "Data Visualization", 67.0,
                        "Python", 38.0
                ))
                .build();

        when(aiClient.runLearningCycle(any())).thenReturn(mockResponse);

        CycleAppRequest request = CycleAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .assessmentQuestionCount(10)
                .quizQuestionCount(5)
                .demoDocument("sample_docs/Introduction_to_Data_Visualization.pdf")
                .answerStrategy("mixed")
                .quizAnswerStrategy("perfect")
                .build();

        mockMvc.perform(post("/api/learning/cycle")
                .header("Authorization", arunToken())
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.cycle_id").value("CYCLE-TEST-001"))
                .andExpect(jsonPath("$.cycle_status").value("completed"))
                .andExpect(jsonPath("$.updated_competency_profile['Data Visualization']").value(67.0));

        // Verify that database was updated with new competency score
        CompetencyProfile updatedProfile = competencyProfileRepository
                .findByLearnerIdAndCompetency("LEARNER-ARUN-001", "Data Visualization")
                .orElseThrow();
        assertEquals(67.0, updatedProfile.getScore(), 0.01);
    }

    @Test
    void testGetCycleSuccess() throws Exception {
        LearningCycle cycle = LearningCycle.builder()
                .cycleId("CYCLE-GET-001")
                .learnerId("LEARNER-ARUN-001")
                .cycleStatus("completed")
                .cycleSummary("Cycle summary test")
                .build();
        learningCycleRepository.save(cycle);

        mockMvc.perform(get("/api/learning/cycle/CYCLE-GET-001")
                        .header("Authorization", arunToken()))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.cycleId").value("CYCLE-GET-001"))
                .andExpect(jsonPath("$.cycleStatus").value("completed"));
    }

    @Test
    void testGetCycleNotFound() throws Exception {
        mockMvc.perform(get("/api/learning/cycle/CYCLE-NON-EXISTENT")
                        .header("Authorization", arunToken()))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.status").value(404));
    }

    @Test
    void testRunCycleRecordsSpringAndAiTimingTelemetry() throws Exception {
        LearnerProfileDto profile = LearnerProfileDto.builder()
                .learnerId("LEARNER-ARUN-001")
                .name("Arun Kumar")
                .role("Statistical Officer")
                .department("Official Statistics")
                .experienceYears(4)
                .build();

        CycleResponse mockResponse = CycleResponse.builder()
                .cycleId("CYCLE-TIME-001")
                .learnerProfile(profile)
                .cycleStatus("completed")
                .cycleSummary("Completed telemetry test.")
                .timings(Map.of("total_duration_ms", 42.5))
                .updatedCompetencyProfile(Map.of("Data Visualization", 72.0))
                .build();

        when(aiClient.runLearningCycle(any())).thenReturn(mockResponse);

        CycleAppRequest request = CycleAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .build();

        mockMvc.perform(post("/api/learning/cycle")
                .header("Authorization", arunToken())
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.timings.ai_internal_duration_ms").value(42.5))
                .andExpect(jsonPath("$.timings.ai_service_http_ms").isNumber())
                .andExpect(jsonPath("$.timings.spring_boot_db_read_ms").isNumber())
                .andExpect(jsonPath("$.timings.spring_boot_db_write_ms").isNumber())
                .andExpect(jsonPath("$.timings.spring_boot_total_ms").isNumber())
                .andExpect(jsonPath("$.timings.total_duration_ms").isNumber());
    }

    @Test
    void testFailedCycleDoesNotOverwritePersistedCompetencies() throws Exception {
        double beforeScore = competencyProfileRepository
                .findByLearnerIdAndCompetency("LEARNER-ARUN-001", "Python")
                .orElseThrow().getScore();

        CycleResponse failedMock = CycleResponse.builder()
                .cycleId("CYCLE-FAIL-001")
                .cycleStatus("failed")
                .failedStage("DOCUMENT_ANALYSIS")
                .errorMessage("Document invalid")
                .cycleSummary("Failed in stage 5")
                .updatedCompetencyProfile(Map.of("Python", 1.0))
                .build();

        when(aiClient.runLearningCycle(any())).thenReturn(failedMock);

        CycleAppRequest request = CycleAppRequest.builder()
                .learnerId("LEARNER-ARUN-001")
                .build();

        mockMvc.perform(post("/api/learning/cycle")
                .header("Authorization", arunToken())
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.cycle_status").value("failed"));

        double afterScore = competencyProfileRepository
                .findByLearnerIdAndCompetency("LEARNER-ARUN-001", "Python")
                .orElseThrow().getScore();
        assertEquals(beforeScore, afterScore, 0.01);
    }
}