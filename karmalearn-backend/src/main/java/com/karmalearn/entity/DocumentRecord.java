package com.karmalearn.entity;

import jakarta.persistence.*;
import lombok.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "document_records", indexes = {
    @Index(name = "idx_doc_id", columnList = "documentId", unique = true),
    @Index(name = "idx_doc_learner", columnList = "learnerId")
})
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class DocumentRecord {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(length = 64)
    private String learnerId;

    @Column(nullable = false, unique = true, length = 64)
    private String documentId;

    @Column(nullable = false, length = 256)
    private String filename;

    @Column(length = 32)
    private String fileType;

    private Long fileSizeBytes;

    private Integer pageOrSlideCount;

    private Integer totalChunks;

    @Lob
    @Column(columnDefinition = "LONGTEXT")
    private String topicsJson;

    @Lob
    @Column(columnDefinition = "LONGTEXT")
    private String competencyMappingsJson;

    @Column(nullable = false)
    private LocalDateTime uploadedAt;

    @PrePersist
    protected void onCreate() {
        this.uploadedAt = LocalDateTime.now();
    }
}
