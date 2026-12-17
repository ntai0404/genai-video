# PoC Results: GiveMotion vs HyperFrames

## Winner: GiveMotion

### Key Metrics
| Metric | GiveMotion | HyperFrames |
|--------|------------|-------------|
| Render time | 41.9s | 94.8s (2.3× slower) |
| File size | 1.93 MB | 2.52 MB |
| Check errors | 0 errors, 5 warnings | 0 errors, 4 warnings (after fixes) |
| Snapshot frames | 13 keymoments | 5 keyframes |
| Format complexity | Simple (gm.timeline) | Complex (data-composition-id, track-index) |

### Decision
Chọn **GiveMotion** vì:
1. Render nhanh hơn 2.3× → iteration loop tốt hơn
2. Snapshot denser (13 vs 5) → agent visual check tốt hơn
3. Format đơn giản → ít lỗi code generation
4. Review workflow native (npx givemotion review)
5. MIT license

### Implementation Changes
- Remove all HyperFrames references from requirements.md
- Use only: npx givemotion check/snapshot/review/render
- Simplify composition format: data-width/height on <html>, gm.timeline(scope)
