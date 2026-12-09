# Imagen académica independiente: preserva el Dockerfile original.
FROM golang:1.26.11-bookworm AS build
WORKDIR /src
COPY . .
RUN CGO_ENABLED=0 go build -mod=vendor -trimpath -ldflags='-s -w' -o /out/tape ./tape
FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*
COPY --from=build /out/tape /usr/local/bin/tape
WORKDIR /work
USER 65534:65534
LABEL org.opencontainers.image.title="Tape DevOps IA - academic demonstration" org.opencontainers.image.description="Experimental CLI; scoped checks, not a production release"
ENTRYPOINT ["/usr/local/bin/tape"]
