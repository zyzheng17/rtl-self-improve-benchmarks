FROM sle-eda/toolchain:yosys0.58-sta9c9b565
# Verifier image: grader + hidden material baked in. Harbor does not upload tests/ into this image.
COPY . /tests/
RUN chmod +x /tests/test.sh
WORKDIR /app
