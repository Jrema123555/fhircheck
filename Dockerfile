FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends openjdk-21-jre-headless curl \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir .

# Bake the HL7 validator into the image so containers start without downloading it.
ENV FHIRCHECK_CACHE=/opt/fhircheck-cache
RUN mkdir -p "$FHIRCHECK_CACHE" \
 && curl -fsSL -o "$FHIRCHECK_CACHE/validator_cli.jar" \
    https://github.com/hapifhir/org.hl7.fhir.core/releases/latest/download/validator_cli.jar

WORKDIR /data
ENTRYPOINT ["fhircheck"]
CMD ["--help"]
