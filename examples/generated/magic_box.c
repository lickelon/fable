#include <stdio.h>
#include <string.h>

static int fable_double_int(int x) {
    return x * 2;
}

static void fable_double_string(const char *in, char *out, size_t out_sz) {
    snprintf(out, out_sz, "%s%s", in, in);
}

int main(void) {
    int num_in;
    char str_in[128];

    scanf("%d", &num_in);
    scanf("%127s", str_in);

    int num_out = fable_double_int(num_in);

    char str_out[256];
    fable_double_string(str_in, str_out, sizeof str_out);

    for (int i = 0; i < num_out; i++) {
        printf("%s", str_out);
    }

    printf("\n");
    return 0;
}
