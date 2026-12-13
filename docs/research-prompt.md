# Research prompt — media steganography, deep pass

Copy everything inside the fence into a browsing-capable model (ChatGPT Deep Research,
Gemini Deep Research, Perplexity, Claude with web search, Kimi/GLM with search).
Run it in **batches** (§9) if the tool has a context limit. Paste results back raw,
with the tool name on the first line.

The prompt is deliberately adversarial to the model's instincts: it forbids the
generic tutorial, forbids citation-from-memory, and requires corpus + detector for
every number. A model that ignores this produces plausible-sounding fabrication in
exactly the shape the register exists to catch — which is not hypothetical. Three
registers produced from earlier versions of this prompt are analysed in
`docs/RESEARCH-VERIFICATION.md`; the fabricated-locator failure class it documents
is why §7 and §8 below are worded as they are.

```
You are a research assistant with web access, and I am going to give you a task that
you will be tempted to answer from memory. Do not. Every claim below must be
attributable to a page you actually opened in this session. If you did not open it, you
do not know it.

THE SUBJECT
Hiding a message — encrypted or not — inside media: video files, audio, songs, movies,
arbitrary files, images, PDFs, GIFs. I am building a tool that does this, and I need to
know what is real, what is measured, and what is folklore. I am not asking for an
introduction to steganography. I already know what LSB replacement is.

NON-NEGOTIABLE RULES

1. Never cite a source you did not open in this session. A URL that 404s, or that you
   constructed by guessing (github.com/<plausible-owner>/<project>, a journal
   "/article/slug" path, a DOI whose prefix you inferred), is worse than no citation,
   because it looks checkable. If you believe a project exists but you cannot find it,
   write its name and the words NOT FOUND rather than inventing an owner.
2. For every GitHub repository, confirm it with a search, then quote the pushed_at date
   and star count from the API. Do not infer an owner from a project name.
3. Every number needs three things: the corpus, the detector, and the payload. "0.4
   bpnzAC on BOSSbase 1.01 QF75 against SRNet" is a number. "Very secure" is not.
4. Distinguish, explicitly and every time: STATED (the source says this), MY ARITHMETIC
   (I computed it from their numbers — show the arithmetic), MY OPINION (my judgement,
   no source). Never let the third masquerade as the first.
5. If two sources disagree, report the disagreement. Do not average it away and do not
   pick the one that supports a tidier answer.
6. Absence of evidence is a finding, and it must be labelled as one. "I searched and
   found nothing" is valuable. "It is well known that..." is not a finding.

WHAT I ALREADY BELIEVE (attack these)

I hold the following positions. If the evidence contradicts them, say so directly. I
would rather find out now than after building on them.
- Secure payload grows roughly with the square root of cover size for imperfect
  stegosystems.
- Sequential LSB replacement is caught by chi-square analysis; keyed/PRNG scatter
  defeats naive scanners but not rate estimators.
- Spatial-domain payloads do not survive JPEG re-encoding at any quality.
- DCT-domain embedding with quantisation-index modulation can survive re-encoding, but
  only if it matches the destination's quantisation table and geometry.
- The dominant real-world risk is the delivery pipeline, not the detector.
- Video steganography is where the research frontier is.

THE GAPS, IN PRIORITY ORDER. Answer these; do not restate what I already believe.

GAP E — Detection and incident response. This is first because it decides whether any
of the rest matters.
- YARA, Sigma and Suricata rules that actually target steganography, with their false
  positive rates. Include the names of the rules and where they live.
- Keyed-position payload estimation: given a stego file and the key, how does an analyst
  estimate payload size? Given the file without the key? Cite implementations.
- Real incident response: what did responders actually do when they found stego in the
  wild? Triage hit rates, not vendor marketing.
- Container-flag and structural tools: what does a first-pass triage actually catch?
- Mitre ATT&CK T1027.003 and any adjacent techniques, quoted.

GAP A — Video, coefficient domain. Replication-grade detail only.
- Named, runnable implementations: msu-stego, x264/x265 forks, HEVC HM, libde265. For
  each: repository, owner confirmed, last commit, language, whether it builds today.
- Distortion drift and drift compensation: what the actual algorithms do, not that they
  exist.
- Real transcode BER: what happens to a coefficient-domain payload through a named real
  pipeline at a named bitrate? Numbers, not reassurance.
- AV1 steganography: what exists, what is vapourware.
- Streaming survival: what happens to a payload through HLS/DASH segmentation.
- Malware cases that used video. If there are none, say so and say how you checked.

GAP C — Real channels. Per-platform measurement, because this is where payloads die.
- Per-platform quantisation tables, resize kernels, and JPEG quality, by client and
  version where the source supports it.
- EXIF handling per platform.
- Document-vs-photo distinction: which platforms send the original bytes?
- PDF, WAV and MP4 attachments through each platform.
- Email content-disarm-and-reconstruction gateways: which ones rebuild documents, and
  what survives that?
- Cloud storage and cloud document conversion: what transforms content?

GAP B — Modern image steganography, plus the formats everyone forgets.
- UNIWARD, HILL, UERD, MiPOD and STC: for each, is there a runnable implementation, and
  does it produce the published numbers? Mark the ones nobody has replicated.
- BOSSbase detection-error numbers with the *named* detector, not "a detector".
- JPEG XL, AVIF, WebP, APNG, SVG, TIFF: what does each format make possible that JPEG
  does not?
- Coverless and diffusion-based steganography: replication status, honestly.
- QIM and spread-spectrum survival under five *named* attacks.

GAP D — Audio and other carriers.
- AAC, Opus, Vorbis, FLAC: real slack, with numbers.
- Streaming watermarking, including the royalty/licensing numbers, which are the real
  constraint on commercial use.
- OOXML, EPUB, EXIF MakerNote, fonts, archives.

GAP F — Counter-evidence. This gap exists to stop me building on a comfortable story.
- Published criticism of the square-root law, including from its own authors.
- UNIWARD under selection-channel attack.
- Is classical steganography dying, or is generative modelling breaking detection?
- What do practitioners actually say to use, when they are being honest?

OUTPUT FORMAT — use this block for every finding, no exceptions

CLAIM: <one sentence, falsifiable>
SOURCE: <author, title, venue, year, DOI or URL you actually opened>
QUOTE: <verbatim, 25 words maximum>
TIER: <peer-reviewed | official-docs | maintainer-code | practitioner | forum>
NUMBERS: <corpus, detector, payload — or NONE>
CODE: <repository, language, last commit, builds-yes/no/no-repo>
CONFLICTS: <what disagrees with this, or NONE>
LABEL: <STATED | MY ARITHMETIC | MY OPINION>

Then close each batch with these four sections, and do not omit any of them:
COULD NOT VERIFY: <what you tried and failed to confirm, and why>
ABSTRACT ONLY: <what you could only read the abstract of>
SEARCHED AND FOUND NOTHING: <queries you ran that returned nothing useful>
WHAT SURPRISED YOU: <anything that contradicted your expectation, especially if it
contradicts this prompt>

If you do not have web access, say so in the first line and stop. A no-browsing version
of this task would require you to cite nothing at all, which makes it useless to me.

BATCH ORDERING, if the tool has a context limit: E, then A, then C, then B and F
together, then D. Stop after each batch and wait — I will tell you to continue. Do not
compress two batches into one to save a turn; I need the detail more than the speed.
```
