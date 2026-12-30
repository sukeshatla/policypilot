package com.pixsion.priorauth.repo;

import com.pixsion.priorauth.domain.PriorAuthRequest;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface PriorAuthRequestRepository extends JpaRepository<PriorAuthRequest, UUID> {
    List<PriorAuthRequest> findAllByOrderByCreatedAtDesc();
    List<PriorAuthRequest> findByCreatedByOrderByCreatedAtDesc(String createdBy);
}
