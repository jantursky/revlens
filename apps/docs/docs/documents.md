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
  kept as a note, and the document counts as possibly applying. The same goes for any other line in
  the header.
- The `Supersedes` line is optional.

## Values

Clauses start with a numbered heading in a larger font (`5.1 Tightening torques`). Values come from
table rows and from sentences, with a unit: Nm, lbf·ft, bar, psi, MPa, kPa or hours.

A value is a plain number, with `.` for decimals and `,` for thousands. A range (`50–60 Nm`), a
tolerance (`52 ± 5 Nm`), a fraction or a decimal comma is not read, and neither is a table row with
values in more than one column. The item is then `undetermined`.

Values in the same unit must be equal. Between units, such as Nm and lbf·ft, a difference of up to
1% counts as rounding.

## Overriding one clause

A bulletin that replaces a value of the manual says so with
`supersedes clause 5.1 of MM-VH200-A` or `replaces clause 5.1 of MM-VH200-A`. This replaces the
named revision only. If a newer revision states another value, the answer is `conflict`. Add
`, all revisions` or ` in every revision` after the family name (`of MM-VH200`) to cover them all.

Each numbered section of a bulletin keeps its own reference. A section that mentions a clause,
section or paragraph number in any other wording, names several, or negates the phrase, makes the
items of those clauses `undetermined`. So does a withdrawal that names a clause, and a value for an
item that cannot be matched to one in the clause. A bulletin that overrides or withdraws a value
without naming a number is not detected.

Put PDFs directly in the folder. A PDF in a subfolder stops the indexing with an error.
