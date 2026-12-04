    # Personal build (Galaxy Tab S7 on a One UI 9 port, 2026-12-04, session a392d42d): ColorOS 17 stuttered. Its apps
    # drew with Skia on Vulkan over the Tab S7's Android 10 Adreno 650 driver (SkiaVulkanPipeline; 255 GPU-missed
    # frames in 3 min) and window blur was on (com.oplus.blur busy too). Apps draw with Skia on OpenGL here, and the
    # blur override below is skipped (no background blur: dialogs and panels get a plain dim). return_to_oneui.sh puts
    # the guest's debug.* properties back. ONEOS_TAB_S7_GL=0 / ONEOS_GUEST_BLUR=1 in the environment keep the image's.
    if [ "${ONEOS_PROFILE:-}" = tab-s7-port ]; then
        if [ "${ONEOS_TAB_S7_GL:-1}" = 1 ]; then
            sed -i "/^debug\.hwui\.renderer=/d" "$NEW"
            echo "debug.hwui.renderer=skiagl" >> "$NEW"
            echo "guest_props: Tab S7 port: apps draw with OpenGL (debug.hwui.renderer=skiagl), not Vulkan"
        fi
        if [ -z "${ONEOS_GUEST_BLUR:-}" ]; then
            ONEOS_GUEST_BLUR=0
            echo "guest_props: Tab S7 port: window blur left off (GPU time)"
        fi
    fi
