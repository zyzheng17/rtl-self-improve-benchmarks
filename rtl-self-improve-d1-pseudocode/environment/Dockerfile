FROM eda/toolchain:yosys0.58-sta9c9b565
WORKDIR /app

COPY work/ /app/work/
COPY work/int_sqrt2.v /app/original/int_sqrt2.v
COPY flow /app/flow/
COPY baseline.json /app/baseline.json

RUN mkdir -p /app/output
