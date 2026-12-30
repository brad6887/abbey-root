---
title: "Local Hey Clyde wake trial"
description: "Test a bounded, opt-in acoustic phrase detector with synthetic speech before household listening."
date: 2026-12-29
status: pending
reviewed: false
session: clyde-wake
journal: "content/journal/2026/2026-12-29-clyde-wake.md"
tags:
  - Abbey Root
---

# Local Hey Clyde wake trial

## Objective

Prepare hands-free activation while retaining the commissioned Shift+C path and keeping standby audio on the appliance.

## Definition of Done

Prove the lifecycle in development. Require separate consent for supervised microphone testing and separate deployment approval.

## Summary

The development trial uses in-memory examples, a local acoustic match and a visible pause before the question. Only the question can enter the existing turn path. Temporary Sherpa assets were removed. No permanent model or service was installed. The commissioned release remains unchanged.

## Accomplishments

- Reviewed the [managed installation](2026-12-29-clyde-managed.md), outgoing commits and preserved records. Both repositories were eligible for fast-forward synchronization at review. No push.
- Documented the supervised procedure and settings in Glass Onion’s CLYDE_VOICE.md. Kept automatic follow-up listening off.
- Prepared an owner-only household profile outside source, public assets and all runtime inputs. No personal facts are copied here. The Glass Onion roadmap separates approved project reads, curated knowledge maintenance and authenticated calendar actions.

## Impact

An armed trial holds a microphone while waiting, unlike manual activation. Mute disarms and forgets the templates. Household use depends on tolerable false wake rates and informed consent. No person is authenticated by matching a voice.

## Validation

- Three synthetic runs recognised 18 of 18 held-out utterances and rejected 36 of 36 negative examples. They used a single synthetic voice, varied rates and light added noise. These are engineering checks, not household accuracy estimates.
- Chromium and Firefox exercised setup, false wake rejection, silence, turn failure and recovery, interruption, mute, manual fallback, device change and page exit through fake input and a disposable sink.
- Four final wake browser cases passed, including release at a simulated deadline. The broader run passed 50 cases with four opt-in cases skipped. All 209 unit tests passed. TypeScript, lint, both builds, Abbey validation, backlog and review passed. Even with the trial flag set, the managed build omitted the wake UI. Test servers were removed.
- A temporary low-priority Node process on the appliance used synthetic arrays only. Processing 3,000 frames took 43.8 ms of CPU. Maximum-length matching averaged 0.62 ms per decision. Process RSS grew by about 11.2 MiB during the batch. Four bounded sequences hold at most 28,160 bytes of band values. Real Firefox capture and FFT overhead require an attended test.
- Verified private file ownership, location, single link, disabled policy and round-trip integrity. Checked selected canaries against 176 existing build files across both projects. No private content was sent to a model.

### Supervised preview and follow-up

Brad completed all three examples. Mute worked and unmuting required a new opt-in. Four phrases (Hey Brian, Hey Clive, Good morning, What time is it?) were rejected at 0.19. Wake after a reply was inconsistent. At provisional 0.21 Brad reported about five consecutive first attempts with five seconds between turns. These were separate conditions. After the preview closed, the kiosk service was active, the private service inactive, SP92 suspended and PipeWire showed no capture streams.

The earlier indicator could announce standby before the input settled. Retained the 1.2 s cooldown and added a live track and 400 ms of quiet before readiness. Larger labels, motion and contrast distinguish active states. A synthetic 0.21 run matched six of six held-out positives with zero triggers across thirteen negatives, including the four above. Physical false wakes at this setting remain unmeasured.

The optional preview cue uses a random in-memory Piper Alan clip at 1.1× without a dialogue request. It moves the proven lead to the cold cue. Only completed cue playback confers warm status on the reply. The visual-only path retains normal reply warm-up. The initial browser trial caught a question arriving after a 180 ms veto window. The warm guard now allows about 380 ms for early input. Wait for Listening during the spoken cue. An overlap can require a repeat.

