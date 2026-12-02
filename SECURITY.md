# Security

This command-line component reads local manifests and image bytes; it does not serve a network application, execute manifest code or upload datasets.

Image paths are resolved before checking that they stay within the dataset root. It does not decode images and is not an image sandbox. Processing very large manifests, images or prediction strings may require substantial time and memory. Use data you are authorized to inspect.

Before public release, the maintainer should configure private vulnerability reporting on GitHub. Do not post private datasets or credentials in a public issue.
