# Spring Boot Conventions (Commerce API)

The agent must follow these conventions. Deviations are flagged by the Verifier.

## Package layout
- `com.example.commerce.controller` — REST controllers only. No business logic.
- `com.example.commerce.service` — Business logic. Stateless `@Service` classes.
- `com.example.commerce.repository` — Spring Data JPA interfaces. No method bodies unless `@Query`.
- `com.example.commerce.domain` — JPA entities and enums. No Spring annotations beyond JPA.
- `com.example.commerce.dto` — Request/response objects. Plain POJOs.
- `com.example.commerce.exception` — Custom exceptions and `@RestControllerAdvice`.
- `com.example.commerce.config` — `@Configuration` classes only.

## Controllers
- Use `@RestController` + `@RequestMapping("/api/<resource>")`.
- Constructor injection only. No `@Autowired` on fields.
- Validate request bodies with `@Valid`.
- Return DTOs (`*Response`), never entities.
- For creation: `POST` returns `201 Created` + `Location` header (see `OrderController`).

## Services
- Constructor injection only.
- Throw domain exceptions (`NotFoundException`, `BusinessRuleException`), not `ResponseStatusException`.
- Keep transactional boundary at service methods (`@Transactional` when modifying multiple entities).

## Entities
- One `@Entity` per file. `nullable = false` on every non-optional column.
- Use `@Enumerated(EnumType.STRING)` for enum columns.
- Provide a no-arg constructor (JPA requirement) and a parameterized constructor for tests.
- Setters only on fields that legitimately change (e.g., `Order.status`). Default to immutable getters.

## DTOs
- Validation annotations on request DTOs.
- Static `from(Entity)` factory on response DTOs (see `OrderResponse`).

## Exceptions
- Reuse `NotFoundException` (404) and `BusinessRuleException` (422). Don't introduce new HTTP status mapping without updating `GlobalExceptionHandler`.
- Business rule errors carry a stable `code` (e.g., `ELIGIBILITY_FAILED`) for downstream consumers.

## Tests
- Service tests use Mockito (see `OrderServiceTest`).
- Controller tests use `@WebMvcTest`.
- Integration tests use `@SpringBootTest`.
- Test method names: `methodUnderTest_expectedBehaviour_givenCondition`.
- Use AssertJ (`assertThat`) for assertions.

## What NOT to do
- Do not introduce Lombok. The codebase is plain Java by choice.
- Do not introduce `RestTemplate`. If outbound HTTP is needed, use `WebClient` (and add it to the spec).
- Do not log at INFO level inside hot paths.
- Do not catch `Exception`. Catch the specific type or let it propagate.
