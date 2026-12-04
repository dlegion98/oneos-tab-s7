/*
 * Personal build (Galaxy Tab S7 on a One UI 9 port, 2026-12-04): an Android 17 guest's system_server reads
 * /sys/fs/bpf/map_gpuMem_gpu_mem_total_map (MemInfoReader -> Debug.getGpuTotalUsageKb -> libmeminfo
 * ReadProcessGpuUsageKb, a BpfMapRO<uint64_t, uint64_t>) and aborts in abortOnMismatch when that pin is
 * missing or not 8-byte keys and values: system_server died 31 s into ColorOS 17 on the Tab S7 (kernel 4.19).
 * map-info prints "<type> <key size> <value size> <flags>" (or "missing"); hash-create pins an empty hash map.
 */
static int map_info(const char *path) {
    struct stat st;
    if (stat(path, &st) != 0) { printf("missing\n"); return 0; }
    union bpf_attr a;
    memset(&a, 0, sizeof(a));
    a.pathname = (uint64_t)(uintptr_t)path;
    a.file_flags = BPF_F_RDONLY;
    long fd = sys_bpf(BPF_OBJ_GET, &a);
    if (fd < 0) {
        memset(&a, 0, sizeof(a));
        a.pathname = (uint64_t)(uintptr_t)path;
        fd = sys_bpf(BPF_OBJ_GET, &a);
    }
    if (fd < 0) { perror("BPF_OBJ_GET"); printf("unreadable\n"); return 0; }
    struct bpf_map_info info;
    memset(&info, 0, sizeof(info));
    memset(&a, 0, sizeof(a));
    a.info.bpf_fd = (uint32_t)fd;
    a.info.info_len = sizeof(info);
    a.info.info = (uint64_t)(uintptr_t)&info;
    if (sys_bpf(BPF_OBJ_GET_INFO_BY_FD, &a) != 0) { perror("BPF_OBJ_GET_INFO_BY_FD"); close((int)fd); printf("unreadable\n"); return 0; }
    close((int)fd);
    printf("%u %u %u %u\n", info.type, info.key_size, info.value_size, info.map_flags);
    return 0;
}

static int hash_create(const char *path, unsigned long key, unsigned long value, unsigned long entries) {
    if (key == 0 || value == 0 || entries == 0 || key > 512 || value > 65536 || entries > 65536) {
        fprintf(stderr, "bad hash sizes\n");
        return 2;
    }
    struct stat st;
    if (stat(path, &st) == 0) { fprintf(stderr, "%s exists\n", path); return 1; }
    union bpf_attr a;
    memset(&a, 0, sizeof(a));
    a.map_type = BPF_MAP_TYPE_HASH;
    a.key_size = (uint32_t)key;
    a.value_size = (uint32_t)value;
    a.max_entries = (uint32_t)entries;
    long fd = sys_bpf_create(BPF_MAP_CREATE, &a);
    if (fd < 0) { perror("BPF_MAP_CREATE"); return 1; }
    memset(&a, 0, sizeof(a));
    a.pathname = (uint64_t)(uintptr_t)path;
    a.bpf_fd = (uint32_t)fd;
    if (sys_bpf(BPF_OBJ_PIN, &a) != 0) { perror("BPF_OBJ_PIN"); close((int)fd); return 1; }
    close((int)fd);
    if (chown(path, 0, 1000) != 0) perror("chown");
    if (chmod(path, 0660) != 0) perror("chmod");
    if (copy_label(path) != 0) fprintf(stderr, "no SELinux label copied for %s\n", path);
    printf("created %s (hash, key %lu, value %lu, %lu entries)\n", path, key, value, entries);
    return 0;
}

