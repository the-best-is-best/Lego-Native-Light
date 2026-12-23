# Lego-Native-Light

Build the upstream [lego v5.10.3 CLI](https://github.com/go-acme/lego/tree/5a36ab2498a81306e1b71e893fe0123c6216dccc)
for Windows x64 without any DNS provider plugins. HTTP-01 remains available.
The upstream [selective build](https://github.com/go-acme/lego/blob/v5.10.3/docs/content/advanced/tips.md)
uses `lego_dnslight` with no provider tags. DNS-01 provider selection will fail.
This independent build recipe leaves upstream source unchanged.

## Build and check

Use Windows x64, Python 3.11 or later and curl.exe. Run these commands in a
fresh checkout with access to go.dev, the Go module proxy and checksum database.

```powershell
python -I -B build_lego.py lego.zip
python -B test_lego.py lego.zip
```

The build uses a temporary Go 1.27.5 toolchain, isolated module and build
caches, the upstream release tags plus the selective DNS tag, disabled cgo
and trimmed paths. It checks the compiler archive, module identity, build
metadata, all 36 dependency sums, notice file and output hashes. The ZIP
stores only the upstream LICENSE and lego.exe with fixed file metadata.
Choose a new output path for each run. Compare SHA-256 values to check
reproducibility. Offline tests use help commands and check notice bodies
and rejection of altered module records. They never request certificates.

## Licensing

The [MIT license](LICENSE) applies to this recipe and tests. Upstream lego
is MIT licensed by Ludovic Fernandez and Sebastian Erhart. Preserve its
license and the [third-party inventory and texts](NOTICE.txt) with any
local build. Check source availability and applicable terms before any
redistribution, including the two MPL 2.0 libraries go-cleanhttp and
go-retryablehttp. This repository contains source and notices only.
