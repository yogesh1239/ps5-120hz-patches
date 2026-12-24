// Frame recorder: writes /data/oblivion-frames.bin. Every frame's time; in slow frames also what the main thread was doing.
// Also holds fixes that do not fit into the game's program. Built and loaded as its own file, obfix.prx (see module.py).
typedef unsigned char u8; typedef unsigned u32; typedef unsigned long u64; typedef long i64;
static u8* G;                                    // where the game's program is in memory
#define AT(type, a) ((type)(G + (a)))
#define NOW (*AT(volatile double*, 0x80C0920))   // engine: start of this frame in seconds
#define TICK (*AT(double*, 0x8074088))           // seconds per clock tick
#define clock_ AT(u64 (*)(void), 0x6450580)
#define open_ AT(int (*)(const char*, int, int), 0x6450970)
#define write_ AT(i64 (*)(int, const void*, u64), 0x6450FB0)
#define thread_create AT(int (*)(void**, void*, void* (*)(void*), void*, const char*), 0x6456A60)
#define thread_self AT(void* (*)(void), 0x6450480)
#define thread_prio AT(int (*)(void*, int), 0x64578F0)
#define usleep_ AT(int (*)(u32), 0x6450BE0)
#define dlsym_ AT(int (*)(int, const char*, void**), 0x6450E30)

enum { FRAMES = 4096, SAMPLES = 512, DEPTH = 44, SLOW_US = 21000, STEP_US = 2500, CODE_END = 0x6458000 };
typedef struct { u32 kind, frame, total_us, work_us; } Frame;                    // kind 1
typedef struct { u32 kind, frame, us, n, ip[DEPTH]; } Sample;                   // kind 2
static Frame frames[FRAMES];
static Sample samples[SAMPLES];
static volatile u32 frame_w, sample_w, busy, frame_no;
static void* game_thread;
static double last;
static u64 stack_top;
static int state;
static int (*raise_)(void*, int);

static double now(void) { return (double)clock_() * TICK; }
static u32 place(u64 a) { u64 o = a - (u64)G; return o < CODE_END ? (u32)o : 0x80000000u | (u32)(a & 0x7fffffff); }

// On the main thread, while it is stopped at any point. Follows the chain of saved frame addresses; never leaves its stack.
static void stopped(int sig, void* ctx) {
    (void)sig;
    u32 i = sample_w;
    Sample* s = &samples[i % SAMPLES];
    u64 *fp = __builtin_frame_address(0), low = (u64)fp;
    s->kind = 2; s->frame = frame_no; s->us = (u32)((now() - NOW) * 1e6);
    u32 n = 0;
    if ((u64)ctx > low - 0x4000 && (u64)ctx + 0xe8 < stack_top) s->ip[n++] = place(*(u64*)((u8*)ctx + 0xe0));
    else s->ip[n++] = 0;
    while (n < DEPTH && (u64)fp >= low && (u64)fp + 16 <= stack_top && !((u64)fp & 7)) {
        s->ip[n++] = place(fp[1]);
        u64* up = (u64*)fp[0];
        if (up <= fp) break;
        fp = up;
    }
    s->n = n;
    __atomic_store_n(&sample_w, i + 1, __ATOMIC_RELEASE);
    __atomic_store_n(&busy, 0, __ATOMIC_RELEASE);
}

static void* watcher(void* arg) {
    (void)arg;
    int (*install)(int, void (*)(int, void*)) = 0;
    static const int handles[] = {0x2001, 1, 2};
    u32 head[8] = {0x3142464f, 1, 0, 0, 0, sizeof(Frame), sizeof(Sample), 0};
    for (int i = 0; i < 3 && !(install && raise_); i++) {
        head[2] = (u32)dlsym_(handles[i], "sceKernelInstallExceptionHandler", (void**)&install);
        head[3] = (u32)dlsym_(handles[i], "sceKernelRaiseException", (void**)&raise_);
        if (head[2] || !install) install = 0;
        if (head[3] || !raise_) raise_ = 0;
    }
    int can = 0;
    if (install && raise_) { head[4] = (u32)install(30, stopped); can = !head[4]; }
    int fd = open_("/data/oblivion-frames.bin", 0x601, 0777);        // write, create, empty
    if (fd < 0) return 0;
    write_(fd, head, sizeof head);
    u32 fr = 0, sr = 0, seen = 0, count = 0, turn = 0;
    double next = 0;
    for (;;) {
        usleep_(1000);
        u32 f = frame_no;
        double t = now();
        if (f != seen) { seen = f; count = 0; next = 0; }
        double used = (t - NOW) * 1e6;
        if (can && count < 16 && used > SLOW_US && used < 3e6 && t >= next && !__atomic_exchange_n(&busy, 1, __ATOMIC_ACQ_REL)) {
            count++; next = t + STEP_US * 1e-6;
            if (raise_(game_thread, 30)) { can = 0; busy = 0; }
        }
        if (++turn % 512) continue;
        u32 w = __atomic_load_n(&frame_w, __ATOMIC_ACQUIRE);
        for (; fr != w; fr++) write_(fd, &frames[fr % FRAMES], sizeof(Frame));
        w = __atomic_load_n(&sample_w, __ATOMIC_ACQUIRE);
        for (; sr != w; sr++) write_(fd, &samples[sr % SAMPLES], sizeof(Sample));
    }
}

// Main thread, once per frame: the frame's work is done, the wait for the next one has not started.
static void frame_end(u64 rsp) {
    double t = now();
    if (!state) {
        state = 1;
        game_thread = thread_self();
        stack_top = rsp + 0x200;
        void* th;
        if (!thread_create(&th, 0, watcher, 0, "FrameRecorder")) thread_prio(th, 400);
    } else {
        u32 i = frame_w;
        frames[i % FRAMES] = (Frame){1, frame_no, (u32)((t - last) * 1e6), (u32)((t - NOW) * 1e6)};
        __atomic_store_n(&frame_w, i + 1, __ATOMIC_RELEASE);
    }
    last = t;
    frame_no++;
}

// Adding an area: when the frame already took 17 ms, leave this area's next step for the following frame (StreamInHeavySkipMs).
// Never two frames in a row, at most 8 per area, never while loading or in a second call in one frame.
// ponytail: fixed 17 ms; the PC mod also raises it to the usual value + 4 ms. Add that if areas appear late.
static int wait_a_frame(u8* world, u8* area, u32 limited) {
    static double frame;
    static u8 *current, skips, skipped;
    u8* pending = *(u8**)(world + 0xE0);
    if (pending != current) { current = pending; skips = 0; }
    if (!pending || !limited || pending != area || !(world[0x13D] & 2) || world[0x13A] != 1 || *AT(float*, 0x807B76C) >= 1000.f) return 0;
    if (NOW == frame) return 0;
    frame = NOW;
    int last = skipped;
    skipped = 0;
    if (last || skips >= 8 || now() - NOW < 0.017) return 0;
    skips++;
    return skipped = 1;
}
static void add_area(u8* world, u8* area, void* where, u32 limited, u32 owner, void* streaming) {
    if (!wait_a_frame(world, area, limited & 0xff))
        AT(void (*)(u8*, u8*, void*, u32, u32, void*), 0x2CE3FB0)(world, area, where, limited, owner, streaming);
}

// The game's program calls these through the pointer at 0x84B3E48 (see patch.py).
static void* table[2];
__attribute__((section(".start"), used)) int start(u64 size, u8** program) {
    if (size != 8 || !program) return 1;
    G = *program;
    table[0] = (void*)frame_end;
    table[1] = (void*)add_area;
    *AT(void**, 0x84B3E48) = table;
    return 0;
}
