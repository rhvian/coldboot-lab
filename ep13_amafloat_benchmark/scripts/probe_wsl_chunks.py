import ctypes
c = ctypes.CDLL("libcuda.so.1")
c.cuInit(0)
d = ctypes.c_int()
c.cuDeviceGet(ctypes.byref(d), 0)
ctx = ctypes.c_void_p()
c.cuCtxCreate_v2(ctypes.byref(ctx), 0, d)

print("=== Multiple 512 MiB cuMemHostAlloc(DEVICEMAP) ===")
ptrs = []
for i in range(12):
    p = ctypes.c_void_p()
    rc = c.cuMemHostAlloc(ctypes.byref(p), ctypes.c_size_t(512 * 1024 * 1024), 2)
    print(f"  chunk {i+1:2d} ({(i+1)*512:4d} MiB total) -> rc={rc}", flush=True)
    if rc != 0:
        break
    ptrs.append(p)
for p in ptrs:
    c.cuMemFreeHost(p)

print("=== Single 4096 MiB cuMemAllocManaged ===")
devp = ctypes.c_uint64()
rc = c.cuMemAllocManaged(ctypes.byref(devp), ctypes.c_size_t(4096 * 1024 * 1024), 1)
print(f"  4096 MiB Managed -> rc={rc}", flush=True)
if rc == 0:
    c.cuMemFree_v2(devp)
