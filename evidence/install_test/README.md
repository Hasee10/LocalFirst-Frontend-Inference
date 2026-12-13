# Fresh-install test (isolated directory on the reference laptop)

**What this is:** a brand-new `git clone` of the public repository (`6bc8fd3`) into `D:\LF_install_test\`
on the same laptop, provisioned only with `scripts/setup.py`. **What it is not:** a second workstation.
Node, Python, Git and Edge were already installed; the Ollama binary and the model came from this
machine's existing LocalForge install (option A in `docs/QUICKSTART.md`).

| Step | Result | Log |
|---|---|---|
| 1. `setup.py` with no runtime/model source | FAIL with exact instructions for runtime + model; **nothing downloaded**; `npm ci` completed | `1_no_sources.txt` |
| 2. `setup.py --ollama-bin <existing exe> --copy-model-from <store> --profile lite` | **READY in 70 s**; 7 blobs / 3.10 GiB copied, every blob SHA-256 verified; doctor sees the model in the clone's own store | `2_setup.txt` |
| 3. Same command again | all SKIP (idempotent) | `3_rerun.txt` |
| 4. Regression tests inside the clone | 160 passed; `git status` clean (config/local.json, models/, runtime/ ignored) | `4_tests.txt` |
| 5. Real generation (`BRIEF_demoC_ops.md`, Lite, `-MaxRepairs 0`) | PASS: 4 calls, 1452/1230 tokens, 455.6 s, build + 9 browser gates. Stop via recorded PID worked although the binary lives in another folder. | `5_generate.txt` |
| 6. Export, runtime confirmed DOWN, `npm ci` + build (prerendered) + browser gates | PASS (all 9 gates) | `6_export.txt`, `6_export_verify/` |

**Defect found and fixed by this test:** `start-runtime.ps1` started the server with
`Start-Process -Redirect*`, which makes Windows hand the caller's inheritable handles to the long-lived
server. A piped `forge.ps1 generate … | <tool>` then never saw end-of-output and hung until the runtime
exited (step 5 waited until the runtime was stopped). The server now starts via a `cmd` wrapper without
handle inheritance. Re-test: a piped start returns in 14 s, the recorded PID is the real `ollama.exe`,
and stop works.

Not covered: `--pull-model` (registry download; deliberately not run), `--copy-runtime-from` (3 GB copy),
`--with-retrieval` on a machine without the Python packages, `--install-chromium`, a machine without
Edge, and a different Windows user, disk layout or hardware.
