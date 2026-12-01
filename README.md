# M10rCamera

The Live View test build on this branch is **1.61-m10r-live-view-test** (29020). It adds permanent and half-press exposure simulation, metering memory lock for recomposition and a shutter-bound measurement of the rendered viewfinder. [Build, exposure behavior and handset checks](experiments/live-view-161/README.md)

The merged Android baseline is **1.60-m10r-wb-tint-guard-test** (29019). It uses the registered RAW stream calibration to combine the M10-R selector's estimated temperature with the phone's tint for eligible Auto WB stills. The signed rebuild was tested on the Xiaomi 15 Ultra main camera in tungsten and daylight. [Reproduce the handset build](experiments/wb-guard-160/handset-build/README.md) · [White-balance implementation](experiments/wb-guard-160/README.md)

The 1.59 checkpoint adds independent Low, Standard and High saturation to preview and JPEG. [Build and verify 1.59](experiments/saturation-159/README.md)

The 1.58 checkpoint covers Live View metering at Auto or fixed ISO. [Build and verify 1.58](experiments/live-view-158/README.md)

The [COLOURCACHE3H checkpoint](checkpoints/colourcache3h/README.md) documents
the earlier 1.39 renderer. Earlier investigations and tools are under
`research/`, `tests/` and `tools/`.

## Latest work

- [1.51 image-quality audit](research/M10R_IQ_AUDIT_151_INDOOR_PORTRAIT.md): why an indoor 1.51 photograph looks poor (noise and sharpening, contrast and CC1 placement rather than white balance).
- [DETAIL4A](experiments/detail4a/README.md) (1.52 patch): self-calibrated noise reduction and noise-adaptive coring around the unchanged M10-R edge pass, applied after the [white-balance patches](experiments/wb-scene-inputs/README.md).

