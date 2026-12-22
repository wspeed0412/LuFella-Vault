---
name: Prompt Template Builder
description: Turns editable character variables into a complete image-generation prompt without changing the art direction.
---

# Prompt Template Builder

## Purpose
Assemble a complete image prompt from a small set of editable character variables.

## Editable variables
- `{ANIMAL}`
- `{NAME}`
- `{THEME}`
- `{MAIN_COLORS}`
- `{EYE_COLOR}`
- `{SIGNATURE_FEATURES}`
- `{ACCESSORIES}`
- `{PERSONALITY}`
- `{POSES}`
- `{BACKGROUND}`

## Assembly order
1. State the deliverable: multi-angle character reference sheet.
2. State the animal and concept.
3. Describe the silhouette and signature features.
4. Specify the studded pixel-art style in concrete visual terms.
5. Specify the reference-sheet layout.
6. Add consistency and readability constraints.
7. Add exclusions such as no photorealism, no extra characters, and no clutter.

## Editing rule
When the user asks for a new animal, change only the animal-specific variables and anatomy notes. Preserve the established studded pixel-art style and sheet layout unless the user explicitly requests a style change.

## Prompt quality
Use specific visual language. Avoid vague instructions like "make it cool" without defining silhouette, materials, palette, and pose.
