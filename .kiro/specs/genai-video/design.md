# Design Document: genai-video V0.1

## Overview

**genai-video** turns a prompt into a 15–30 second motion graphic. One coding agent authors the content. The controller enforces nine requirements, including an edit loop invoked only for defects.

The design leverages **GiveMotion 0.1.9** as the rendering engine (selected via PoC for 2.3× faster render time vs HyperFrames), FFmpeg for media processing, and headless Chrome for HTML-to-video conversion. The entire pipeline runs locally without external GenAI models, backends, or databases—relying solely on the agent's code generation capabilities and deterministic tooling.

**Key Design Principles:**
- **Single HTML Composition:** All scenes, styles, and animations live in one `index.html` file
- **Declarative Format:** HTML attributes (`data-width`, `data-start`, `data-duration`) define video structure
- **Built-in Validation:** GiveMotion CLI provides check, snapshot, and render commands
- **Self-Healing:** Edit loop with bounded iterations (max 11 total) corrects defects automatically
- **Local runtime:** Node.js 20+, GiveMotion 0.1.9, Chrome, FFmpeg and ffprobe.

---

## Architecture

### High-Level System Design

```text
Prompt → Script → Storyboard → HTML → Check → Snapshot → Review
                                         ↓        ↓         ↓
                                        Edit Loop (on defect)
                                           ↳ revalidate from earliest affected stage
Review approval for current inputs → Render → Post-Verification → Delivery
Process or validation failure without a recovery path → Stop and report
```

### Component Responsibilities

| Component | Responsibility | Input | Output |
|-----------|---------------|-------|--------|
| **Script Generator** | Parse prompt, generate narrative + scene list | Prompt (10-500 chars) | `script.md` |
| **Storyboard Builder** | Assign precise timing to each scene | `script.md` | `storyboard.md` |
| **Source Generator** | Write HTML composition with animations | `storyboard.md` | `index.html` |
| **Check Validator** | Static analysis for layout defects | `index.html` | Exit code + warnings |
| **Snapshot Preview** | Generate contact sheet of keyframes | `index.html` | `snapshot/*.png` |
| **Review QA** | Inspect content and score quality | Prompt, Script, Storyboard, HTML, Check, frames | `review.json` |
| **Edit Loop** | Apply targeted fixes to defects | Defect descriptions | Updated `index.html` |
| **Render Engine** | Convert HTML to MP4 via GiveMotion | `index.html` | `output.mp4` |
| **Post-Verification** | Validate MP4 duration/resolution/size | `output.mp4` | `verify.json` |

---

## Components and Interfaces

### 1. Pipeline Controller

**Purpose:** Orchestrate stage execution, track iterations, handle errors.

**Interface:**
```typescript
interface PipelineController {
  execute(prompt: string, outputDir: string): Promise<PipelineResult>;
  getCurrentStage(): PipelineStage;
  getIterationCount(stage: PipelineStage): number;
  canRetry(stage: PipelineStage): boolean;
}

enum PipelineStage {
  SCRIPT_GENERATION,
  STORYBOARD_BREAKDOWN,
  SOURCE_GENERATION,
  CHECK,
  SNAPSHOT,
  REVIEW,
  EDIT_LOOP,
  RENDER,
  POST_VERIFY
}

interface PipelineResult {
  success: boolean;
  outputPath?: string;  // Path to output.mp4 if successful
  error?: string;
  metrics: {
    totalIterations: number;
    reviewScore: number;
    renderTime: number;
    warnings: number;
  };
}
```

**Iteration Limits:**
- Check stage: max 5 iterations
- Snapshot stage: max 3 iterations
- Review stage: max 3 iterations
- **Total across all stages: max 11 iterations**

**State Tracking:**
```typescript
interface PipelineState {
  currentStage: PipelineStage;
  iterations: Map<PipelineStage, number>;
  artifacts: {
    scriptPath?: string;
    storyboardPath?: string;
    compositionPath?: string;
    snapshotDir?: string;
    reviewPath?: string;
    outputPath?: string;
  };
  logs: string[];  // Append-only log for edit-log.md
}
```

---

### 2. Script Generator

**Purpose:** Convert user prompt into structured narrative + scene list.

**Input Validation:**
```typescript
interface PromptValidation {
  validate(prompt: string): ValidationResult;
}

interface ValidationResult {
  valid: boolean;
  length: number;
  error?: string;  // "Prompt too short (5 chars, min 10)" or "Prompt too long (520 chars, max 500)"
}
```

**Output Format (`script.md`):**
```markdown
# Video Script

## Narrative
[2-3 sentence summary addressing key nouns/verbs from prompt]

## Scenes

### Scene 1: [Title]
- Duration: [X] seconds
- Visual: [Description of visual elements]
- Text Overlay: "[Text to display]"

### Scene 2: [Title]
...

## Metadata
- Total Duration: [15-30] seconds
- Scene Count: [3-10]
```

**Algorithm:**
```
function generateScript(prompt: string): Script {
  if (prompt.length < 10 || prompt.length > 500) {
    throw ValidationError('length constraint: 10–500 characters')
  }

  // Extract key concepts from prompt
  concepts = extractKeyNouns(prompt) + extractKeyVerbs(prompt)

  // Generate narrative that addresses all concepts
  narrative = generateNarrative(concepts, prompt)

  // Determine scene count (3-10 based on concept density)
  sceneCount = clamp(concepts.length, 3, 10)

  // Allocate duration budget (15-30s total)
  targetDuration = chooseDuration(prompt.complexity)
  sceneDurations = distributeDuration(targetDuration, sceneCount)

  // Generate scene list
  scenes = []
  for i in 0..<sceneCount {
    scene = {
      index: i + 1,
      duration: sceneDurations[i],
      visual: generateVisualDescription(concepts[i], narrative),
      textOverlay: generateTextOverlay(concepts[i])
    }
    scenes.append(scene)
  }

  return Script(narrative, scenes)
}
```

---

### 3. Storyboard Builder

**Purpose:** Assign precise start/end times to each scene with no gaps/overlaps.

**Input:** `script.md` (scene list with durations)

