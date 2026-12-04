# Personal build (Tab S7): the GPU memory map guest_prepare.sh pinned, and One UI's own put back if it was moved aside.
if [ -f "$S/bpf_gpumem.created" ]; then
    GPM=$(head -n 1 "$S/bpf_gpumem.created")
    case "$GPM" in
        /sys/fs/bpf/map_gpuMem_gpu_mem_total_map) "$S/oneos_bpf_ringbuf" remove "$GPM" >>"$IPLOG" 2>&1 || rm -f "$GPM" ;;
    esac
    rm -f "$S/bpf_gpumem.created"
fi
if [ -f "$S/bpf_gpumem.moved" ]; then
    case "$(head -n 1 "$S/bpf_gpumem.moved")" in
        /sys/fs/bpf/map_gpuMem_gpu_mem_total_map.oneos_host)
            [ -e /sys/fs/bpf/map_gpuMem_gpu_mem_total_map ] || mv /sys/fs/bpf/map_gpuMem_gpu_mem_total_map.oneos_host /sys/fs/bpf/map_gpuMem_gpu_mem_total_map >>"$IPLOG" 2>&1 ;;
    esac
    rm -f "$S/bpf_gpumem.moved"
fi
