# Static P3T asset exporter

`export_p3t_static.py` extracts assets from an **already-plain P3TF 0x110** file.
It requires Python and Pillow. No artwork is bundled with this repository.
Keep source themes, exported images and manifests in a private work directory.

Supply the independently recorded SHA-256 of the original file. Inspect a sample
before exporting the complete set:

```text
python xmb_patch/tools/export_p3t_static.py ORIGINAL.p3t WORK/sample/assets --sha256 EXPECTED_SHA256 --manifest WORK/sample/manifest.json --sample --contact-sheet WORK/sample/contact-sheet.png
python xmb_patch/tools/export_p3t_static.py ORIGINAL.p3t WORK/assets --sha256 EXPECTED_SHA256 --manifest WORK/asset-manifest.json --originals WORK/original-gim --contact-sheet WORK/contact-sheet.png
```

Output is `wallpaper.jpg` plus `icons/<original_semantic_id>.png`. The wallpaper
keeps its original JPEG bytes. PNGs retain the decoded RGBA values exactly,
including alpha. `--originals` optionally preserves the expanded original GIMs
outside the deployment asset tree. The manifest records source/output hashes,
resource offsets, dimensions and timing. Existing output files are never replaced.

Supported GIMs are the observed **big-endian, linear, single-frame RGBA8888**
layout, with 16-byte row alignment. Unsupported layouts, palettes, animations,
invalid ranges and oversized resources fail closed. Limits include 128 MiB input,
256 icons, 16 MiB per image and 64 MiB total retained decoded assets. This is not
a general dynamic-theme renderer, encrypted-package decoder or console installer.

Run the synthetic tests (no theme assets required):

```text
python -m unittest discover -s xmb_patch/tools -p test_export_p3t_static.py -v
```

Format references: [P3TExtractor GIM documentation](https://github.com/hoshsadiq/ps3theme-p3t-extract/blob/master/src/P3TExtractor/Gim.php)
and [GIM block-layout documentation](https://github.com/jeffangelion/gimconv_v/blob/master/README.md).
The implementation is independent and intentionally supports a narrow subset.
