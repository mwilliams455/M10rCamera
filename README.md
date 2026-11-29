# M10rCamera

The current Android implementation is the
[COLOURCACHE3H checkpoint](checkpoints/colourcache3h/README.md), version
**1.39-m10r-colourcache3h-test**. Its pinned source overlay assembles the same
PhotonCamera-based app as the delivered test build.

See the checkpoint for build instructions, exact source/native hashes, validation
results, PHOTO/MOTION support and remaining phone checks. Earlier investigation
documents and tools remain under `research/`, `tests/` and `tools/`; historical
development branches are retained.

## Latest work

- [1.51 image-quality audit](research/M10R_IQ_AUDIT_151_INDOOR_PORTRAIT.md): why an indoor 1.51 photograph looks poor (noise and sharpening, contrast and CC1 placement rather than white balance).
- [DETAIL4A](experiments/detail4a/README.md) (1.52 patch): self-calibrated noise reduction and noise-adaptive coring around the unchanged M10-R edge pass, applied after the [white-balance patches](experiments/wb-scene-inputs/README.md).

