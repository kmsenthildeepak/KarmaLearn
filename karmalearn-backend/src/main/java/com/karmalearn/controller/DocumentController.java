package com.karmalearn.controller;

import com.karmalearn.dto.document.DocumentAnalysisResponse;
import com.karmalearn.service.AuthService;
import com.karmalearn.service.DocumentService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.util.Arrays;
import java.util.List;

@RestController
@RequestMapping("/api/documents")
@Tag(name = "Document Intelligence", description = "Endpoints for uploading and analyzing official training materials (PDF, PPTX, DOCX)")
public class DocumentController {

    private static final List<String> ALLOWED_EXTENSIONS = Arrays.asList(
            ".pdf", ".ppt", ".pptx", ".doc", ".docx"
    );

    private final DocumentService documentService;
    private final AuthService authService;

    public DocumentController(DocumentService documentService, AuthService authService) {
        this.documentService = documentService;
        this.authService = authService;
    }

    @PostMapping(value = "/analyze", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    @Operation(summary = "Upload and analyze learning document", description = "Extracts text, segments chunks, extracts topics, creates FAISS embeddings, and maps to competencies")
    public ResponseEntity<DocumentAnalysisResponse> analyzeDocument(
            @RequestParam("file") MultipartFile file,
            @RequestParam(value = "learnerId", required = false) String learnerId,
            @RequestHeader(value = "Authorization", required = false) String authHeader) {

        AuthService.JwtClaims claims = authService.parseAndVerifyJwt(authHeader);
        String effectiveLearnerId = (learnerId != null && !learnerId.isBlank()) ? learnerId : claims.learnerId();
        authService.validateLearnerMutationAccess(authHeader, effectiveLearnerId);

        if (file == null || file.isEmpty()) {
            throw new IllegalArgumentException("Uploaded file cannot be null or empty");
        }

        String originalFilename = file.getOriginalFilename();
        if (originalFilename == null || originalFilename.isBlank()) {
            throw new IllegalArgumentException("Filename cannot be blank");
        }
        if (originalFilename.contains("..") || originalFilename.contains("/") || originalFilename.contains("\\") || originalFilename.contains("\0")) {
            throw new IllegalArgumentException("Invalid filename path characters detected");
        }

        String lowerName = originalFilename.toLowerCase();
        boolean hasValidExt = ALLOWED_EXTENSIONS.stream().anyMatch(lowerName::endsWith);
        if (!hasValidExt) {
            throw new IllegalArgumentException("Unsupported file type. Allowed: .pdf, .ppt, .pptx, .doc, .docx");
        }

        validateFileMagicSignature(file, lowerName);

        DocumentAnalysisResponse response = documentService.analyzeDocument(file, effectiveLearnerId);
        return ResponseEntity.ok(response);
    }

    private void validateFileMagicSignature(MultipartFile file, String lowerName) {
        try {
            byte[] bytes = file.getBytes();
            if (lowerName.endsWith(".pdf")) {
                String head = new String(bytes, 0, Math.min(bytes.length, 32), java.nio.charset.StandardCharsets.ISO_8859_1).trim();
                if (!head.startsWith("%PDF-")) {
                    throw new IllegalArgumentException("Invalid PDF file header signature");
                }
            } else if (lowerName.endsWith(".docx") || lowerName.endsWith(".pptx")) {
                if (bytes.length < 2 || bytes[0] != 'P' || bytes[1] != 'K') {
                    throw new IllegalArgumentException("Invalid Office OOXML file signature");
                }
            } else if (lowerName.endsWith(".doc") || lowerName.endsWith(".ppt")) {
                boolean isOle = bytes.length >= 4 && (bytes[0] & 0xFF) == 0xD0 && (bytes[1] & 0xFF) == 0xCF
                        && (bytes[2] & 0xFF) == 0x11 && (bytes[3] & 0xFF) == 0xE0;
                boolean isZip = bytes.length >= 2 && bytes[0] == 'P' && bytes[1] == 'K';
                if (!isOle && !isZip) {
                    throw new IllegalArgumentException("Invalid legacy Office document signature");
                }
            }
        } catch (IllegalArgumentException iae) {
            throw iae;
        } catch (Exception e) {
            throw new IllegalArgumentException("Unable to inspect uploaded file content");
        }
    }
}
