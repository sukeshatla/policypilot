package com.pixsion.priorauth.domain;

import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;

/** Append-only record of who did what. Never put clinical notes or identifiers in {@code detail}. */
@Entity
@Table(name = "audit_event")
public class AuditEvent {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY) private Long id;
    @Column(name = "request_id", nullable = false) private UUID requestId;
    @Column(nullable = false) private String actor;
    @Column(nullable = false) private String action;
    private String detail;
    @Column(name = "created_at", nullable = false) private Instant createdAt;

    protected AuditEvent() {}

    public AuditEvent(UUID requestId, String actor, String action, String detail) {
        this.requestId = requestId; this.actor = actor; this.action = action;
        this.detail = detail == null ? null : detail.substring(0, Math.min(detail.length(), 500));
        this.createdAt = Instant.now();
    }

    public Long getId() { return id; }
    public UUID getRequestId() { return requestId; }
    public String getActor() { return actor; }
    public String getAction() { return action; }
    public String getDetail() { return detail; }
    public Instant getCreatedAt() { return createdAt; }
}
