FROM heroiclabs/nakama-pluginbuilder:3.37.0 AS builder

WORKDIR /backend

COPY go.mod go.sum ./
RUN go mod download

COPY main.go .
RUN go build -buildmode=plugin -trimpath -o ./backend.so .

FROM registry.heroiclabs.com/heroiclabs/nakama:3.37.0

COPY --from=builder /backend/backend.so /nakama/data/modules/
COPY local.yml /nakama/data/
