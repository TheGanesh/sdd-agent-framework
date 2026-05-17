# Sandbox image for Stage C agent evals.
#
# Provides JDK 17 + Maven + git so the agent can edit code, run `mvn verify`,
# and produce a git diff. The Inspect AI runner mounts the working directory
# into /work and runs the agent inside this container.

FROM eclipse-temurin:17-jdk-jammy

RUN apt-get update && apt-get install -y --no-install-recommends \
        maven \
        git \
        curl \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /work

# Pre-warm the Maven dependency cache so individual agent runs don't each
# download the world. Copy only pom.xml first to maximise cache reuse.
COPY app/pom.xml /work/app/pom.xml
RUN mvn -f /work/app/pom.xml -B dependency:go-offline -q || true

ENV MAVEN_OPTS="-Xmx1g"

CMD ["bash"]
