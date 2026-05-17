package com.example.commerce.dto;

import com.example.commerce.domain.Order;
import com.example.commerce.domain.OrderStatus;

import java.time.Instant;

public class OrderResponse {
    private Long id;
    private Long customerId;
    private Long phoneId;
    private Long planId;
    private OrderStatus status;
    private Instant createdAt;

    public static OrderResponse from(Order order) {
        OrderResponse r = new OrderResponse();
        r.id = order.getId();
        r.customerId = order.getCustomerId();
        r.phoneId = order.getPhoneId();
        r.planId = order.getPlanId();
        r.status = order.getStatus();
        r.createdAt = order.getCreatedAt();
        return r;
    }

    public Long getId() { return id; }
    public Long getCustomerId() { return customerId; }
    public Long getPhoneId() { return phoneId; }
    public Long getPlanId() { return planId; }
    public OrderStatus getStatus() { return status; }
    public Instant getCreatedAt() { return createdAt; }
}