**Output Format (`storyboard.md`):**
```markdown
# Storyboard

## Timeline

| Scene | Start (s) | End (s) | Duration (s) | Visual Description | Text Overlay |
|-------|-----------|---------|--------------|-------------------|--------------|
| 1     | 0.0       | 8.0     | 8.0          | [Visual]          | "[Text]"     |
| 2     | 8.0       | 18.0    | 10.0         | [Visual]          | "[Text]"     |
| 3     | 18.0      | 24.0    | 6.0          | [Visual]          | "[Text]"     |

**Total Duration:** 24.0 seconds
```

**Duration normalization (R2.2–R2.4)**

Use exact decimal seconds (or integer ticks at the input precision). Reject non-finite values and an invalid Script total T. Clamp each duration to [1,15]. Compute residual T minus the adjusted sum even when the adjusted sum is still in [15,30]. In scene order, first use scenes that were already in range, then remaining scenes. For a positive residual add at most 15 minus current duration, for a negative one subtract at most current duration minus 1. Reduce the residual after each transfer. Log the clamp and each transfer before writing the Storyboard.

The feasible total interval for N scenes is [N,15N], containing every allowed T for N in [3,10]. Require zero residual. Construct entries in Script order from a running start of zero, end = start + adjusted duration, next start = end. Copy scene index, visual and overlay. Check the last end equals T. For example [16,4,4] becomes [15,5,4], retaining 24 s.

---

### 4. Source Generator

**Purpose:** Write single HTML file with all scenes, styles, and animations.

**Output:** `index.html` following GiveMotion composition format.

**Composition structure (excerpt, abbreviated JS and CSS)**
```html
<!doctype html>
<html data-width="1920" data-height="1080" data-fps="30" data-duration="24">
<head>
<meta charset="UTF-8">
<style>
  /* CSS variables and scene styles */
  :root { --bg: #060818; --accent: #00d4ff; }
  body { background: var(--bg); font-family: sans-serif; }
  .scene { display: flex; justify-content: center; align-items: center; }

  /* Per-scene custom styles */
  #s1 { flex-direction: column; }
  #s1-title { font-size: 128px; font-weight: 900; opacity: 0; }
  ...
</style>
</head>
<body>

  <!-- Scene elements -->
  <section class="scene" id="s1" data-start="0" data-duration="8">
    <h1 id="s1-title">Video-as-Code</h1>
    <p id="s1-sub">AI Agent · GiveMotion · FFmpeg</p>
  </section>

  <section class="scene" id="s2" data-start="8" data-duration="10">
    ...
  </section>
  <section class="scene" id="s3" data-start="18" data-duration="6">...</section>
  <script>
    // Animation timelines for each scene
    gm.timeline('#s1')
      .to('#s1-title', { opacity: 1, y: 0, duration: 0.65, ease: 'power3.out' }, 0.75)
      .from('#s1-title', { y: 70, opacity: 0 }, 0.75)
      .to('#s1-sub', { opacity: 1, duration: 0.7, ease: 'power2.out' }, 1.5);

    gm.timeline('#s2')
      ...
    gm.timeline('#s3')
      ...
  </script>
</body>
</html>
```

**Key Attributes:**
- `<html data-duration>`: Must equal sum of all scene durations
- `<section data-start>`: Must equal sum of all preceding scene durations
- `<section data-duration>`: Scene duration from storyboard

**Animation API Patterns (from PoC):**
```javascript
// Fade in with upward motion
gm.timeline('#s1')
  .to('#element', { opacity: 1, y: 0, duration: 0.6 }, 0.3)
  .from('#element', { y: 28, opacity: 0 }, 0.3)

// Staggered animation for multiple elements
gm.timeline('#s2')
  .to('.stat', { opacity: 1, y: 0, duration: 0.7, stagger: 0.35 }, 0.3)
  .from('.stat', { y: 80, opacity: 0 }, 0.3)

// Scale animation with filter
gm.timeline('#s3')
  .to('#title', { opacity: 1, scale: 1, duration: 0.85 }, 0.75)
  .from('#title', { scale: 0.6, filter: 'blur(10px)', opacity: 0 }, 0.75)

// Repeating pulse animation
gm.timeline('#s3')
  .to('#pulse', { scale: 2.2, opacity: 0, duration: 2.5, repeat: -1 }, 0.3)
```

**Algorithm:**
```
function generateSource(storyboard: Storyboard): HTML {
  html = createHTMLDocument()

  // Set root attributes
  html.setAttribute('data-width', 1920)
  html.setAttribute('data-height', 1080)
  html.setAttribute('data-fps', 30)
  html.setAttribute('data-duration', storyboard.totalDuration)

  // Generate CSS styles
  styles = generateGlobalStyles() + generateSceneStyles(storyboard)
  html.head.appendChild(styleTag(styles))

  // Generate scene elements
  for entry in storyboard.entries {
    section = createElement('section')
    section.id = `s${entry.sceneIndex}`
    section.className = 'scene'
    section.setAttribute('data-start', entry.startTime)
    section.setAttribute('data-duration', entry.duration)

    // Add visual elements based on description
    elements = generateVisualElements(entry.visual, entry.textOverlay)
    section.appendChild(elements)

    html.body.appendChild(section)
  }

  // Generate animation scripts
  script = generateAnimationScripts(storyboard)
  html.body.appendChild(scriptTag(script))

  // Verify attribute consistency
  assert(sumOfSceneDurations() == html.getAttribute('data-duration'))
  assert(eachSceneStartEqualsSum())

  return html
}
```

---

### 5. Check Validator

**Process contract shared by R4, R5, R8 and R9.** Pin GiveMotion 0.1.9 and resolve its local CLI entry from the installed package. Commands below show the CLI equivalents. Run with the current job directory as cwd. Use separate arguments, including paths with spaces. Do not pass user content to a shell.

```ts
const result = spawnSync(process.execPath, [cliEntry, ...args], {
  cwd: jobDir, encoding: 'utf8', shell: false, timeout: timeoutMs, maxBuffer: outputLimit
})
if (result.error || result.signal || result.status === null) {
  throw processFailure(result)
}
const { status, stdout, stderr } = result
```

Use the same process contract for native binaries with executable and argument array separated. Retain diagnostics including stderr independently of the JSON payload. Reject malformed or inconsistent results. A startup error, timeout or truncated stream is a process failure, never a composition defect.

