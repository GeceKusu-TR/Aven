FROM gcr.io/oss-fuzz-base/base-builder-python:v1@sha256:62215c08c04ea0ecbcde2fce8ec7f841953914a6213d7c424613d94352f06195

# OSS-Fuzz's Python fuzzer runtime requires root; this build-only image follows
# that framework contract and does not contain application runtime services.
COPY aven $SRC/aven
COPY fuzz $SRC/fuzz
COPY .clusterfuzzlite/build.sh $SRC/build.sh
WORKDIR $SRC
