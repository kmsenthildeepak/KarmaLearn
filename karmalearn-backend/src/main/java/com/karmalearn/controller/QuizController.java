package com.karmalearn.controller;

import com.karmalearn.dto.quiz.QuizEvaluateAppRequest;
import com.karmalearn.dto.quiz.QuizEvaluateResponse;
import com.karmalearn.dto.quiz.QuizGenerateAppRequest;
import com.karmalearn.dto.quiz.QuizGenerateResponse;
import com.karmalearn.entity.QuizSession;
import com.karmalearn.service.AuthService;
import com.karmalearn.service.QuizService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/quizzes")
@Tag(name = "Quiz & RAG Intelligence", description = "Endpoints for generating grounded MCQs from documents and evaluating quiz answers with pedagogical feedback")
public class QuizController {

    private final QuizService quizService;
    private final AuthService authService;

    public QuizController(QuizService quizService, AuthService authService) {
        this.quizService = quizService;
        this.authService = authService;
    }

    @PostMapping("/generate")
    @Operation(summary = "Generate grounded quiz", description = "Generates MCQs grounded in document chunks via FAISS semantic retrieval")
    public ResponseEntity<QuizGenerateResponse> generateQuiz(
            @Valid @RequestBody QuizGenerateAppRequest request,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.validateLearnerMutationAccess(authHeader, request.getLearnerId());
        QuizGenerateResponse response = quizService.generateQuiz(request);
        return ResponseEntity.ok(response);
    }

    @PostMapping("/{quizId}/evaluate")
    @Operation(summary = "Evaluate quiz answers", description = "Evaluates learner answers deterministically and returns pedagogical AI feedback")
    public ResponseEntity<QuizEvaluateResponse> evaluateQuiz(
            @PathVariable String quizId,
            @Valid @RequestBody QuizEvaluateAppRequest request,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.parseAndVerifyJwt(authHeader);
        QuizSession session = quizService.getQuizSession(quizId);
        authService.validateLearnerMutationAccess(authHeader, session.getLearnerId());
        if (request != null && request.getLearnerId() != null && !request.getLearnerId().isBlank()) {
            authService.validateLearnerMutationAccess(authHeader, request.getLearnerId());
        }
        QuizEvaluateResponse response = quizService.evaluateQuiz(quizId, request);
        return ResponseEntity.ok(response);
    }

    @GetMapping("/{quizId}")
    @Operation(summary = "Get quiz session", description = "Retrieves stored quiz session metadata, score, and feedback")
    public ResponseEntity<QuizSession> getQuiz(
            @PathVariable String quizId,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {
        authService.parseAndVerifyJwt(authHeader);
        QuizSession session = quizService.getQuizSession(quizId);
        authService.validateLearnerReadAccess(authHeader, session.getLearnerId());
        return ResponseEntity.ok(session);
    }
}
