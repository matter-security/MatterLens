# matter-spec-mcp

Matter Core Specification retrieval (versions 1.4 to 1.6) with exact section
and page citations.

For an agent it is the reference for what the specification requires: when it
needs to tell whether an observed behaviour (an ACL entry, a certificate field,
a commissioning step) is specified, optional or left to the implementer, it
can quote the relevant section instead of relying on memory.

Its source is in [`source/`](source/). The specification itself is not
distributed: download the Core Specification PDFs from the CSA and build the
corpus once, as [`source/README.md`](source/README.md#setup) describes.
