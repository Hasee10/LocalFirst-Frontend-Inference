# Asset provenance and licensing

Everything a generated site needs to render is bundled locally. There are no CDN requests for fonts,
scripts, images or 3D assets. This file records where each bundled asset came from and its license.
Add a row here whenever you add an asset.

## Fonts (self-hosted via npm, bundled into `dist/` by Vite)

| Family | npm package (exact pin) | License | Used by direction |
|---|---|---|---|
| Inter (variable) | `@fontsource-variable/inter@5.3.0` | SIL OFL 1.1 | body text in all directions |
| Archivo (variable) | `@fontsource-variable/archivo@5.3.0` | SIL OFL 1.1 | swiss, architectural display |
| Fraunces (variable) | `@fontsource-variable/fraunces@5.3.0` | SIL OFL 1.1 | editorial display |
| Instrument Serif | `@fontsource/instrument-serif@5.3.0` | SIL OFL 1.1 | luxe display |
| Space Grotesk (variable) | `@fontsource-variable/space-grotesk@5.3.0` | SIL OFL 1.1 | cinematic display |
| JetBrains Mono (variable) | `@fontsource-variable/jetbrains-mono@5.3.0` | SIL OFL 1.1 | technical display, architectural labels |

The versions were picked as the newest releases published more than 14 days before installation
(2026-07-19). That gives a supply-chain buffer against fresh, compromised releases. The OFL allows
bundling and redistribution with the software; the license text ships inside each package
(`node_modules/<pkg>/LICENSE`) and is copied into exports by `npm ci`.

Only `@font-face` rules are imported (`src/main.tsx`). Browsers download just the faces and unicode
ranges a page actually renders, so unused families cost nothing at runtime.

## 3D

All three scene families (orbital, assembly, monolith) are procedural geometry written in code. There
are no model files, textures or HDR environment maps, and therefore no third-party 3D assets.

## Visuals

The showcase visuals (interface, architecture, assembly, signal, bars, nodes) are inline SVG generated
from code. Each is labelled **EXAMPLE DATA** and contains no real customer or performance data.

## Engineer-supplied assets

To use your own product images, logos or textures:

1. Put the file under `frontend/public/assets/<project>/` (or reference an absolute URL you control).
2. Set `image` and `imageAlt` on a showcase item in `projects/<name>/page.spec.json`. The image
   replaces the generated visual for that item.
3. Add a row below: file, source, license or rights holder, and date.

Do not copy assets or code from other websites without a license that permits it.

| File | Source | License / rights | Added |
|---|---|---|---|
| _(none yet)_ | | | |

## Retrieval micromodel (optional, not shipped in the repository)

| Artifact | Source (pinned revision) | License | Size | SHA-256 |
|---|---|---|---|---|
| `model_quint8_avx2.onnx` | huggingface.co/sentence-transformers/all-MiniLM-L6-v2 @ `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` | Apache-2.0 | 23.0 MB | `b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21` |
| `tokenizer.json` | same revision | Apache-2.0 | 0.47 MB | `be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037` |

Stored under `models/micro/` (git-ignored). See `docs/MODELS.md` for whether and when it is used.
