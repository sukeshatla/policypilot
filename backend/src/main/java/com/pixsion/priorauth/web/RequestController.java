package com.pixsion.priorauth.web;

import com.pixsion.priorauth.service.RequestService;
import com.pixsion.priorauth.web.Dtos.*;
import jakarta.validation.Valid;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/requests")
public class RequestController {
    private final RequestService service;

    public RequestController(RequestService service) { this.service = service; }

    private static boolean isReviewer(Authentication a) {
        return a.getAuthorities().stream().anyMatch(g -> g.getAuthority().equals("ROLE_REVIEWER"));
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public RequestView create(@Valid @RequestBody CreateRequest in, Authentication auth) {
        return service.create(in, auth.getName());
    }

    @GetMapping
    public List<RequestSummary> list(Authentication auth) {
        return service.list(auth.getName(), isReviewer(auth));
    }

    @GetMapping("/{id}")
    public RequestView get(@PathVariable UUID id, Authentication auth) {
        return service.get(id, auth.getName(), isReviewer(auth));
    }

    @PostMapping("/{id}/analyze")
    public RequestView analyze(@PathVariable UUID id, Authentication auth) {
        return service.analyze(id, auth.getName(), isReviewer(auth));
    }

    @PostMapping("/{id}/decision")
    @PreAuthorize("hasRole('REVIEWER')")
    public RequestView decide(@PathVariable UUID id, @Valid @RequestBody DecisionRequest in, Authentication auth) {
        return service.decide(id, in.decision(), in.reason(), auth.getName());
    }

    @GetMapping("/{id}/audit")
    public List<AuditView> audit(@PathVariable UUID id, Authentication auth) {
        return service.auditTrail(id, auth.getName(), isReviewer(auth));
    }
}
