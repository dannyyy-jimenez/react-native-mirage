FROM reactnativecommunity/react-native-android@sha256:e817ea1959719c97c05adbc55348ebe21d286cec2caed1f18ad3c4b88c08cbf7
USER root
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      clang-14 libicu-dev libssl-dev \
    && rm -rf /var/lib/apt/lists/*
ENV MIRAGE_RN_ROOT=/mirage/.build/react-native
WORKDIR /mirage
COPY scripts/ scripts/
COPY fixtures/ fixtures/
COPY profiles/ profiles/
COPY runtime/ runtime/
RUN scripts/build-linux.sh
