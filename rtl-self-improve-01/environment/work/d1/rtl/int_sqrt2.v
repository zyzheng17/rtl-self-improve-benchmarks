module int_sqrt2 (
    input signed [15:0] in_0,
    output signed [7:0] out
);
    reg [15:0] x;
    reg [7:0] result;
    reg [7:0] trial;
    integer i;

    assign out = result;

    always @(*) begin
        if (in_0 < 0) begin
            result = 0;
        end else begin
            x = in_0;
            result = 0;

            for (i = 7; i >= 0; i = i - 1) begin
                trial = result | (1 << i);
                if (trial * trial <= x)
                    result = trial;
            end
        end
    end
endmodule