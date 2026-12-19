FROM gcr.io/oss-fuzz-base/base-builder-python:v1@sha256:082662bb4b0e1e1335bf1856ee2cfeee2198b1bf6f9314b534495f535f354726

# OSS-Fuzz's Python fuzzer runtime requires root; this build-only image follows
# that framework contract and does not contain application runtime services.
COPY aven $SRC/aven
COPY fuzz $SRC/fuzz
COPY .clusterfuzzlite/build.sh $SRC/build.sh
WORKDIR $SRC
