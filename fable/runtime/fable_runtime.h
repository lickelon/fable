#ifndef FABLE_RUNTIME_H
#define FABLE_RUNTIME_H

#include <stdio.h>
#include <string.h>

static int fable_runtime_double_int(int x) {
    return x * 2;
}

static void fable_runtime_double_string(const char *in, char *out, size_t out_sz) {
    snprintf(out, out_sz, "%s%s", in, in);
}

#endif
