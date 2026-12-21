#!/bin/sh
set -eu
umask 077
if [ ! -f .env ]; then
  sed "s/^NEO4J_PASSWORD=$/NEO4J_PASSWORD=$(openssl rand -hex 24)/" .env.example > .env
fi
mkdir -p .local
