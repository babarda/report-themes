# Token source

These 16 files are verbatim copies of `tokens/DL-*.json` from the
Open Visualization Protocol, pinned to release v1.0
(commit a4e50a3c74a3cc7416ee0cf560beb86a195f8d23).

Upstream: https://github.com/babarda/open-visualization-protocol

Never edit these files here. To update: bump the pin to a new protocol
release, re-copy the files, run `python generate.py`, and commit the
regenerated output together with the new pin. `python generate.py
--check` fails CI if the generated themes drift from these tokens.
