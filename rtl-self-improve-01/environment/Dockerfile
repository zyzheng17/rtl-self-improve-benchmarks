FROM sle-eda/toolchain:yosys0.58-sta9c9b565
# Agent environment: same toolchain the grader uses (Yosys 0.58, OpenSTA 9c9b565, Icarus 12, Nangate45).
RUN apt-get update && apt-get install -y --no-install-recommends tmux git && rm -rf /var/lib/apt/lists/* \
    && useradd -m agent && mkdir -p /app/output /var/lib/ppa_eval && chown -R agent /app /var/lib/ppa_eval
COPY flow /app/flow
COPY work /app/work
COPY baseline.json /app/baseline.json
RUN chmod +x /app/flow/ppa_eval.sh && chown -R agent /app/work /app/output \
    && cd /app/work && git init -q 2>/dev/null || true
WORKDIR /app