Run `npx givemotion check index.html --json`. Parse stdout even on exit 1. Require boolean `ok`, nonnegative integer counts `errors` and `warnings`, and array `issues`. On exit 0 with ok=true and errors=0, record warnings and UTC pass time and continue. On exit 1 with ok=false, positive errors and actionable issues, log each issue and route to Check correction. Other cases halt with diagnostics. Warnings alone affect the rubric without forcing a correction.

### 6. Snapshot Preview

Run `npx givemotion snapshot index.html -o snapshot --json` with a fresh snapshot directory per attempt. On nonzero exit log both streams, retry once in a clean location, then halt on repeated failure. This retry does not edit the source or spend a correction. A successful process with a broken payload fails validation immediately.

Read `sheet`, `files` and `times` from stdout. Require the current attempt's nonempty, decodable `sheet.png` and equally sized arrays of timestamped PNGs (e.g. `t0_00s.png`) and finite timestamps. Verify files are inside that directory. Count individual files only. Pair each file with its original numeric time by index. Never infer exact timing from rounded filenames or count stale files.

For every Scene require a sample with `start <= t && t < end`. Record missing IDs. Under the Snapshot budget, regenerate with `--times` and a comma-separated list including existing sample times and missing scene midpoints. Recheck returned times after frame quantization. Inspect the sheet and representative frames using the AGIS ketchup-video approach. Record timestamps for required content. An intentional blank transition does not replace a readable hold.

### 7. Review QA

The Agent evaluates the current evidence. Associate each result with the inputs that produced it. Record explicit subjects, actions and required text from the Prompt once, with the narrative and frame evidence for each. Use the same concepts in Script and Review. Missing ability to inspect images halts delivery.

| Component | Rule | Points |
|---|---|---|
| Warnings | 0 / 1–5 / 6–10 / >10 | 30 / 20 / 10 / 0 |
| Coverage | Every scene has a timestamp in its own interval / otherwise | 30 / 0 |
| Timing | Absolute difference between sum of actual section.scene data-duration and root data-duration ≤0.1 s / otherwise | 20 / 0 |
| Prompt | Narrative covers all key nouns and verbs / otherwise | 20 / 10 |

Read numeric attributes from the parsed HTML and reject missing or invalid values. R3.7 still requires exact structural timing before Check. Sum the four components. A score of at least 75 is necessary. Missing or contradicted mandatory content or illegible required overlays block approval even with a high score. Record the failing scene and reason. Use Review corrections for content defects or the weakest score contributor.

Example `review.json` for a three-scene draft with an optional detail omitted:

```json
{
  "reviewScore": 90,
  "breakdown": {"warnings": 30, "snapshotCoverage": 30, "timingAccuracy": 20, "promptFidelity": 10},
  "mandatoryContentPassed": true,
  "evidence": [{"scene":1,"t":2.3,"finding":"Title visible"},{"scene":2,"t":12.43,"finding":"Requested steps readable"},{"scene":3,"t":21,"finding":"Closing action visible"}],
  "missingConcepts": ["optional background texture"],
  "decision": "render"
}
```

### 8. Edit Loop

Maintain one state per run. Start counters at zero. The initial evaluation, CLI retry and revalidation are free. A targeted correction spends one attempt against its triggering stage. Do not reset counts on a stage transition. Log the stage, scene IDs, defect, change, count and outcome in `edit-log.md`.

```text
limits = {Check: 5, Snapshot: 3, Review: 3}
repeat:
    result = evaluate in order, reusing only valid evidence
    if fatal: halt with diagnostics
    if current Review approved: persist review.json and leave loop for Render
    stage = first failing stage
    if used[stage] >= limits[stage] or sum(used) >= 11: report unresolved defect and halt
    apply smallest correction and increment used[stage]
    invalidate dependent results and loop back to evaluation
```

A change to Script rebuilds affected Storyboard entries and HTML. A timing change updates downstream scene starts. HTML changes always revalidate R3 then Check, Snapshot and Review. A sampling-only correction keeps Check and regenerates Snapshot and Review. Resolve overflow by adjusting the affected layout and contrast by changing the offending colors. Preserve required text. An edit on the last attempt is evaluated before exhaustion is tested.

### 9. Render Engine Integration

Before Check verify Node.js major ≥20 and the pinned CLI, run `npx givemotion doctor` for Chrome and FFmpeg, and test `ffprobe -version`. Report unavailable dependencies or failed probes. Accept a Chrome installation discovered by GiveMotion outside PATH.

After approval, run `npx givemotion render index.html -o output.mp4` once in a job directory without pre-existing output. Any nonzero status, missing output or process failure halts with logs. Never retry Render automatically. Test R8.5 separately using two fresh destinations and the same source and runtime, comparing duration, resolution and frame rate.

### 10. Post-Verification

```bash
ffprobe -v error -show_entries format=duration,size:stream=codec_type,codec_name,width,height,avg_frame_rate -of json output.mp4
```

Require status 0, parse JSON stdout, select the single video stream by codec_type, require h264 and reject audio. Parse format.duration and format.size and divide the two numbers in avg_frame_rate. Fail closed on absent, malformed, non-finite or zero-denominator data. Check dimensions as integers and size as integer bytes. Use original precision for comparisons.

```ts
if (width !== 1920 || height !== 1080) fail("resolution")
if (Math.abs(fps - 30) > 1) fail("fps")
if (duration < 15 || duration > 30 || Math.abs(duration - expectedDuration) > 0.5) fail("duration")
if (fileSize <= 100_000 || fileSize >= 50_000_000) fail("size")
```

**Output (`verify.json`):**
```json
{
  "duration_s": 24.067,
  "resolution": "1920×1080",
  "fps": 30.0,
  "file_size_bytes": 2025472,
  "review_score": 90,
  "exit_code": 0
}
```

**Success Criteria:**
All checks pass → Write `verify.json`, report success with absolute path to `output.mp4`

**Failure Handling:**
Any check fails → Log measured value + expected constraint, halt, do NOT deliver MP4 to user

---

## Data Models

