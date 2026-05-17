package com.example.commerce.service;

import com.example.commerce.domain.*;
import com.example.commerce.dto.CreateOrderRequest;
import com.example.commerce.exception.BusinessRuleException;
import com.example.commerce.exception.NotFoundException;
import com.example.commerce.repository.CustomerRepository;
import com.example.commerce.repository.OrderRepository;
import com.example.commerce.repository.PhoneRepository;
import com.example.commerce.repository.PlanRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

class OrderServiceTest {

    private OrderRepository orderRepository;
    private CustomerRepository customerRepository;
    private PhoneRepository phoneRepository;
    private PlanRepository planRepository;
    private OrderService service;

    @BeforeEach
    void setUp() {
        orderRepository = mock(OrderRepository.class);
        customerRepository = mock(CustomerRepository.class);
        phoneRepository = mock(PhoneRepository.class);
        planRepository = mock(PlanRepository.class);
        service = new OrderService(orderRepository, customerRepository, phoneRepository, planRepository);
    }

    @Test
    void createOrder_succeedsForEligiblePostpaidCustomer() {
        Customer eligible = new Customer("A", "a@x.com", 80);
        Phone phone = new Phone("Apple", "iPhone 15 Pro", new BigDecimal("999"), true);
        Plan plan = new Plan("Unlimited 5G", new BigDecimal("85"), 999, PlanType.POSTPAID, true);

        when(customerRepository.findById(1L)).thenReturn(Optional.of(eligible));
        when(phoneRepository.findById(1L)).thenReturn(Optional.of(phone));
        when(planRepository.findById(1L)).thenReturn(Optional.of(plan));
        when(orderRepository.save(any(Order.class))).thenAnswer(inv -> inv.getArgument(0));

        CreateOrderRequest req = new CreateOrderRequest();
        req.setCustomerId(1L); req.setPhoneId(1L); req.setPlanId(1L);

        Order saved = service.createOrder(req);
        assertThat(saved.getStatus()).isEqualTo(OrderStatus.CREATED);
        verify(orderRepository).save(any(Order.class));
    }

    @Test
    void createOrder_rejectsLowEligibilityForPostpaid() {
        Customer ineligible = new Customer("B", "b@x.com", 30);
        Phone phone = new Phone("Apple", "iPhone 15 Pro", new BigDecimal("999"), true);
        Plan plan = new Plan("Unlimited 5G", new BigDecimal("85"), 999, PlanType.POSTPAID, true);

        when(customerRepository.findById(1L)).thenReturn(Optional.of(ineligible));
        when(phoneRepository.findById(1L)).thenReturn(Optional.of(phone));
        when(planRepository.findById(1L)).thenReturn(Optional.of(plan));

        CreateOrderRequest req = new CreateOrderRequest();
        req.setCustomerId(1L); req.setPhoneId(1L); req.setPlanId(1L);

        assertThatThrownBy(() -> service.createOrder(req))
                .isInstanceOf(BusinessRuleException.class)
                .hasMessageContaining("eligibility");
    }

    @Test
    void createOrder_throwsWhenCustomerMissing() {
        when(customerRepository.findById(99L)).thenReturn(Optional.empty());
        CreateOrderRequest req = new CreateOrderRequest();
        req.setCustomerId(99L); req.setPhoneId(1L); req.setPlanId(1L);

        assertThatThrownBy(() -> service.createOrder(req))
                .isInstanceOf(NotFoundException.class);
    }
}
