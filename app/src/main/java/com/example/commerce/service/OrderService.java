package com.example.commerce.service;

import com.example.commerce.domain.*;
import com.example.commerce.dto.CreateOrderRequest;
import com.example.commerce.exception.BusinessRuleException;
import com.example.commerce.exception.NotFoundException;
import com.example.commerce.repository.CustomerRepository;
import com.example.commerce.repository.OrderRepository;
import com.example.commerce.repository.PhoneRepository;
import com.example.commerce.repository.PlanRepository;
import org.springframework.stereotype.Service;

@Service
public class OrderService {

    private static final int POSTPAID_MIN_ELIGIBILITY = 60;

    private final OrderRepository orderRepository;
    private final CustomerRepository customerRepository;
    private final PhoneRepository phoneRepository;
    private final PlanRepository planRepository;

    public OrderService(OrderRepository orderRepository,
                        CustomerRepository customerRepository,
                        PhoneRepository phoneRepository,
                        PlanRepository planRepository) {
        this.orderRepository = orderRepository;
        this.customerRepository = customerRepository;
        this.phoneRepository = phoneRepository;
        this.planRepository = planRepository;
    }

    public Order createOrder(CreateOrderRequest request) {
        Customer customer = customerRepository.findById(request.getCustomerId())
                .orElseThrow(() -> new NotFoundException("Customer not found: " + request.getCustomerId()));
        Phone phone = phoneRepository.findById(request.getPhoneId())
                .orElseThrow(() -> new NotFoundException("Phone not found: " + request.getPhoneId()));
        Plan plan = planRepository.findById(request.getPlanId())
                .orElseThrow(() -> new NotFoundException("Plan not found: " + request.getPlanId()));

        if (plan.getType() == PlanType.POSTPAID
                && customer.getEligibilityScore() < POSTPAID_MIN_ELIGIBILITY) {
            throw new BusinessRuleException("ELIGIBILITY_FAILED",
                    "Customer eligibility score below threshold for postpaid plan");
        }

        Order order = new Order(customer.getId(), phone.getId(), plan.getId(), OrderStatus.CREATED);
        return orderRepository.save(order);
    }

    public Order getOrder(Long id) {
        return orderRepository.findById(id)
                .orElseThrow(() -> new NotFoundException("Order not found: " + id));
    }
}
