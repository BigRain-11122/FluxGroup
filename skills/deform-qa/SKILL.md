---
name: deform-qa
description: Character deformation quality gate
license: MIT
---

# Deform QA

## Checks
1. Joint bend: no volume collapse at elbows/knees; check at 0/45/90 degrees.
2. Shoulder/hip: no pinching when arm/leg raises.
3. Face: blink and jaw open - no self-intersection.
4. Weight bleed: moving one joint does not move unrelated parts.
5. Extreme poses: check clothing poke-through.

## Method
Set key poses, render silhouette at each, compare against expected anatomy.
Flag earliest pose where defect appears; fix weights or add corrective shapes.

## Deliverable
Pose grid with pass/fail per joint + corrective shape list.