### Script
```typescript
interface Script {
  narrative: string;        // 2-3 sentence summary
  scenes: Scene[];          // 3-10 scenes
  metadata: {
    totalDuration: number;  // 15-30 seconds
    sceneCount: number;
  };
}

interface Scene {
  index: number;            // 1-based
  duration: number;         // Raw seconds, normalized by Storyboard Builder
  visual: string;           // Description of visual elements
  textOverlay: string;      // Text to display
}
```

### Storyboard
```typescript
interface Storyboard {
  entries: StoryboardEntry[];
  totalDuration: number;
}

interface StoryboardEntry {
  sceneIndex: number;
  startTime: number;        // Seconds from 0
  endTime: number;
  duration: number;
  visual: string;
  textOverlay: string;
}
```

### HTML Composition
```typescript
interface Composition {
  metadata: {
    width: number;          // 1920
    height: number;         // 1080
    fps: number;            // 30
    duration: number;       // Storyboard total
  };
  scenes: SceneElement[];
  styles: string;           // Embedded CSS
  animations: string;       // Embedded JS
}

interface SceneElement {
  id: string;               // "s1", "s2", ...
  dataStart: number;
  dataDuration: number;
  children: HTMLElement[];
}
```

### Pipeline Artifacts
```typescript
interface Artifacts {
  scriptPath: string;         // script.md
  storyboardPath: string;     // storyboard.md
  compositionPath: string;    // index.html
  snapshotDir: string;        // snapshot/
  reviewPath: string;         // review.json
  editLogPath: string;        // edit-log.md
  outputPath: string;         // output.mp4
  verifyPath: string;         // verify.json
}
```

---

## Error Handling

| Condition | Controller action |
|---|---|
| Invalid input, dependency failure or malformed output | Stop and record cause |
| Check errors with a validated issues report | Check correction |
| Snapshot CLI exits nonzero | Retry once, then stop |
| Missing scene coverage | Snapshot correction |
| Review rejects current revision | Review correction |
| Budget exhausted and defect persists | Record unresolved defects and halt |
| Render or verification failure | Halt without delivery |

Keep per-job artifacts separate. Never report approval or delivery from a previous revision.

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Script Generation Bounds

*For any* valid prompt (10–500 characters), the generated script SHALL contain between 3 and 10 scenes (inclusive), and the sum of all scene durations SHALL be between 15 and 30 seconds (inclusive).

**Validates: Requirements 1.1, 1.2**

### Property 2: Input Validation Rejection

*For any* prompt with length less than 10 characters or greater than 500 characters, the system SHALL reject the input with an error message describing the length constraint.

**Validates: Requirements 1.3**

### Property 3: Storyboard Timing Continuity

*For any* storyboard, every scene's start time SHALL equal the sum of all preceding scene durations, ensuring no gaps or overlaps in the timeline.

**Validates: Requirements 2.2**

### Property 4: Duration Consistency

*For any* storyboard, the declared total duration SHALL equal the sum of all individual scene durations, and this total SHALL be between 15 and 30 seconds (inclusive).

**Validates: Requirements 2.3**

### Property 5: Scene Duration Clamping

Clamp first, then redistribute the residual. Each adjusted scene is in [1,15] and the sum equals the original Script total.

**Validates: Requirements 2.4**

### Property 6: HTML Metadata Accuracy

*For any* storyboard input, the generated HTML SHALL have `data-width="1920"`, `data-height="1080"`, `data-fps="30"`, and `data-duration` equal to the storyboard total duration.

**Validates: Requirements 3.2**

### Property 7: Scene Data Preservation

*For any* storyboard, each scene's index, start time, and duration from the storyboard SHALL be accurately embedded in the corresponding `<section>` element's attributes in the generated HTML.

**Validates: Requirements 3.3**

### Property 8: No External CSS Resources

*For any* generated HTML composition, there SHALL be no `<link rel="stylesheet">` tags—all CSS SHALL be embedded in `<style>` tags within the `<head>`.

**Validates: Requirements 3.5**

### Property 9: No External JavaScript Resources

*For any* generated HTML composition, there SHALL be no `<script src="...">` tags—all JavaScript SHALL be embedded inline or use only the GiveMotion built-in `gm` global.

**Validates: Requirements 3.6**

### Property 10: HTML Duration Consistency

*For any* generated HTML composition, the sum of all `data-duration` values on `<section>` elements SHALL equal the `data-duration` attribute on the `<html>` element.

**Validates: Requirements 3.7**

### Property 11: HTML Timing Sequence

*For any* generated HTML composition, each `<section>` element's `data-start` value SHALL equal the sum of all preceding sections' `data-duration` values.

**Validates: Requirements 3.7**

### Property 12: Check Stage Iteration Limit

At most five Check corrections are allowed. Accept a successful fifth correction, including a pass with warnings.

**Validates: Requirements 4.3**

### Property 13: Snapshot Coverage Requirement

Each scene requires a timestamp in [start,end). Any uncovered scene triggers a Snapshot correction, with at most three corrections.

**Validates: Requirements 5.5**

### Property 14: Review Score Calculation

The four scores in §7 add up to the total. A high total cannot override a mandatory content failure.

**Validates: Requirements 6.1**

### Property 15: Total Edit Loop Iteration Limit

*For any* sequence of edit operations across all stages (Check, Snapshot, Review), the total number of edit loop iterations SHALL NOT exceed 11 (5 for Check + 3 for Snapshot + 3 for Review).

**Validates: Requirements 7.1**

### Property 16: Dependency Detection

Missing Node.js 20+, GiveMotion 0.1.9, FFmpeg, Chrome or ffprobe blocks Check and Render with diagnostics.

**Validates: Requirements 8.4**

### Property 17: Duration Tolerance Validation

*For any* measured duration D and expected duration E, the validation SHALL pass if and only if |D - E| ≤ 0.5 seconds AND 15.0 ≤ D ≤ 30.0 seconds.

**Validates: Requirements 9.2**

### Property 18: Resolution Exact Match

*For any* measured video resolution, the validation SHALL pass if and only if the resolution equals exactly 1920×1080 pixels.

**Validates: Requirements 9.3**

### Property 19: Frame Rate Tolerance Validation

*For any* measured frame rate F, the validation SHALL pass if and only if |F - 30.0| ≤ 1.0 fps.