Four revised Chromium and Firefox cases passed, including early-input veto, warm reply without a second lead, recovery from turn failure, interruption, release and manual fallback. Detection to Listening took 4.47 and 4.85 seconds cold, 1.13–1.16 seconds warm. Interruption to Standby took 1.79 and 1.81 seconds. These measurements used a simulated input and disposable sink. They exclude phrase matching, model time and physical speaker latency. TypeScript, lint, 209 application tests and 45 voice tests passed.

Brad reported a recurring uncertain closing line. Both inputs share one turn endpoint, three prior pairs, previous-answer recognition hints and the frozen Qwen examples. The line was absent from the examples and fixed responses. It did not recur in twelve synthetic raw responses with zero, one or two seeded repetitions, or four synthetic speech turns comparing immediate endings to 900 ms of trailing silence. Transcripts matched across the two timings. No original private dialogue was retained for replay. Cause unresolved. No change to the prompt, model, thinking flag, temperature or 160-token limit.

### Physical cue trial

The first calibration stalled at 2/3. Replacing incompatible examples with
the latest agreeing sequence let Brad complete setup at the same 0.21 limit.
On the cold turn the Ray light appeared and the answer was clear and intact.
Brad heard no cue. On the warm turn Brad heard the cue but the preview
returned to standby without giving him time to ask. The previous handoff
could cancel on a single loud sample. Speaker bleed is plausible but was
not measured. The revised handoff waits briefly for quiet before opening
the full question window. Brad confirmed Clyde now waited and accepted
multiple questions. Wake attempts still needed repetition. The next
private build counts short, overlong and unmatched segments locally
between turns so we can distinguish segmentation from template mismatch.
No change to 0.21, no audio or feature logging and no automatic tuning.

Brad heard British currency defaults, symbol-first amounts and temperature
initials. The preview now requests dollars and cents by default while
respecting explicit units. Only the synthesis copy expands amounts and
temperature symbols. The managed prompt and generation settings remain
unchanged. Four synthetic Qwen turns respected the revised default,
explicit pounds and Fahrenheit. In-memory Alan playback data at 1.1×
round-tripped through local recognition for dollars, pounds and both
temperature scales. Brad confirmed both currency and temperature worked correctly on the
physical preview. Two missed wake attempts showed No match. The integers
were per-standby event counts, so the original misses cannot be scored
retrospectively. The preview now distinguishes a duration mismatch from
the second-closest acoustic distance. The 0.21 decision still uses full
precision. Scores appear only on the preview and are not logged.

Brad saw 0.2111 and 0.2122 misses and a duration mismatch. One briefly
seen number was uncertain and excluded. TV audio was present at the start,
so attribution to a particular utterance is uncertain. Keep 0.21 for a
quiet comparison. The preview shows the last four rejected segments during
standby, newest first, and clears them on disarm.

In the follow-up Brad asked about eight questions and reported two missed
wakes, both labelled Duration mismatch. Total attempts and retries were
not counted separately. No first-attempt percentage or TV effect can be
inferred. The duration guard compares frames above the energy floor with
each calibration example before applying the 0.21 distance threshold.
Keep both settings unchanged. Next compare candidate and reference frame
counts locally to distinguish short from long segments, without saving
audio. Repeat the negative phrases before considering any wider tolerance.

### Pacing and local pronunciation

Piper's sentence silence default was zero. At Alan 1.1× the median estimated
quiet gap across four synthetic replies was 367 ms. Adding 300, 350 and
400 ms gave 688, 745 and 794 ms respectively. These are signal estimates
between samples above 0.5% full scale. Three comma examples measured
114–119 ms. Selected 300 ms added for listening. The studio and worker
source produced the expected silent samples. The approved voice rendered
the appropriate musical and fish vowels in all five requested contexts.
All 50 voice tests passed. No managed worker was restarted. Listen for
natural punctuation with “Dr. J. R. Smith paid 3.50, then left. Really?”
and “The bass player went bass fishing. She caught a largemouth bass.”

