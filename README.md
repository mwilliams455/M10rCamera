# M10rCamera

The Android test build on this branch is **1.59-m10r-saturation-test** (29018). It adds independent Low, Standard and High saturation to preview and JPEG. Standard uses the shipped 1.58 renderer. [Build and verify 1.59](experiments/saturation-159/README.md)

The 1.58 checkpoint covers Live View metering at Auto or fixed ISO. [Build and verify 1.58](experiments/live-view-158/README.md)

The [COLOURCACHE3H checkpoint](checkpoints/colourcache3h/README.md) documents
the earlier 1.39 renderer. Earlier investigations and tools are under
`research/`, `tests/` and `tools/`.

## Latest work

- [1.51 image-quality audit](research/M10R_IQ_AUDIT_151_INDOOR_PORTRAIT.md): why an indoor 1.51 photograph looks poor (noise and sharpening, contrast and CC1 placement rather than white balance).
- [DETAIL4A](experiments/detail4a/README.md) (1.52 patch): self-calibrated noise reduction and noise-adaptive coring around the unchanged M10-R edge pass, applied after the [white-balance patches](experiments/wb-scene-inputs/README.md).