**Validates: Requirements 9.4**

### Property 20: File Size Range Validation

An integer byte count S passes exactly when 100,000 < S < 50,000,000.

**Validates: Requirements 9.5**

---

## Testing Strategy

### Dual Testing Approach

This project uses **both unit/integration tests AND property-based tests** as complementary strategies:

- **Unit and Integration Tests**: Verify specific examples, CLI tool integration, file I/O, and error handling workflows
- **Property-Based Tests**: Verify universal invariants across all inputs (timing consistency, validation logic, bounds checking)

Together, these approaches provide comprehensive coverage: unit tests catch concrete bugs in integration points, while property tests verify correctness guarantees hold across the entire input space.

---

### Unit Tests

**Script Generator:**
- Example: 9 chars → error, 10 chars → pass, 500 chars → pass, 501 chars → error
- Example: Specific prompt → verify scene count in range 3-10
- Example: Multiple prompts with varying complexity → verify duration allocation 15-30s

**Storyboard Builder:**
- Example: Specific script → verify no timing gaps/overlaps
- Example: Scene with 0.5s duration → adjusted to 1s
- Example: Scene with 20s duration → adjusted to 15s

**Source Generator:**
- Example: Specific storyboard → verify HTML structure matches
- Example: Generated HTML → verify no `<link>` or `<script src>` tags

**Check Validator:**
- Example: Mocked check output with exit code 0 → verify parsing
- Example: Mocked check output with warnings → verify warning extraction

**Review QA:**
- With no warnings, full coverage, correct timing and full fidelity expect 100. Missing the required action despite 90 points blocks Render.
- Example: Prompt "build video" with narrative covering "build" and "video" → verify fidelity = 20

**Edit Loop:**
- Example: Trigger 3 check failures → verify iteration count = 3
- Example: Trigger 6 check failures → verify halt at iteration 5

**Post-Verification:**
- Example: Duration 24.2s, expected 24.0s → pass (within ±0.5s)
- Example: Duration 14.4s → fail (below 15.0s minimum)

---

### Integration Tests

**End-to-End Pipeline:**
1. **Happy Path:** Valid 50-char prompt → all stages pass → output.mp4 delivered with verify.json
2. **Edit Loop Recovery:** report a composition error, fix it on correction five, accept a warning-only pass and recheck Snapshot and Review.
3. **Max Iterations Exhaustion:** Artificially broken HTML → 5 check iterations → halt with unresolved defects
4. **Render Failure:** inject a nonzero renderer exit after approval. Assert one call, diagnostics and no delivery.

**GiveMotion CLI Integration:**
- Check with `--json` on the PoC. Read numeric warnings and errors from stdout. Test warnings with exit 0, actionable errors with exit 1, invalid JSON, launch errors and paths with spaces.
- Snapshot with `--json`. Verify `sheet.png`, paired files and times, and reject stale artifacts. Test exit sequences [1,0] and [1,1], each exactly two calls without using an edit.
- Alter HTML in Review. Verify Check and Snapshot run again before approval. A newly introduced error blocks Render.
- Render an unchanged 24s composition twice in separate test jobs. Compare measured metadata (R8.5).

**FFprobe Integration:**
- Test metadata extraction from known MP4 → verify correct duration/resolution/fps parsing
- Test tolerance edge cases: 29.5 fps → pass, 28.5 fps → fail

**Dependency Validation:**
- Test with Node.js 18 → error "Node.js 20+ required"
- Simulate missing Chrome or FFmpeg via doctor, and missing ffprobe independently.

---

### Property-Based Tests

**Property Testing Library:** Use **fast-check** (JavaScript/TypeScript PBT library)

**Configuration:** Each property test MUST run **minimum 100 iterations** due to randomization

**Tagging Convention:** Each test MUST include a comment referencing its design property:
```javascript
// Feature: genai-video, Property 1: Script Generation Bounds
test('Script generation produces 3-10 scenes and 15-30s duration', () => { ... });
```

---

#### Property Test Implementations

**Property 1: Script Generation Bounds**
```javascript
// Feature: genai-video, Property 1: Script Generation Bounds
fc.assert(fc.property(
  fc.string({ minLength: 10, maxLength: 500 }),
  (prompt) => {
    const script = generateScript(prompt);
    return script.scenes.length >= 3 && script.scenes.length <= 10 &&
           script.metadata.totalDuration >= 15 && script.metadata.totalDuration <= 30;
  }
), { numRuns: 100 });
```

**Property 2: Input Validation Rejection**
```javascript
// Feature: genai-video, Property 2: Input Validation Rejection
fc.assert(fc.property(
  fc.oneof(
    fc.string({ maxLength: 9 }),
    fc.string({ minLength: 501 })
  ),
  (invalidPrompt) => {
    expect(() => generateScript(invalidPrompt)).toThrow(/length constraint/);
    return true;
  }
), { numRuns: 100 });
```

**Property 3: Storyboard Timing Continuity**
```javascript
// Feature: genai-video, Property 3: Storyboard Timing Continuity
fc.assert(fc.property(
  arbitraryStoryboard(),  // Custom generator
  (storyboard) => {
    for (let i = 1; i < storyboard.entries.length; i++) {
      if (storyboard.entries[i].startTime !== storyboard.entries[i-1].endTime) {
        return false;  // Gap or overlap detected
      }
    }
    return true;
  }
), { numRuns: 100 });
```

**Property 4: Duration Consistency**
```javascript
// Feature: genai-video, Property 4: Duration Consistency
fc.assert(fc.property(
  arbitraryStoryboard(),
  (storyboard) => {
    const sumOfScenes = storyboard.entries.reduce((sum, e) => sum + e.duration, 0);
    return Math.abs(sumOfScenes - storyboard.totalDuration) < 0.001 &&
           storyboard.totalDuration >= 15 && storyboard.totalDuration <= 30;
  }
), { numRuns: 100 });
```

**Property 5: Scene Duration Clamping**

Generate raw duration lists by transferring time between two entries of a valid Script. Exercise the actual builder. Require [1,15] for every duration, exact conservation of the input total and logged adjustments. Include [16,4,4] and [0.5,7.5,7].

