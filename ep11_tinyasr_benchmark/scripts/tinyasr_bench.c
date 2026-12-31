#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/resource.h>
#include "tinyasr.h"

static double now_sec(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

int main(int argc, char **argv) {
    if (argc < 5) {
        fprintf(stderr, "Usage: %s <model.tzf> <audio.raw> <silero_vad.onnx> <threads> [out_txt]\n", argv[0]);
        return 1;
    }
    const char *model_path = argv[1];
    const char *audio_path = argv[2];
    const char *vad_path = argv[3];
    uint32_t threads = (uint32_t)atoi(argv[4]);
    const char *out_path = (argc >= 6) ? argv[5] : NULL;

    char err[512] = {0};
    double t0 = now_sec();
    tinyasr_models *m = tinyasr_load_file(model_path, vad_path, err, sizeof err);
    if (!m) {
        printf("LOAD_FAILED: %s\n", err);
        return 1;
    }
    double load_s = now_sec() - t0;
    tinyasr_set_threads(m, threads);

    tinyasr_file *f = tinyasr_file_new(m, "zh-Hans", 0, err, sizeof err);
    if (!f) {
        printf("FILE_NEW_FAILED: %s\n", err);
        tinyasr_free(m);
        return 1;
    }

    FILE *in = fopen(audio_path, "rb");
    if (!in) {
        printf("AUDIO_OPEN_FAILED: %s\n", audio_path);
        return 1;
    }
    fseek(in, 0, SEEK_END);
    long n = ftell(in) / (long)sizeof(float);
    fseek(in, 0, SEEK_SET);
    float *pcm = (float *)malloc((size_t)n * sizeof(float));
    if (!pcm || fread(pcm, sizeof(float), (size_t)n, in) != (size_t)n) {
        printf("AUDIO_READ_FAILED\n");
        fclose(in);
        return 1;
    }
    fclose(in);

    double dur_s = (double)n / 16000.0;
    FILE *out_f = out_path ? fopen(out_path, "wb") : NULL;
    size_t pieces = 0;

    double t1 = now_sec();
    size_t chunk = 1600;
    for (size_t off = 0; off < (size_t)n; off += chunk) {
        size_t c = (off + chunk <= (size_t)n) ? chunk : ((size_t)n - off);
        tinyasr_file_push(f, pcm + off, c);
        const char *r;
        while ((r = tinyasr_file_next(f))) {
            pieces++;
            if (out_f) fprintf(out_f, "%s\n", r);
        }
    }
    tinyasr_file_finish(f);
    for (int i = 0; i < 200000; i++) {
        const char *r = tinyasr_file_next(f);
        if (r) {
            pieces++;
            if (out_f) fprintf(out_f, "%s\n", r);
        } else if (tinyasr_file_progress(f) >= 1.0f) {
            break;
        }
    }
    double dt = now_sec() - t1;
    if (out_f) fclose(out_f);

    struct rusage ru;
    getrusage(RUSAGE_SELF, &ru);
    double rss_mib = (double)ru.ru_maxrss / 1024.0;

    printf("RESULT | threads=%u | load=%.3fs | audio=%.2fs | time=%.3fs | speed=%.1fx | rss=%.1f MiB | pieces=%zu\n",
           threads, load_s, dur_s, dt, (dt > 1e-6 ? dur_s / dt : 0.0), rss_mib, pieces);

    free(pcm);
    tinyasr_file_free(f);
    tinyasr_free(m);
    return 0;
}
