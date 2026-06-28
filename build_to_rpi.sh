#!/usr/bin/env bash
docker buildx build --no-cache -t shairplay-marshallstanmore2 --output type=docker,dest=- . | ssh marshall -- docker load
