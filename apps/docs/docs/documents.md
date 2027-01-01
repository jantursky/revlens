---
title: What the documents must contain
description: The header, serial range and supersession wording Revlens reads from a PDF manual or bulletin. Other wording is not guessed.
sidebar:
  order: 3
---

Revlens reads text PDFs in English. Scanned pages are not supported. Each file is named after its
document id (`SB-VH200-01.pdf`), which is how citations are checked.

## Header

The header comes before the first numbered heading. Its title names a manual with the word "manual";
every other document counts as a bulletin.

```txt
Maintenance manual for the Veltrun VH-200 hydraulic press
Document MM-VH200-B, revision B
Issued 2025-08-01. Effective from: 2025-08-01
Applies to model VH-200, all serial numbers
Supersedes: MM-VH200-A
```

- The effective date may be `not stated`. Answers that depend on it are then `undetermined`.
- Serial numbers are read as `all serial numbers`, `serial numbers 4000 and higher`,
  `serial numbers up to and including 3999` or `serial numbers 4000 to 4999`. Any other wording is
  kept as a note, and the document counts as possibly applying.
- The `Supersedes` line is optional.

## Values

Clauses start with a numbered heading in a larger font (`5.1 Tightening torques`). Values come from
table rows and from sentences, with a unit: Nm, lbf·ft, bar, psi, MPa, kPa or hours.

## Overriding one clause

A bulletin that replaces a value of the manual says so with
`supersedes clause 5.1 of MM-VH200-A` or `replaces clause 5.1 of MM-VH200-A`.

A bulletin that mentions a clause, section or paragraph number in any other wording makes a differing
value `undetermined`. A bulletin that overrides a value without naming a number is not detected, and
Revlens treats it as a second source, or misses the link when it also renames the item.