### Household noise investigation

Brad estimates six first attempts in roughly eight questions with the
TV off. Both misses were duration mismatches. This small comparison
does not isolate a TV effect. Noise tolerance is a primary acceptance gate.

The [SP92 specifications](https://www.yealink.com/en/product-tech-specs/speakerphone-sp92)
list one microphone, noise, echo and reverberation cancellation. Read-only
USB mixer inspection showed only level and switch controls for capture and
playback. Processing state is unknown. Sonos uses a separate output so
hardware echo reference coverage cannot be assumed. The kiosk was active,
the private preview inactive and capture suspended. No household audio
was acquired. Browser processing was requested off. Playwright Firefox
162.0.1 reported three false flags even for individually enabled requests
on its fake input. On the actual appliance Brad confirmed NS on, EC off
and AGC off. In the quiet block Brad reported five miss readings in order,
0.2735, 0.2550, 0.2613, an uncertain −0.2550 and 0.2613. The signed
reading cannot represent a rejection at 0.21. Exclude it from numeric
comparisons. Brad confirmed zero first-attempt activations out of five
in quiet at normal speaking distance. No acknowledgement latency was
measurable for those failed attempts.

After fresh quiet calibration, Brad reported three passes, a miss at
0.2200, a pass and a miss at 0.2132. Interpreted as six separate attempts,
that gives 4/5 for the planned block and 4/6 overall for this sequence.
Both misses exceeded 0.21. Variation between calibrations prevents
attributing the difference to noise suppression alone.
At normal TV volume Brad reported a pass, a 0.2705 miss, a pass and
additional retries. Rapidly changing diagnostics could not be reliably
assigned to individual attempts. Rejected segments do not count as
false activations. The TV success rate, false-wake rate and physical
acknowledgement latency remain unknown. We stopped here, before music,
across-room and controlled negative trials in this block. Suppression did
not establish reliable household use. Freeze matcher tuning at 0.21.
The private profile and temporary forwards closed, the SP92 suspended,
and the regular kiosk remained active. The existing Glass Onion voice
contract contains the repeatable comparison for the next detector.

Three offline runs used one synthetic voice, five speeds, ten positives
and ten negatives per condition per run. Same synthetic input across
algorithms, quiet calibration, 0.21 throughout. Synthetic levels do not
correspond to measured distances or actual TV volume.

| Input | Current hits / 30 | Adaptive gate | Gate plus spectral subtraction |
|---|---:|---:|---:|
| Quiet | 30 | 30 | 30 |
| Softer | 16 | 16 | 16 |
| Steady noise | 0 | 30 | 30 |
| Lower competing speech | 12 | 17 | 17 |
| Higher competing speech | 0 | 4 | 4 |

The current matcher falsely accepted Hey Clive in each quiet run. Softer
calibration improved softer speech to 29/30 but doubled similar-phrase
errors to six of 30 negatives versus three in quiet. Baseline calibration
failed in every steady-noise and competing-speech block. Continuous sound
can prevent a quiet start or end, merge phrases or add voiced frames.
The adaptive gate still admitted false wakes. No automatic tuning.

Keep this matcher experimental. Compare [sherpa-onnx keyword spotting](https://k2-fsa.github.io/sherpa/onnx/kws/index.html)
first. It accepts custom keywords without training. Its [3M English-capable package](https://k2-fsa.github.io/sherpa/onnx/kws/pretrained_models/index.html)
lists a 4.4 MiB int8 encoder plus decoder, joiner and language files.
The [engine](https://github.com/k2-fsa/sherpa-onnx) is Apache-2.0. Check
weights and lexicon separately. [openWakeWord](https://github.com/dscripka/openWakeWord)
supports training a custom phrase, with CPU inference on short 16 kHz
frames. Code is Apache-2.0 and included pretrained models are CC BY-NC-SA
4.0. Review training inputs separately. Both can run locally. Require
offline processing, no standby export or retention, exact artifact checks,
approval and measured appliance CPU, RAM and latency before adoption.
This initial review preceded approval for the isolated Zipformer trial.

### Dedicated detector checkpoint

Brad approved only the December 2025 zh-en 3M Zipformer and isolated runtime
for this experiment. Verified upstream release digest, Apache-2.0 coverage
including the model directory, and both PyPI wheel hashes before execution.
See Glass Onion CLYDE_VOICE.md for pins and reproduction. Ubuntu Dev ran
sherpa-onnx 2.0.4 in a disposable Python 3.12 environment with internet sockets
blocked. The bundled lexicon covered both words without training. Smoke test
detected 9/10 with 0/10 false activations.

Three paired runs used the same synthetic Alan clips for both engines within
each run. Each row reuses 30 positive and 30 negative clips across conditions.
Piper varies between runs. Five positive rates ranged from 0.85 to 1.35.
Voice RMS was 0.045 or 0.015 for softer speech. Noise seed 42 mixed steady
noise at 0.012 or a spoken bulletin at 0.006 and 0.018. The template used
quiet calibration, the existing FFT approximation and 0.21 sensitivity.
Each cell gives detections and false activations respectively.

| Condition | Template | Zipformer chunk 8 |
| --- | --- | --- |
| Quiet | 30 / 4 | 25 / 2 |
| Softer | 13 / 2 | 26 / 3 |
| Steady noise | 0 / 0 | 13 / 3 |
| Lower competing speech | 11 / 1 | 19 / 3 |
| Higher competing speech | 0 / 0 | 10 / 1 |
| Total | 54 / 7 | 93 / 12 |

The template missed 96 of 150, Zipformer missed 57. All 12 Zipformer
false triggers were Hey Clive (15 exposures from three originals).
A separate short-clip check with 20 examples per phrase detected Clyde
15 and 18 times for chunks 8 and 16, but also Clive 12 and 15 times.
Neither triggered on Cloud, Claire or Brian. These deliberately hard
negatives cannot predict household false activations per hour.

One thread used 28.663 CPU seconds per 782.106 seconds of padded audio
including resampling, about 3.7% of one virtual core at real time. Detector
process peak RSS was 84.9–85.4 MiB excluding the generator. Engine import
and load took 472–513 ms. Median trigger offset from estimated clean speech
end was 314 ms, p95 433 ms across 93 hits. This measures input position,
excluding device and acknowledgement latency.

Keep Shift+C. Competing speech and near-name rejection still block deployment.
Test offline discrimination and longer negative streams before seeking a
supervised appliance trial. No microphone, playback or production changes.

All 54 voice tests passed. Both repositories passed Abbey validation,
backlog checks, review and Git whitespace checks. Removed the isolated
environment, downloaded archive and temporary results and confirmed the
trial directory was absent. No model assets entered either repository.

### Keyword discrimination follow-up

Rechecked the same model and runtime hashes on Ubuntu Dev. No training,
phrase-specific veto, microphone, playback or production change. The prior
clips had been discarded. Each sweep used fresh Alan speech, with an
identical in-memory input for each configuration within that sweep. See
Glass Onion voice/wake_sweep.py and CLYDE_VOICE.md for reproduction.
No suitable approved television or music recordings were available.

All 18 screening settings completed. With 50 positives and 50 negatives,
chunk 8 defaults (threshold 0.25, boost 1, one trailing blank, four active
paths) gave 29 hits and four false wakes. Thresholds 0.15, 0.40, 0.55
and 0.70 gave 31/4, 17/3, 7/0 and 2/0 respectively. Boost 1.5 gave 30/5.
Three trailing blanks kept 29/4 but raised p95 from 377 to 479 ms.
Chunk 16 defaults gave 30/4 and p95 486 ms. Eight paths gave 40/5 and
41/5 at chunks 8 and 16. No setting separated both names reliably.

Each extended block used 150 positive and 150 negative exposures across
the original five conditions. The separate near-name tests used 20 examples
of each of ten phrases at five speeds. Mixed cues are hits out of 20 in a
100-second continuous dialogue stream. Delay is median/p95 in milliseconds
after the estimated clean phrase end for hits only.

| Block and change from chunk 8 defaults | Hits | False | Delay | Quiet Clyde | Clive false | Mixed cues |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| A control | 107 | 10 | 299/424 | 18 | 12 | 8 |
| A threshold 0.15 | 108 | 10 | 299/426 | 18 | 12 | 8 |
| A boost 0.5 | 97 | 6 | 401/465 | 18 | 5 | 5 |
| B control | 100 | 11 | 313/442 | 19 | 15 | 6 |
| B eight paths | 117 | 16 | 290/424 | 20 | 16 | 10 |
| B eight paths and boost 0.5 | 92 | 6 | 387/446 | 18 | 13 | 2 |

In B, eight paths increased steady-noise hits from 16 to 24 of 30 and
high competing-speech hits from 10 to 16. It also accepted Glide 18,
Klein five and Clay three times. Five minutes of repeated synthetic dialogue
with some overlapping speech triggered once for B eight paths and zero
times for the other rows. No extra events occurred in the mixed cue streams.
These counts cannot establish a household rate or generalize to other speakers.
Both extended jobs overlapped and reached nine-minute limits during a second
batch of exploratory settings. Only fully completed rows above are included.
The repeatable harness retains these blocks and omits the incomplete batch.

A single-worker comparison used 260.47 seconds of fresh clips, 50 per class.
Default, eight paths, eight paths with 0.75 boost and that same setting with
chunk 16 took 11.54, 9.19, 9.31 and 7.17 CPU seconds (2.8–4.4% of one
virtual core at real time). These single measurements exclude resampling.
Worker peak RSS including fixtures was 93–122 MiB. Hits/false counts were
39/4, 42/6, 41/4 and 40/5. The intermediate boost at chunk 8 preserved
308/456 ms delay but accepted four of five Clive exposures. Chunk 16
raised delay to 468/616 ms. This sample cannot establish a speed advantage.

Hold physical integration. Changing the search trades off competing-speech
recall and similar names. Even a better threshold cannot be assumed to
recover a final consonant obscured by noise. A small locally trained
phrase classifier is worth evaluating with approved multi-speaker positives,
diverse similar-sounding negatives and mixed speech. Reserve separate
speakers and recordings for evaluation. Require explicit approval before
collecting speech, acquiring assets or training. Keep production Shift+C.

### Custom classifier feasibility and quiet closeout

**Decision.** Stop tuning both detectors. A small binary classifier can learn
from difficult negatives directly. Whether it separates final consonants in
overlapping speech remains unproven. Evaluate openWakeWord first. Its shared
English speech features and ONNX output suit Linux. Keep
[microWakeWord](https://github.com/OHF-Voice/micro-wake-word) as the smaller
TensorFlow alternative if the shared features or resource cost prove unsuitable.
No downloads of models, training installs, recording, inference on household
audio, playback or deployment during this assessment.

**Proposed inputs, pending approval.** Source and release metadata reviewed
on December 29. No downloaded bytes verified tonight. Record origin, revision,
licence, bytes and SHA-256 for each artifact in a private manifest before use.
Treat a locally calculated digest as a reproducibility pin only. Require
trusted upstream provenance or explicit review where publisher hashes are absent.

- [openWakeWord source](https://github.com/dscripka/openWakeWord/tree/368c03716d1e92591906a84949bc477f3a834455)
  at 368c03716d1e92591906a84949bc477f3a834455, Apache-2.0 code.
  The [PyPI 0.6.0 wheel](https://pypi.org/project/openwakeword/0.6.0/#files)
  SHA-256 is 6f423a4e3ae9dd0e3cd12b50ff8abf69679f687b4ab349d7c82c021c0e2abc9d.
  It is a different release from the source reviewed here.
- Only [v0.5.1](https://github.com/dscripka/openWakeWord/releases/tag/v0.5.1)
  melspectrogram.onnx (1,087,958 bytes) and embedding_model.onnx
  (1,326,578 bytes) are proposed. No publisher digest in the release API.
  Apply the repository's CC BY-NC-SA 4.0 pretrained-model restrictions
  conservatively pending [feature licence clarification](https://github.com/dscripka/openWakeWord/issues/338).
  Keep attribution and private use. No bundled wake heads, VAD or LiteRT models.
- [Piper sample generator](https://github.com/rhasspy/piper-sample-generator/tree/2971426a55072f7d22fec416ca7800df8bd23207)
  3.2.0 MIT code at 2971426a55072f7d22fec416ca7800df8bd23207.
  Proposed [v2 generator](https://github.com/rhasspy/piper-sample-generator/releases/tag/v2.0.0)
  en_US-libritts_r-medium.pt, 204,089,915 bytes. No release API digest.
  Review checkpoint provenance, loading safety and synthetic-data rights
  independently of code. This is a training asset, separate from approved Alan.
- Optional [negative features](https://huggingface.co/datasets/davidscripka/openwakeword_features/tree/main),
  CC BY-NC-SA 4.0. LFS SHA-256 for openwakeword_features_ACAV100M_2000_hrs_16bit.npy
  (17,280,000,128 bytes) is 721a66d0682c65a1b5c1da0aa109409cede1d20e28b15235c344b000cbb7654f.
  validation_set_features.npy (184,836,608 bytes) is
  a56a8a0f8e0efb91900acc6de4c0cdf4c564842e8475a7d49b36c039e17a690f.
  Reserve the latter for development validation only. Approve room impulses,
  noise, dialogue and music separately with source and split manifests.
  Use generated noise and simulated rooms for a first smoke test.

**Compatibility gate.** Follow the [training notebook](https://github.com/dscripka/openWakeWord/blob/368c03716d1e92591906a84949bc477f3a834455/notebooks/automatic_model_training.ipynb)
and [YAML](https://github.com/dscripka/openWakeWord/blob/368c03716d1e92591906a84949bc477f3a834455/examples/custom_model.yml)
locally. The trainer imports generate_samples before checking its generation
flag. The current generator exposes piper_sample_generator instead. Generate
clips separately with explicit speaker partitions. Use a reviewed, pinned
adapter to skip the obsolete import and feed split directories to augmentation
and training. Check split isolation and the actual ONNX feature path on a tiny
batch before scaling. Block network egress and automatic phonemizer downloads.

Use two disposable Linux environments. The following are dependency inputs
for a future lock, not a tested installation or permission to install.

- Generator pyproject requires audiomentations 0.33.0, piper-tts 1.3.0,
  NumPy 2.x, torch 2.x, matching torchaudio and webrtcvad. Verify checkpoint
  compatibility and dependency resolution before loading. Keep separate from Clyde.
- Trainer candidate Python 3.10, NumPy 1.26.4, torch and torchaudio 2.2.2,
  ONNX 1.14.0, ONNX Runtime 1.17.3 CPU, scipy, scikit-learn, tqdm, requests,
  PyYAML, mutagen 1.47.0, torchinfo 1.8.0, torchmetrics 1.2.0, speechbrain
  0.5.14, audiomentations 0.33.0, torch-audiomentations 0.11.0, acoustics
  0.2.6 and pronouncing 0.2.0. Resolve [setup metadata](https://github.com/dscripka/openWakeWord/blob/368c03716d1e92591906a84949bc477f3a834455/setup.py)
  including Linux speexdsp-ns and ai-edge-litert before approval. The legacy
  training extra caps torchaudio below 1. Avoid mixing it with torch 2.
  Use explicit CPU feature extraction with GPU training or match a separate
  GPU runtime to the approved CUDA stack. Export ONNX only. Exclude TFLite
  conversion and cloud notebooks. Freeze and hash all transitive wheels after
  resolving conflicts. No verified lock or resource reservation exists yet.

**Proposed pilot.** Use fixed seeds, an immutable split manifest, versioned
YAML, one local runner and an aggregate scorecard. Start with 100 smoke clips.
Scale to 10,000 positive and 10,000 matched negative clips, plus 2,000 of
each for validation. Include Hey Clive, Glide, Clay, Klein, partial phrases,
unrelated dialogue and Clyde's own speech. Balance speakers, rate, gain,
distance, room response and 0/5/10/20 dB speech or noise mixtures across
both classes. Split by original speaker, recording, noise source and room
before augmentation. Keep Alan benchmarks for regression. Reserve unseen
voices, sessions and programme material for the locked test. No household
recordings required for initial training. If separately consented, evaluate
each household speaker without enrolment. Any later adaptation requires
new consent and a fresh independent test set. Keep clips and features in
owner-only encrypted scratch outside Git. Set a deletion date and retain
only approved artifacts, provenance and aggregate results.

Train a width-32 dense head over frozen 16 × 96 features. Begin with a
short run and cap at 50,000 steps. Estimate 0.2–0.4 MiB for the float head
plus 2.3 MiB of shared ONNX files. Use 16 kHz mono and 80 ms frames locally.
Budget four CPU cores, 16 GiB RAM, 50 GiB scratch and an optional 6–8 GiB
free GPU allocation on ai-worker01 after approval and a capacity check.
Leave Ollama running and defer if contention is likely. Estimate one to two
engineering days for compatibility and evaluation setup, then 2–8 hours
for synthesis, augmentation and training on GPU. CPU-only may take a day or
longer. Re-estimate from the smoke batch. These are planning estimates.

**Proposed acceptance.** Freeze threshold, debounce and cooldown on validation.
Compare with the existing detectors using identical streams. Count first
attempts and every spurious trigger per hour of unpaused negative input.
Require at least 100 attempts per consenting speaker across normal and
across-room distances, slow/normal/fast speech, quiet, TV and music.
Aim for at least 95% quiet and 90% noisy first attempts per speaker, at most
1% false triggers for each near name over at least 100 examples per name,
and zero false wakes in 30 distinct hours of representative negative audio
(approximately 0.1/hour one-sided 95% Poisson upper bound). Report per-condition
counts and uncertainty. Target p95 detection under 500 ms from phrase end,
under 10% of one core and 150 MiB incremental RSS on the appliance. Measure
cue delay separately. Require zero activations during mute, quiet hours,
playback and settling, prompt release on disarm, visible standby, bounded
questions, interruption, Shift+C fallback, no standby export or retention
and no routine calibration. Separate approvals cover assets and compute,
consented physical evaluation and deployment.

### Local closeout

Glass Onion local commits separate speech and preview-only unit guidance
(0d6b97d), development wake controls and feedback (b5c02ee), offline
experiments (ff55681) and planning (93a5603). No push or release.
Quiet checks passed for 56 voice tests using in-memory data, 214 app
tests, TypeScript, ESLint and a disposable managed build with experimental
flags requested. The resulting assets excluded wake controls, cue endpoints
and private-profile markers. No browser or physical trials were repeated
during quiet hours. The private profile file retained mode 0600 under
0700 directories. Abbey regenerated the Glass Onion backlog count after
the pronunciation entry. Both repositories passed validation, backlog
checks, review and whitespace checks.

## Lessons Learned

Calibration, competing speech and speaker wake-up each affected the interaction.
A louder cue or more permissive detector would not solve all three. Keep the
cue, early question protection and visual indicators available for reuse.
Speech pacing and contextual pronunciation can be reviewed separately from
activation. Household keyboard-free operation is a Glass Onion requirement.

## Next Steps

- Start read-only project awareness using approved authoritative records and
  silent text tests for citations, freshness, conflicts, missing data and denied
  sources. No household profile injection, writes, audio or proactive actions.
- Retain the development backlog for pronunciation, humour originality,
  repeated punchlines, curated knowledge and latency. Keep the private profile
  disabled. No wake model work until separately approved.

## Notes

Stopping the preview removes trial state. No production rollback is needed.