**Property 6-7: HTML Metadata and Scene Data Preservation**
```javascript
// Feature: genai-video, Property 6: HTML Metadata Accuracy, Property 7: Scene Data Preservation
fc.assert(fc.property(
  arbitraryStoryboard(),
  (storyboard) => {
    const html = generateSource(storyboard);
    const htmlDuration = parseFloat(html.root.getAttribute('data-duration'));

    // Check metadata
    if (html.root.getAttribute('data-width') !== '1920') return false;
    if (html.root.getAttribute('data-height') !== '1080') return false;
    if (html.root.getAttribute('data-fps') !== '30') return false;
    if (Math.abs(htmlDuration - storyboard.totalDuration) > 0.001) return false;

    // Check each scene's data preservation
    const sections = html.querySelectorAll('section.scene');
    for (let i = 0; i < storyboard.entries.length; i++) {
      const entry = storyboard.entries[i];
      const section = sections[i];
      if (parseFloat(section.getAttribute('data-start')) !== entry.startTime) return false;
      if (parseFloat(section.getAttribute('data-duration')) !== entry.duration) return false;
    }

    return true;
  }
), { numRuns: 100 });
```

**Property 8-9: No External Resources**
```javascript
// Feature: genai-video, Property 8: No External CSS, Property 9: No External JS
fc.assert(fc.property(
  arbitraryStoryboard(),
  (storyboard) => {
    const html = generateSource(storyboard);
    const htmlString = html.toString();

    const hasExternalCSS = /<link[^>]+rel=["']stylesheet["']/i.test(htmlString);
    const hasExternalJS = /<script[^>]+src=/i.test(htmlString);

    return !hasExternalCSS && !hasExternalJS;
  }
), { numRuns: 100 });
```

**Property 10-11: HTML Duration and Timing Consistency**
```javascript
// Feature: genai-video, Property 10: HTML Duration Consistency, Property 11: HTML Timing Sequence
fc.assert(fc.property(
  arbitraryStoryboard(),
  (storyboard) => {
    const html = generateSource(storyboard);
    const sections = html.querySelectorAll('section.scene');

    // Property 10: Sum of section durations == html duration
    const sumOfSections = Array.from(sections).reduce((sum, s) =>
      sum + parseFloat(s.getAttribute('data-duration')), 0);
    const htmlDuration = parseFloat(html.root.getAttribute('data-duration'));
    if (Math.abs(sumOfSections - htmlDuration) > 0.001) return false;

    // Property 11: Each data-start equals sum of preceding durations
    let expectedStart = 0;
    for (const section of sections) {
      const actualStart = parseFloat(section.getAttribute('data-start'));
      if (Math.abs(actualStart - expectedStart) > 0.001) return false;
      expectedStart += parseFloat(section.getAttribute('data-duration'));
    }

    return true;
  }
), { numRuns: 100 });
```

**Properties 12–16: generated inputs and independent assertions**

Drive the actual controller with a scripted process runner and recorded visual decisions. For each property generate at least 100 runs and retain failing seeds.

| Property | Input variation | Observable assertions |
|---|---|---|
| 12 | Zero through six Check failures followed by warning-only success | First evaluation free, five fixes maximum, sixth failure halts |
| 13 | Vary timestamps including duplicate samples and exact boundaries | Each [start,end) contains a sample. For scenes [0,8), [8,18), [18,24), times [1,2,18] miss scene 2 while [1,8,18] pass |
| 14 | Warning counts around 0,5,10, missing content, altered section durations | Assert §7 breakdown and decision separately. Keep Storyboard intact and perturb only the actual HTML sum by 0.11 s to test the timing subscore |
| 15 | Interleave Check, Snapshot and Review corrections | Observe actual edits bounded by 5/3/3 and 11 total. Accept the last successful correction and never reuse stale QA |
| 16 | Vary Node version, pinned CLI, doctor and ffprobe outcomes | Missing prerequisite blocks execution. A Chrome path identified by doctor outside PATH is valid |

**Property 17-20: Post-Verification Validations**
```javascript
// Feature: genai-video, Property 17: Duration Tolerance, Property 19: FPS Tolerance
fc.assert(fc.property(
  fc.double({ min: 0, max: 60 }),    // Measured duration
  fc.double({ min: 15, max: 30 }),   // Expected duration
  fc.double({ min: 20, max: 40 }),   // Measured FPS
  (measuredDuration, expectedDuration, measuredFPS) => {
    const durationValid = validateDuration(measuredDuration, expectedDuration);
    const fpsValid = validateFPS(measuredFPS);

    const shouldPassDuration =
      Math.abs(measuredDuration - expectedDuration) <= 0.5 &&
      measuredDuration >= 15.0 && measuredDuration <= 30.0;

    const shouldPassFPS = Math.abs(measuredFPS - 30.0) <= 1.0;

    return durationValid === shouldPassDuration && fpsValid === shouldPassFPS;
  }
), { numRuns: 100 });

// Feature: genai-video, Property 18: Resolution Exact Match
fc.assert(fc.property(
  fc.integer({ min: 100, max: 4000 }),  // Width
  fc.integer({ min: 100, max: 4000 }),  // Height
  (width, height) => {
    const valid = validateResolution(width, height);
    return valid === (width === 1920 && height === 1080);
  }
), { numRuns: 100 });

// Feature: genai-video, Property 20: File Size Range
fc.assert(fc.property(
  fc.integer({ min: 0, max: 100_000_000 }),  // File size in bytes
  (fileSize) => {
    const valid = validateFileSize(fileSize);
    return valid === (fileSize > 100_000 && fileSize < 50_000_000);
  }
), { numRuns: 100 });
```

---

#### Custom Generators for Property Tests

```javascript
// Generate arbitrary valid storyboard
function arbitraryStoryboard() {
  return fc.record({
    sceneCount: fc.integer({ min: 3, max: 10 }),
    targetDuration: fc.integer({ min: 15, max: 30 })
  }).map(({ sceneCount, targetDuration }) => {
    const entries = [];
    let currentTime = 0;
    const durationPerScene = Math.floor(targetDuration / sceneCount);

    for (let i = 0; i < sceneCount; i++) {
      const duration = durationPerScene + Number(i < targetDuration % sceneCount);
      entries.push({
        sceneIndex: i + 1,
        startTime: currentTime,
        endTime: currentTime + duration,
        duration: duration,
        visual: `Scene ${i + 1} visual`,
        textOverlay: `Text ${i + 1}`
      });
      currentTime += duration;
    }

    return { entries, totalDuration: currentTime };
  });
}
```

