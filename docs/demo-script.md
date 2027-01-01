# Demo script, about three minutes

Start with `docker compose up --build` and open http://127.0.0.1:8000.

1. **The problem (20 s).** One press, one question: how tight are the cylinder head bolts? The answer
   depends on which press and which day.
2. **Ask (60 s).** Model VH-200, serial 1000, the head bolt question. It shows 52 Nm with the source.
   Press "Show on page": the value is marked on the PDF. Open "Why other values were not used".
3. **Time (40 s).** Move the date slider to the left. The value becomes 45 Nm, and the list below
   names the document that changed it.
4. **Honesty (30 s).** Open Findings, filter to conflicts: two sources, no rule, no value. Confirm one
   and undo it.
5. **Impact (20 s).** Timeline, VH-200, "What did this document change?" on a bulletin.
6. **Numbers (10 s).** Pipeline: no language model, no tokens. Say where the filtered RAG did better:
   more correct values on the held-out machine of the hard suite.

Close with the limits: synthetic documents, a few known wordings.
