package com.karmalearn.client;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.karmalearn.dto.assessment.AssessmentEvaluateAiRequest;
import com.karmalearn.dto.assessment.AssessmentEvaluateResponse;
import com.karmalearn.dto.assessment.AssessmentGenerateAiRequest;
import com.karmalearn.dto.assessment.AssessmentResponse;
import com.karmalearn.dto.competency.CompetencyAnalyzeAiRequest;
import com.karmalearn.dto.competency.CompetencyAnalyzeResponse;
import com.karmalearn.dto.competency.CompetencyUpdateAiRequest;
import com.karmalearn.dto.competency.CompetencyUpdateResponse;
import com.karmalearn.dto.cycle.CycleAiRequest;
import com.karmalearn.dto.cycle.CycleResponse;
import com.karmalearn.dto.document.DocumentAnalysisResponse;
import com.karmalearn.dto.learning.LearningRecommendAiRequest;
import com.karmalearn.dto.learning.LearningRecommendResponse;
import com.karmalearn.dto.quiz.QuizEvaluateAiRequest;
import com.karmalearn.dto.quiz.QuizEvaluateResponse;
import com.karmalearn.dto.quiz.QuizGenerateAiRequest;
import com.karmalearn.dto.quiz.QuizGenerateResponse;
import com.karmalearn.exception.AiServiceException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.HttpStatusCodeException;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.multipart.MultipartFile;

import java.util.Map;

@Component
public class KarmaLearnAiClient {

    private static final Logger logger = LoggerFactory.getLogger(KarmaLearnAiClient.class);

    private final RestClient aiRestClient;
    private final ObjectMapper errorMapper = new ObjectMapper();

    public KarmaLearnAiClient(RestClient aiRestClient) {
        this.aiRestClient = aiRestClient;
    }

    private String extractAiErrorMessage(HttpStatusCodeException ex) {
        String body = ex.getResponseBodyAsString();
        if (body != null && !body.isBlank()) {
            try {
                JsonNode node = errorMapper.readTree(body);
                if (node.has("detail") && node.get("detail").isTextual()) {
                    return node.get("detail").asText();
                }
                if (node.has("message") && node.get("message").isTextual()) {
                    return node.get("message").asText();
                }
            } catch (Exception ignored) {
            }
        }
        return "KarmaLearn AI service error: " + ex.getMessage();
    }

    public AssessmentResponse generateAssessment(AssessmentGenerateAiRequest request) {
        return executePost("/ai/assessment/generate", request, AssessmentResponse.class);
    }

    public AssessmentResponse getAssessment(String assessmentId) {
        try {
            return aiRestClient.get()
                    .uri("/ai/assessment/{assessment_id}", assessmentId)
                    .accept(MediaType.APPLICATION_JSON)
                    .retrieve()
                    .body(AssessmentResponse.class);
        } catch (ResourceAccessException ex) {
            logger.error("AI service connection failed for getAssessment: {}", ex.getMessage());
            throw new AiServiceException("KarmaLearn AI service unavailable", 503);
        } catch (HttpStatusCodeException ex) {
            logger.error("AI service HTTP error {}: {}", ex.getStatusCode(), ex.getResponseBodyAsString());
            throw new AiServiceException(extractAiErrorMessage(ex), ex.getStatusCode().value());
        } catch (Exception ex) {
            logger.error("AI service unexpected error: {}", ex.getMessage());
            throw new AiServiceException("KarmaLearn AI service unavailable: " + ex.getMessage(), 503);
        }
    }

    public AssessmentEvaluateResponse evaluateAssessment(AssessmentEvaluateAiRequest request) {
        return executePost("/ai/assessment/evaluate", request, AssessmentEvaluateResponse.class);
    }

    public CompetencyAnalyzeResponse analyzeCompetencies(CompetencyAnalyzeAiRequest request) {
        return executePost("/ai/competency/analyze", request, CompetencyAnalyzeResponse.class);
    }

    public CompetencyUpdateResponse updateCompetency(CompetencyUpdateAiRequest request) {
        return executePost("/ai/competency/update", request, CompetencyUpdateResponse.class);
    }

    public LearningRecommendResponse recommendLearning(LearningRecommendAiRequest request) {
        return executePost("/ai/learning/recommend", request, LearningRecommendResponse.class);
    }

    public DocumentAnalysisResponse analyzeDocument(MultipartFile file) {
        try {
            MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
            ByteArrayResource resource = new ByteArrayResource(file.getBytes()) {
                @Override
                public String getFilename() {
                    return file.getOriginalFilename() != null ? file.getOriginalFilename() : "document.pdf";
                }
            };
            body.add("file", resource);

            return aiRestClient.post()
                    .uri("/ai/document/analyze")
                    .contentType(MediaType.MULTIPART_FORM_DATA)
                    .body(body)
                    .retrieve()
                    .body(DocumentAnalysisResponse.class);
        } catch (ResourceAccessException ex) {
            logger.error("AI service connection failed for analyzeDocument: {}", ex.getMessage());
            throw new AiServiceException("KarmaLearn AI service unavailable", 503);
        } catch (HttpStatusCodeException ex) {
            logger.error("AI service HTTP error {}: {}", ex.getStatusCode(), ex.getResponseBodyAsString());
            throw new AiServiceException(extractAiErrorMessage(ex), ex.getStatusCode().value());
        } catch (Exception ex) {
            logger.error("AI service document upload failed: {}", ex.getMessage());
            throw new AiServiceException("KarmaLearn AI service unavailable: " + ex.getMessage(), 503);
        }
    }

    public QuizGenerateResponse generateQuiz(QuizGenerateAiRequest request) {
        return executePost("/ai/quiz/generate", request, QuizGenerateResponse.class);
    }

    public QuizEvaluateResponse evaluateQuiz(QuizEvaluateAiRequest request) {
        return executePost("/ai/quiz/evaluate", request, QuizEvaluateResponse.class);
    }

    public CycleResponse runLearningCycle(CycleAiRequest request) {
        return executePost("/ai/learning/cycle", request, CycleResponse.class);
    }

    @SuppressWarnings("unchecked")
    public boolean checkAiHealth() {
        try {
            Map<String, Object> resp = aiRestClient.get()
                    .uri("/health")
                    .retrieve()
                    .body(Map.class);
            return resp != null && "healthy".equalsIgnoreCase((String) resp.get("status"));
        } catch (Exception e) {
            logger.warn("Health check to AI service failed: {}", e.getMessage());
            return false;
        }
    }

    private <T, R> R executePost(String path, T requestBody, Class<R> responseClass) {
        try {
            return aiRestClient.post()
                    .uri(path)
                    .contentType(MediaType.APPLICATION_JSON)
                    .accept(MediaType.APPLICATION_JSON)
                    .body(requestBody)
                    .retrieve()
                    .body(responseClass);
        } catch (ResourceAccessException ex) {
            logger.error("AI service connection failed for {}: {}", path, ex.getMessage());
            throw new AiServiceException("KarmaLearn AI service unavailable", 503);
        } catch (HttpStatusCodeException ex) {
            logger.error("AI service HTTP error for {} status {}: {}", path, ex.getStatusCode(), ex.getResponseBodyAsString());
            throw new AiServiceException(extractAiErrorMessage(ex), ex.getStatusCode().value());
        } catch (Exception ex) {
            logger.error("AI service unexpected error for {}: {}", path, ex.getMessage());
            throw new AiServiceException("KarmaLearn AI service unavailable: " + ex.getMessage(), 503);
        }
    }
}
