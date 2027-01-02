import ctypes
c = ctypes.CDLL("libcuda.so.1")
c.cuInit(0)
dev = ctypes.c_int()
c.cuDeviceGet(ctypes.byref(dev), 0)
ctx = ctypes.c_void_p()
c.cuCtxCreate_v2(ctypes.byref(ctx), 0, dev)
for flag_name, flag in [("DEFAULT(0)", 0), ("DEVICEMAP(2)", 2)]:
    print(f"=== {flag_name} ===")
    for mb in [256, 512, 1024, 2048, 3072, 4096, 8192]:
        p = ctypes.c_void_p()
        rc = c.cuMemHostAlloc(ctypes.byref(p), ctypes.c_size_t(mb * 1024 * 1024), flag)
        print(f"  {mb:5d} MiB -> rc={rc}")
        if rc == 0:
            c.cuMemFreeHost(p)
