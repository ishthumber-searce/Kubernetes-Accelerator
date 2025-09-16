FROM golang:1.20 AS builder
MAINTAINER dev@example.com
LABEL version="1.0"
LABEL description="build"
ARG VERSION=1.0.0
ENV GO_ENV=production
WORKDIR /app
COPY go.mod .
COPY go.sum .
COPY . .
RUN go mod download
RUN go build -o main .
ONBUILD nan
SHELL ["/bin/sh","-c"]
STOPSIGNAL nan
USER root
HEALTHCHECK nan

FROM alpine:3.18 AS final
MAINTAINER nan
LABEL maintainer="team,org=example"
ARG BUILD_DATE=2025-09-12
WORKDIR /
COPY --from=builder /app/main .
RUN apk add --no-cache ca-certificates tzdata
ONBUILD RUN echo hello
STOPSIGNAL SIGTERM
USER appuser
VOLUME ["/data"]
VOLUME ["/config"]
EXPOSE 8080
HEALTHCHECK CMD wget -qO- http://localhost:8080/health || exit 1
ENTRYPOINT ["./main"]