---

## Implementation Approach

### Phase 1: Core Pipeline (MVP)

**Goal:** Implement basic prompt → MP4 flow without edit loop.

**Components:**
1. Pipeline controller with stage sequencing
2. Script generator with prompt validation
3. Storyboard builder with timing calculation
4. Source generator with basic scene templates
5. GiveMotion CLI integration (check, snapshot, render)
6. Post-verification with FFprobe

**Success Criteria:**
- A test fixture with pre-approved inputs produces a verified MP4. User delivery stays disabled until all gates are implemented.
- No edit loop (manual fixes only)

### Phase 2: Quality Checks

**Goal:** Add check/snapshot/review stages with bounded iteration.

**Components:**
1. Check validator with warning parsing
2. Snapshot verifier with per-scene coverage
3. Review QA with scoring rubric
4. Edit loop framework (stage tracking, iteration limits)

**Success Criteria:**
- Check warnings contribute to scoring and do not trigger a Check correction
- Review score calculated correctly
- Max iterations enforced (5/3/3)

### Phase 3: Self-Healing Edit Loop

**Goal:** Implement automated defect fixes.

**Components:**
1. Defect classification (overflow, contrast, timing, frames)
2. Fix generation strategies per defect type
3. Targeted HTML modification (not full regeneration)
4. Edit log persistence

**Success Criteria:**
- Pipeline recovers from common defects (overflow, low contrast)
- Edit loop exits successfully within iteration limits
- Unresolved defects reported with context

### Phase 4: Robustness & Polish

**Goal:** Handle edge cases, improve error messages, optimize render time.

**Components:**
1. Dependency check at startup
2. Better error messages with actionable guidance
3. Profile render time using the pinned GiveMotion CLI
4. Progress reporting during long operations

**Success Criteria:**
- Clear error messages for all failure modes
- Render time under 60s for 24s video (measured on reference hardware)
- Pipeline recovers from 80% of common defects automatically

---

## Performance Considerations

### Render Time

**Target:** < 60 seconds for 24s video (based on PoC: 41.9s)

**Factors:**
- GiveMotion render overhead (Chrome launch and frame capture)
- FFmpeg encoding time
- Number of animated elements per scene

**Optimization Strategies:**
- Measure repeated renders separately from cold starts
- Use FFmpeg preset=fast for faster encoding (acceptable quality loss)
- Limit animation complexity in generated scenes (fewer elements)

### Edit Loop Efficiency

**Target:** < 3 total iterations on average

**Factors:**
- Quality of initial generated HTML
- Precision of defect classification
- Effectiveness of fix strategies

**Optimization Strategies:**
- Generate higher-quality initial HTML (better templates)
- Prioritize high-impact fixes (overflow > subtle contrast)
- Learn from past defects (if implementing feedback mechanism in future)

### Memory Usage

**Constraints:**
- Headless Chrome may use 500 MB - 1 GB RAM during render
- FFmpeg encoding may use 200-500 MB RAM
- Pipeline state/artifacts negligible (< 10 MB)

**Strategies:**
- Check that CLI child processes terminate after render
- Stream FFmpeg output rather than buffering
- Clean up snapshot frames after post-verify (optional)

---

## Security Considerations

### Local Execution Model

**Threat Model:**
- Pipeline runs locally on user's machine
- No network communication (except npm package downloads)
- No data leaves local filesystem
- User controls all inputs (prompt, output directory)

**Risks:**
- Malicious prompt could attempt script injection in HTML
- Generated HTML could include external resources (privacy leak)

**Mitigations:**
- Sanitize prompt text before embedding in HTML (escape `<`, `>`, `"`, `'`)
- Validate generated HTML contains no external `<script src>` or `<link href>` tags
- Keep composition resources local and isolate generated HTML from credentials

### Dependency Trust

**Dependencies:**
- GiveMotion (MIT license, npm package)
- FFmpeg (GPL/LGPL, system binary)
- Chrome detected by GiveMotion and ffprobe from FFmpeg

**Mitigations:**
- Pin GiveMotion version in package.json
- Verify FFmpeg checksum on first install (if distributing)
- Use npm audit to check for known vulnerabilities

### Output Safety

**Risk:** Generated MP4 could be used maliciously (phishing video, deepfake)

**Mitigation:**
- System is a tool; user responsible for content
- Add watermark or metadata indicating AI-generated (future consideration)
- Document intended use cases (marketing, demos, education)

---

## Future Enhancements (Out of Scope for V0.1)

### Audio Support
- Text-to-speech for narration
- Background music from asset library
- Audio mixing in FFmpeg pipeline

### Multi-Agent Collaboration
- Separate agents for script, visuals, animation
- Coordinator agent orchestrates handoffs

### Template Library
- Pre-built scene templates (title card, stat reveal, CTA)
- User-customizable themes (colors, fonts, transitions)

### Incremental Rendering
- Render scenes individually, then concatenate
- Faster iteration during edit loop (only re-render changed scenes)

### Web UI
- Browser-based interface for prompt input + preview
- Real-time preview with mock timeline scrubber

### Advanced QA
- Semantic analysis of generated script (does it make sense?)
- Automated A/B testing of multiple scene variations

---

## Appendix A: GiveMotion API Reference

### HTML Attributes

**On `<html>` element:**
- `data-width` — Output video width in pixels (e.g., 1920)
- `data-height` — Output video height in pixels (e.g., 1080)
- `data-fps` — Frame rate (e.g., 30)
- `data-duration` — Total video duration in seconds (e.g., 24)

**On `<section>` elements:**
- `data-start` — Scene start time in seconds (e.g., 0, 8, 18)
- `data-duration` — Scene duration in seconds (e.g., 8, 10, 6)

### Animation API

**gm.timeline(scope)**
Creates an animation timeline for a given CSS selector scope.

