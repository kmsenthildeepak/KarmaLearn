package com.karmalearn.controller;

import com.karmalearn.client.KarmaLearnAiClient;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
class HealthControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @MockitoBean
    private KarmaLearnAiClient aiClient;

    @Test
    void testHealthAllUp() throws Exception {
        when(aiClient.checkAiHealth()).thenReturn(true);

        mockMvc.perform(get("/api/health"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("UP"))
                .andExpect(jsonPath("$.backend").value("UP"))
                .andExpect(jsonPath("$.aiService").value("UP"))
                .andExpect(jsonPath("$.database").value("UP"));
    }

    @Test
    void testHealthAiDown() throws Exception {
        when(aiClient.checkAiHealth()).thenReturn(false);

        mockMvc.perform(get("/api/health"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("UP"))
                .andExpect(jsonPath("$.backend").value("UP"))
                .andExpect(jsonPath("$.aiService").value("DOWN"))
                .andExpect(jsonPath("$.database").value("UP"));
    }
}