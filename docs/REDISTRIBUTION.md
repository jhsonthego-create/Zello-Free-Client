# Licensing and redistribution

## One repository, multiple components

The proposed license for original project source and documentation is MIT (LICENSE). It allows use, modification and redistribution, including bundling, subject to preserving the notice. The copyright line identifies project contributors generically; before publishing, confirm that you have the right to license all contributed code and that the notice is acceptable to the rights holder. Do not claim the third-party dependencies are MIT or that the code license overrides Zello's service terms or trademark rights.

The three project sources can be published together in one GitHub repository. A different license on the project cannot erase the obligations of bundled third-party binaries. The original Windows v7 portable runtime includes CPython 3.12, PyAV, FFmpeg libraries and named libx264/libx265 DLLs, Opus, PortAudio, NumPy/OpenBLAS, CFFI, pycparser, websockets, OpenSSL and other native libraries. FFmpeg notes that builds enabling x264/x265 require GPL licensing; corresponding-source and notice obligations need to be reviewed for the actual distributed build. Some additional runtime libraries have their own conditions. Merely switching the repository to GPL, MIT or Apache does not supply missing corresponding source or provenance.

For that reason, this public source bundle does not include the original Windows runtime. It includes all three application source trees and local dependency installation. Users obtain their own copies of dependencies from official Python and package sources. The original portable runtime may be kept privately and used on a compatible computer; do not publish it without completing the binary release checklist. The MIT-licensed original project code can be reused in a compliant GPL-covered distribution if the relevant rights and license conditions are satisfied. If you prefer a prebundled public distribution, consider a verified LGPL-compatible FFmpeg build without GPL-only encoders, then satisfy the actual LGPL, component and source-distribution requirements. Do not assume removing individual DLLs from the existing build is sufficient.

## Sources for dependency verification

- MIT license: https://opensource.org/license/MIT
- FFmpeg licensing and source obligations: https://ffmpeg.org/legal.html and https://ffmpeg.org/general.html
- Python Windows embedding: https://docs.python.org/3/using/windows.html#the-embeddable-package
- Python: https://www.python.org/ ; PyAV: https://github.com/PyAV-Org/PyAV ; Opus: https://opus-codec.org/
- NumPy: https://numpy.org/ ; sounddevice: https://github.com/spatialaudio/python-sounddevice ; PortAudio: https://www.portaudio.com/
- websockets: https://github.com/python-websockets/websockets ; cryptography: https://cryptography.io/
- CFFI: https://github.com/python-cffi/cffi ; pycparser: https://github.com/eliben/pycparser
- OpenSSL: https://www.openssl.org/ ; OpenBLAS: https://www.openmathlib.org/OpenBLAS/

These are discovery links, not a complete compliance manifest. The attached inventory records what was observed in the original Windows archive. Versions for locally installed dependencies may differ. Keep the actual licenses and notices from installed distributions and audit the actual binaries if publishing them.

## Optional local portable Windows runtime

For experienced users who do not want Python installed on the target computer, use the supplied `prepare-portable.cmd` on a build PC with official x64 Python 3.12 and pip. Obtain the official matching Python 3.12 x64 embeddable ZIP from python.org yourself; do not use a random third-party Python package. The helper extracts it to a new runtime directory and uses the installed build Python to install compatible wheels into that directory. It does not install pip into embedded Python. Verify the resulting application on the target machine, including required Microsoft runtime libraries, native audio, DPAPI and production login. Do not redistribute the resulting runtime unless the following obligations are satisfied. The helper is newly authored and has not been executed on native Windows in this release.

## Before publishing binaries

1. Identify exact upstream version, wheel/build hash, license, build options and transitive native libraries for every binary. Preserve all required license/notice texts.
2. Obtain corresponding source for the exact GPL/LGPL-covered binaries, including required modifications/build scripts, and provide it using a method that satisfies those licenses. Check relinking/replacement and other obligations. Verify proprietary redistributables separately.
3. Decide the license for the combined distribution with qualified advice if needed; preserve the original MIT notice. A repository-wide MIT label alone does not establish compliance.
4. Build reproducibly from known sources, scan for secrets, malware and private metadata, test on clean Windows/Linux, and publish hashes and clear version notes.
5. Do not upload operational config.json, config.key, settings.json, private.pem, clients.json, gateway secrets, import files, screenshots, backups or logs. .gitignore reduces accidental commits but does not protect files already tracked or all custom filenames. Review `git status` and staged content before pushing. Do not commit a previously configured directory.

## Publish the source only

Extract this bundle to a fresh directory. Create a new public GitHub repository (without initializing a conflicting README/license). Use GitHub's upload interface to upload the contents or the following commands from the repository root with Git installed:

```bash
git init
git add .
git status
git diff --cached --stat
git commit -m "Initial public source release"
git branch -M main
git remote add origin https://github.com/YOUR_ACCOUNT/YOUR_REPOSITORY.git
git push -u origin main
```

Replace placeholders. Review the staged files before committing. Publish only the audited source tree, not a ZIP of a configured installation. Tag a release if desired. No repository has been created or published by this handoff.

[Original Windows runtime inventory](ORIGINAL-RUNTIME-INVENTORY.md)
