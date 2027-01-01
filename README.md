# EventsGalleryPacker

Packs [EventsGallery](https://github.com/projectpokemon/EventsGallery) data into compact json + binary files.

# Requirements
- libbzip2

# Building
Clone with `--recurse-submodules`, then run `make`.
- Linux: needs `g++` and the static libbzip2 (`libbz2-dev` on Debian and Ubuntu)
- macOS: needs the Xcode command line tools, libbzip2 is included
- Windows: needs [MSYS2](https://www.msys2.org) with `make`, `mingw-w64-ucrt-x86_64-gcc` and `mingw-w64-ucrt-x86_64-bzip2`, run from the UCRT64 shell

# Testing
`tests/check_output.py` compares the packed data against the EventsGallery files it was made from. It only needs Python 3.10 or later.
```
./gallerypack <EventsGallery directory> core/personals
python3 tests/check_output.py <EventsGallery directory> out
```

# Releasing
Run the **Release** workflow from the Actions tab and enter the new version. It builds and tests the Linux, macOS and Windows binaries, then publishes them all in one release. Nothing is published if any of the builds or tests fail.
