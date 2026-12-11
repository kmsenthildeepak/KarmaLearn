package com.karmalearn.controller;

import com.karmalearn.client.KarmaLearnAiClient;
import com.karmalearn.dto.document.CompetencyMappingDto;
import com.karmalearn.dto.document.DocumentAnalysisResponse;
import com.karmalearn.exception.AiServiceException;
import com.karmalearn.service.AuthService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.web.servlet.MockMvc;

import java.util.List;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
class DocumentControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private AuthService authService;

    @MockitoBean
    private KarmaLearnAiClient aiClient;

    private String arunToken() {
        return "Bearer " + authService.generateJwtToken("LEARNER-ARUN-001", "arun@gmail.com", "LEARNER", 3600);
    }

    @Test
    void testAnalyzeDocumentSuccess() throws Exception {
        CompetencyMappingDto mapping = CompetencyMappingDto.builder()
                .competency("Data Visualization")
                .confidence(0.95)
                .build();

        DocumentAnalysisResponse mockResponse = DocumentAnalysisResponse.builder()
                .documentId("DOC-TEST-001")
                .filename("test_charts.pdf")
                .fileType("pdf")
                .pageOrSlideCount(5)
                .totalChunks(12)
                .topicsDetected(List.of("Bar Charts", "Scatter Plots"))
                .competencyMappings(List.of(mapping))
                .message("Document successfully processed and indexed")
                .build();

        when(aiClient.analyzeDocument(any())).thenReturn(mockResponse);

        MockMultipartFile file = new MockMultipartFile(
                "file",
                "test_charts.pdf",
                "application/pdf",
                "%PDF-1.4 dummy content for unit test".getBytes()
        );

        mockMvc.perform(multipart("/api/documents/analyze")
                .file(file)
                .param("learnerId", "LEARNER-ARUN-001")
                .header("Authorization", arunToken()))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.document_id").value("DOC-TEST-001"))
                .andExpect(jsonPath("$.filename").value("test_charts.pdf"))
                .andExpect(jsonPath("$.file_type").value("pdf"))
                .andExpect(jsonPath("$.total_chunks").value(12));
    }

    @Test
    void testAnalyzeDocumentEmptyFile() throws Exception {
        MockMultipartFile emptyFile = new MockMultipartFile(
                "file",
                "empty.pdf",
                "application/pdf",
                new byte[0]
        );

        mockMvc.perform(multipart("/api/documents/analyze").file(emptyFile)
                .header("Authorization", arunToken()))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.status").value(400));
    }

    @Test
    void testAnalyzeDocumentUnsupportedType() throws Exception {
        MockMultipartFile unsupportedFile = new MockMultipartFile(
                "file",
                "malicious.exe",
                "application/octet-stream",
                "binary content".getBytes()
        );

        mockMvc.perform(multipart("/api/documents/analyze").file(unsupportedFile)
                .header("Authorization", arunToken()))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.status").value(400))
                .andExpect(jsonPath("$.message").value("Unsupported file type. Allowed: .pdf, .ppt, .pptx, .doc, .docx"));
    }

    @Test
    void testAnalyzeDocumentAiError() throws Exception {
        when(aiClient.analyzeDocument(any())).thenThrow(new AiServiceException("KarmaLearn AI service unavailable", 503));

        MockMultipartFile file = new MockMultipartFile(
                "file",
                "valid.pdf",
                "application/pdf",
                "%PDF-1.4 dummy content".getBytes()
        );

        mockMvc.perform(multipart("/api/documents/analyze").file(file)
                .header("Authorization", arunToken()))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.status").value(503));
    }
}