**Methods:**
- `.to(target, props, startTime)` — Animate TO the given properties
- `.from(target, props, startTime)` — Animate FROM the given properties
- `.fromTo(target, fromProps, toProps, startTime)` — Animate from→to

**Properties:**
- `opacity` — 0 to 1
- `x`, `y` — Translate in pixels
- `scale` — Uniform scale (1 = 100%)
- `scaleX`, `scaleY` — Non-uniform scale
- `rotation` — Degrees
- `filter` — CSS filter string (e.g., 'blur(10px)')
- `duration` — Animation duration in seconds
- `ease` — Easing function (e.g., 'power2.out', 'sine.inOut', 'back.out(1.4)')
- `stagger` — Delay between multiple elements
- `repeat` — Number of repeats (-1 = infinite)
- `yoyo` — Reverse on alternate repeats

**Example:**
```javascript
gm.timeline('#s1')
  .to('#title', { opacity: 1, y: 0, duration: 0.6, ease: 'power3.out' }, 0.5)
  .from('#title', { y: 50, opacity: 0 }, 0.5)
  .to('#subtitle', { opacity: 1, duration: 0.4 }, 1.2);
```

### CLI Commands

Run from the output directory with the pinned local package available. The process and JSON contracts are defined in §§5–10.

```bash
npx givemotion doctor
ffprobe -version
npx givemotion check index.html --json
npx givemotion snapshot index.html -o snapshot --json
npx givemotion render index.html -o output.mp4
```

---

## Appendix B: Example Compositions

### Minimal 3-Scene Example

```html
<!doctype html>
<html data-width="1920" data-height="1080" data-fps="30" data-duration="15">
<head>
<meta charset="UTF-8">
<style>
  body { background: #000; color: #fff; font-family: sans-serif; }
  .scene { position: absolute; inset: 0; display: flex; justify-content: center; align-items: center; }
  h1 { font-size: 100px; opacity: 0; }
</style>
</head>
<body>

  <section class="scene" id="s1" data-start="0" data-duration="5">
    <h1 id="title1">Scene One</h1>
  </section>

  <section class="scene" id="s2" data-start="5" data-duration="5">
    <h1 id="title2">Scene Two</h1>
  </section>

  <section class="scene" id="s3" data-start="10" data-duration="5">
    <h1 id="title3">Scene Three</h1>
  </section>

  <script>
    gm.timeline('#s1')
      .to('#title1', { opacity: 1, duration: 1 }, 0.5);

    gm.timeline('#s2')
      .to('#title2', { opacity: 1, duration: 1 }, 0.5);

    gm.timeline('#s3')
      .to('#title3', { opacity: 1, duration: 1 }, 0.5);
  </script>
</body>
</html>
```

### Complex Scene with Multiple Elements (from PoC)

```html
<section class="scene" id="s1" data-start="0" data-duration="8">
  <div id="s1-glow"></div>
  <div id="s1-eyebrow">PoC Brief · genai-video</div>
  <h1 id="s1-title" data-split="words">Video-as-Code</h1>
  <p id="s1-sub">AI Agent · GiveMotion · FFmpeg</p>
  <div id="s1-ticker">Motion Graphics · V0.1 · 2026</div>
</section>

<script>
gm.timeline('#s1')
  // Ambient glow drifts continuously
  .to('#s1-glow', { opacity: 0.4, scale: 1.15, duration: 2.0, ease: 'sine.out' }, 0)
  .to('#s1-glow', { x: 220, y: -140, duration: 8.0, ease: 'sine.inOut' }, 0)

  // Eyebrow fades in
  .to('#s1-eyebrow', { opacity: 1, y: 0, duration: 0.6, ease: 'power2.out' }, 0.3)
  .from('#s1-eyebrow', { y: 28 }, 0.3)

  // Title words stagger in
  .to('#s1-title .gm-word', {
    opacity: 1, y: 0, filter: 'blur(0px)', duration: 0.65,
    ease: 'power3.out', stagger: 0.12
  }, 0.75)
  .from('#s1-title .gm-word', { y: 70, filter: 'blur(14px)', opacity: 0 }, 0.75)

  // Subtitle follows
  .to('#s1-sub', { opacity: 1, y: 0, duration: 0.7, ease: 'power2.out' }, 1.5)
  .from('#s1-sub', { y: 36 }, 1.5)

  // Ambient breathing animation on title
  .to('#s1-title', { scale: 1.025, duration: 3.5, ease: 'sine.inOut', yoyo: true, repeat: 1 }, 2.0)

  // Ticker fades in late
  .to('#s1-ticker', { opacity: 1, duration: 0.8, ease: 'power2.out' }, 2.8);
</script>
```

---

## Appendix C: Glossary Quick Reference

| Term | Definition |
|------|------------|
| **Agent** | AI Coding Agent (Kiro) executing the pipeline |
| **Composition** | Single HTML file containing all scenes + animations |
| **Edit Loop** | Bounded iteration cycle to fix defects (max 11 total) |
| **GiveMotion** | HTML+CSS+JS → MP4 engine (MIT license) |
| **Pipeline** | 9-stage flow from prompt to MP4 |
| **Review Score** | 0-100 quality metric (≥75 to proceed to render) |
| **Scene** | `<section>` with data-start/duration + animated elements |
| **Snapshot** | sheet.png and timestamped PNGs paired with exact times |
| **Storyboard** | Detailed scene list with precise timing |

---

## Appendix D: Decision Log

| Decision | Rationale | Date |
|----------|-----------|------|
| Choose GiveMotion over HyperFrames | 2.3× faster render, simpler API, denser snapshots | 2026-01-20 |
| Single HTML file composition | Simplifies generation, matches PoC structure | 2026-01-20 |
| No automatic render retry | Render errors are usually fatal (missing deps), edit loop doesn't apply | 2026-01-20 |
| Bounded edit loop (11 max) | Prevents infinite loops, forces escalation to user | 2026-01-20 |
| Review score threshold 75 | Balances quality vs iteration overhead | 2026-01-20 |
| No audio in V0.1 | Reduces complexity, focuses on visual pipeline | 2026-01-20 |
| FFprobe for post-verify | Deterministic, works offline, standard tool | 2026-01-20 |
| ketchup-video skill reference | Proven pattern for agent frame verification | 2026-01-20 |
