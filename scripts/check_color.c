/* CPU smoke test for the actual DCTL math. Requires a C99 compiler.
 * This shim does not emulate a grading application's color management. */
#include <math.h>
#include <stdio.h>

typedef struct { float x, y, z; } float3;
#define __DEVICE__ static
#define _log10f log10f
#define make_float3(r,g,b) ((float3){(r),(g),(b)})
#include "../plugins/Linear2020_to_RWG_Log3G10.dctl"

static double reference(double x) {
    return x < -0.01 ? 15.192688599 * (x + 0.01)
                     : 0.224282 * log10(1 + 155.975327 * (x + 0.01));
}

int main(void) {
    const float values[] = {-0.02f, -0.01f, 0, 0.18f, 1, 4};
    double worst = 0;
    for (size_t i = 0; i < sizeof values / sizeof values[0]; ++i) {
        float v = values[i];
        float3 p = transform(1, 1, 0, 0, v, v, v);
        double ref = reference(v);
        float channels[] = {p.x, p.y, p.z};
        for (int k = 0; k < 3; k++) {
            double err = fabs(channels[k] - ref);
            if (!isfinite(err) || err > 1e-6) {
                fprintf(stderr, "Mismatch at %.5f, channel %d, error %.9g\n", v, k, err);
                return 1;
            }
            worst = fmax(worst, err);
        }
    }
    printf("PASS: 6 neutral inputs, 18 channels, maximum absolute error %.9g\n", worst);
    return 0;
}
