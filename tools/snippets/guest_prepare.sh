# Personal build (Galaxy Tab S7 on a One UI 9 port, 2026-12-04): the guest's system_server (Android 17) aborts in
# libmeminfo's BpfMapRO<uint64_t, uint64_t>::abortOnMismatch reading the GPU memory map unless it is pinned with
# 8-byte keys and values (ColorOS 17 on the Tab S7, kernel 4.19: system_server died 31 s in, OneOS returned after 60 s).
# One UI's map is kept when it has that shape; otherwise an empty one is pinned for the session (no GPU memory figures
# in the guest), One UI's moved aside if it had another shape. return_to_oneui.sh undoes both.
rm -f "$STAGE/bpf_gpumem.created" "$STAGE/bpf_gpumem.moved"
GPM=/sys/fs/bpf/map_gpuMem_gpu_mem_total_map
if [ -x "$STAGE/oneos_bpf_ringbuf" ]; then
    GPI=$("$STAGE/oneos_bpf_ringbuf" map-info "$GPM" 2>/dev/null | tail -n 1)
    case "$GPI" in
        [0-9]*" 8 8 0")
            echo "GPU memory map: One UI's has the shape Android 17 expects ($GPI); left alone" ;;
        *)
            echo "GPU memory map: ${GPI:-not read} on One UI; Android 17 needs 8-byte keys and values"
            if [ -e "$GPM" ]; then
                if mv "$GPM" "$GPM.oneos_host" 2>/dev/null; then
                    echo "$GPM.oneos_host" > "$STAGE/bpf_gpumem.moved"
                    echo "GPU memory map: One UI's moved aside for the session"
                else
                    "$STAGE/oneos_bpf_ringbuf" remove "$GPM" || rm -f "$GPM"
                    echo "GPU memory map: One UI's removed (One UI's GPU memory figures come back after a restart)"
                fi
            fi
            if "$STAGE/oneos_bpf_ringbuf" hash-create "$GPM" 8 8 1024 && [ -e "$GPM" ]; then
                echo "$GPM" > "$STAGE/bpf_gpumem.created"
                echo "GPU memory map: an empty one pinned at $GPM for the session"
            elif [ -x /system/bin/runcon ] && /system/bin/runcon u:r:bpfloader:s0 "$STAGE/oneos_bpf_ringbuf" hash-create "$GPM" 8 8 1024 && [ -e "$GPM" ]; then
                echo "$GPM" > "$STAGE/bpf_gpumem.created"
                echo "GPU memory map: pinned at $GPM as One UI's BPF loader (root alone was refused)"
            else
                echo "!!! GPU memory map: could not pin $GPM; the guest's system_server will abort about 30 s in"
            fi ;;
    esac
fi
