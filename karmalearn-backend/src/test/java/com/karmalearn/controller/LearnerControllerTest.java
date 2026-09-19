package com.karmalearn.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.learner.LearnerCreateRequest;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
class LearnerControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @MockitoBean
    private KarmaLearnAiClient aiClient;

    @Test
    void testGetLearnerSuccess() throws Exception {
        mockMvc.perform(get("/api/learners/LEARNER-ARUN-001"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.learnerId").value("LEARNER-ARUN-001"))
                .andExpect(jsonPath("$.name").value("Arun Kumar"))
                .andExpect(jsonPath("$.designation").value("Statistical Officer"))
                .andExpect(jsonPath("$.competencies['Statistical Analysis']").value(72.0));
    }

    @Test
    void testGetLearnerNotFound() throws Exception {
        mockMvc.perform(get("/api/learners/NON-EXISTENT"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.status").value(404));
    }

    @Test
    void testCreateLearner() throws Exception {
        LearnerCreateRequest request = LearnerCreateRequest.builder()
                .learnerId("LEARNER-TEST-002")
                .name("Priya Sharma")
                .designation("Senior Analyst")
                .department("Economic Statistics")
                .experienceYears(6)
                .build();

        mockMvc.perform(post("/api/learners")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.learnerId").value("LEARNER-TEST-002"))
                .andExpect(jsonPath("$.name").value("Priya Sharma"));
    }

    @Test
    void testGetLearnerCompetencies() throws Exception {
        mockMvc.perform(get("/api/learners/LEARNER-ARUN-001/competencies"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$").isArray())
                .andExpect(jsonPath("$[?(@.competency == 'Statistical Analysis')].score").value(72.0));
    }
}