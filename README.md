# M10rCamera

The **1.71.1** test build (29046) lets Continuous Low and High queue the next shot during RAW readout. Hold the shutter in Photo or Motion to shoot at the selected pace. The per-frame JSON records the measured interval between sensor exposures. [Continuous capture and verification](experiments/drive-1711/README.md)

The **1.71** build introduced Drive mode. The stacked-frames button and **Settings → M10-R photo settings** offer Single, two continuous speeds, Interval, Exposure bracketing and two self-timers. [Drive controls](experiments/drive-171/README.md)

The **1.70.1** test build (29044) adds a Low, Standard and High JPEG sharpness picker and a monochrome viewfinder/JPEG option to the standalone Photo and Motion modes. Both controls are under **Settings → M10-R photo settings**. [Build and verification](experiments/jpeg-controls-170/README.md)

The current M10-R shutter and live-view build is **1.69.13** (29041). An ordinary Auto shot uses the exposure available at the press. The viewfinder follows the newest scene reading during a pan and uses the phone’s physical exposure with highlight protection when at least 4% of the metered area clips. Handset shutter latency and exposure repeatability are awaiting measurement on the Xiaomi 15 Ultra. [Rebuild, verification and handset test](experiments/shutter-16913/README.md)

The 1.69 live-view baseline is **1.69-m10r-shutter-transition-test** (29028). A press while the view is still adjusting takes the fresh shutter measurement, within 1/3 stop. [1.69 build and handset check](experiments/live-view-169/README.md)

The previous Live View build is **1.67-m10r-settle-align-test** (29026). As in the M9 app, one steady meter level sets both the viewfinder and the shot. It is recalibrated from M10-R RAW measurements taken while the phone's exposure is settled, and follows the RAW plan while a bright source entering the view clips the phone preview. [1.67 build and handset check](experiments/live-view-167/README.md) · [1.66 highlights](experiments/live-view-166/README.md) · [1.65 meter level](experiments/live-view-165/README.md)

The previous Live View build is **1.64-m10r-pan-meter-test** (29023). [1.64 pan measurements](experiments/live-view-164/README.md)

The white-balance baseline is **1.60-m10r-wb-tint-guard-test** (29019). It uses the registered RAW stream calibration to combine the M10-R selector's estimated temperature with the phone's tint for eligible Auto WB stills. The signed rebuild was tested on the Xiaomi 15 Ultra main camera in tungsten and daylight. [Reproduce the handset build](experiments/wb-guard-160/handset-build/README.md) · [White-balance implementation](experiments/wb-guard-160/README.md)

The 1.59 checkpoint adds independent Low, Standard and High saturation to preview and JPEG. [Build and verify 1.59](experiments/saturation-159/README.md)

The 1.58 checkpoint covers Live View metering at Auto or fixed ISO. [Build and verify 1.58](experiments/live-view-158/README.md)

The [COLOURCACHE3H checkpoint](checkpoints/colourcache3h/README.md) documents
the earlier 1.39 renderer. Earlier investigations and tools are under
`research/`, `tests/` and `tools/`.

## Latest work

- [1.51 image-quality audit](research/M10R_IQ_AUDIT_151_INDOOR_PORTRAIT.md): why an indoor 1.51 photograph looks poor (noise and sharpening, contrast and CC1 placement rather than white balance).
- [DETAIL4A](experiments/detail4a/README.md) (1.52 patch): self-calibrated noise reduction and noise-adaptive coring around the unchanged M10-R edge pass, applied after the [white-balance patches](experiments/wb-scene-inputs/README.md).

