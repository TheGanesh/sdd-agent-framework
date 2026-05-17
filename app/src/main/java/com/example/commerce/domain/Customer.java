package com.example.commerce.domain;

import jakarta.persistence.*;

@Entity
@Table(name = "customers")
public class Customer {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false)
    private String name;

    @Column(nullable = false, unique = true)
    private String email;

    @Column(name = "eligibility_score", nullable = false)
    private int eligibilityScore;

    public Customer() {}

    public Customer(String name, String email, int eligibilityScore) {
        this.name = name;
        this.email = email;
        this.eligibilityScore = eligibilityScore;
    }

    public Long getId() { return id; }
    public String getName() { return name; }
    public String getEmail() { return email; }
    public int getEligibilityScore() { return eligibilityScore; }
}
