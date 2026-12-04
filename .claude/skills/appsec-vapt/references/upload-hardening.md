# Image upload hardening

## Pipeline (in this order, fail closed)
1. **Size check before reading the full body:** reject above `MAX_UPLOAD_MB` (default 10) at the framework or proxy level and again in code.
2. **Magic-byte sniff:** PNG `89 50 4E 47 0D 0A 1A 0A`, JPEG `FF D8 FF`, WebP `RIFF....WEBP`. Reject everything else, including SVG, HEIC, GIF, PDF and HTML. **Ignore the client-supplied Content-Type and extension.**
3. **Decode with a pixel cap:**
   - Python/Pillow: set `Image.MAX_IMAGE_PIXELS` explicitly (e.g. 40_000_000) and treat `DecompressionBombWarning` as an error (`warnings.simplefilter("error", Image.DecompressionBombWarning)`); call `img.verify()`, then **reopen** to decode (verify leaves the object unusable).
   - Node/sharp: `sharp(buf, { limitInputPixels: 40_000_000, failOn: 'error' })`.
4. **Normalise:** apply the EXIF orientation, convert to RGB, downscale to the max dimension the model needs, and **re-encode** to PNG/JPEG in memory. Only the re-encoded bytes go onward. This strips EXIF/GPS, trailing polyglot payloads and metadata.
5. **Storage:** keep it in memory, or in a temp dir created with a secure API, under a random name; delete it after processing. Never use the original file name in a path. Never serve uploads from a static route. To show the image, send the **re-encoded** bytes back as a data URL or a blob.
6. **Timeouts:** wrap decoding and the LLM call in timeouts. Any exception → a generic user error plus a server log entry with a correlation ID (no stack trace to the client).

## Abuse test cases (automate them)
| Case | Expected |
|---|---|
| `.png` extension holding HTML/JS | 415/400 "unsupported file", no processing |
| SVG with a script | Rejected |
| A PNG with a PHP/ZIP payload appended (polyglot) | Accepted only after re-encode; the payload is gone from the output bytes |
| A 1×1 PNG | Handled ("unreadable / not a bill"), no crash |
| A decompression bomb (e.g. a 50,000×50,000 PNG with tiny compressed size) | Rejected quickly, memory stays bounded |
| A truncated/corrupt JPEG | Friendly error, no 500 |
| 0-byte file | Rejected |
| 11 MB file | Rejected before a full read |
| File name `../../etc/passwd.png` or `<img onerror=alert(1)>.png` | Name never used in a path; rendered inert if displayed |
| 20 rapid uploads from one client | Rate limited (429) after the threshold |
| An image carrying GPS EXIF | No EXIF in the processed image |
