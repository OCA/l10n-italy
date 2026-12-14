**English**

From 1 January 2027 the VAT provisions of the D.P.R. 633/1972 and of the other
decrees replaced by the Testo Unico IVA (D.Lgs. 19 January 2026, n. 10) change,
together with the law reference of the taxes (see `l10n_it_edi_tu_iva`).

The VAT registry prints the name of the tax in the *Tax description* column and
in the *Description* column of the totals. Install this module to add the law
reference of the tax: for a zero-rate tax the reference replaces the name,
while a tax with an amount keeps its name and appends the reference, so the
rate stays visible:

- each row is a document, and cites the reference of that document, so a
  registry cannot mix two references in the same row: a document dated 2026
  cites the D.P.R. 633/1972 even when it is registered in 2027; a credit note
  cites the reference of its own date, so a credit note dated 2027 for a 2026
  invoice cites the Testo Unico IVA; a self-invoice cites the reference of its
  accounting date, the date printed in the electronic invoice;
- the totals aggregate the documents of the whole printed period and cite the
  reference of the last day of the period;
- the purchase registry follows the same rule on the received documents, even
  if the reference is not required in their electronic invoice;
- a tax without a law reference (e.g. the ordinary 22% rate) keeps its name, so
  the registry still tells which tax the amounts belong to; up to 2026 a tax
  updated by `l10n_it_edi_tu_iva`, or with *Law Reference until 2026* filled,
  prints that field (only the tax name if it is empty), while any other tax
  uses its current *Law Reference*.

The rows of the PDF and of the XLSX registry are updated, and so are the
totals of the PDF one. The module changes only the printed wording: amounts,
taxes and the electronic invoice are not touched.

`l10n_it_edi_tu_iva` does not update the taxes with `N2.1`, `N2.2`, `N3.6`,
`N6.5`, `N6.6`, `N6.8` or `N7`, nor the taxes created after its installation
(unless the chart of accounts is loaded again). For these taxes, first copy the
wording used up to 2026 into *Law Reference until 2026*, then set the Testo
Unico IVA reference in *Law Reference*.

**Italiano**

Dal 1° gennaio 2027 cambiano le disposizioni IVA del D.P.R. 633/1972 e degli
altri decreti sostituiti dal Testo Unico IVA (D.Lgs. 19 gennaio 2026, n. 10),
insieme al riferimento normativo delle imposte (vedere `l10n_it_edi_tu_iva`).

Il registro IVA stampa il nome dell'imposta nella colonna *Tax description* e
nella colonna *Description* dei totali. Installare questo modulo per aggiungere
il riferimento normativo dell'imposta: per un'imposta allo 0% il riferimento
sostituisce il nome, mentre un'imposta con un'aliquota mantiene il nome e
aggiunge il riferimento, così l'aliquota resta visibile:

- ogni riga è un documento e cita il riferimento di quel documento, quindi un
  registro non può mescolare due riferimenti nella stessa riga: un documento
  datato 2026 cita il D.P.R. 633/1972 anche se viene registrato nel 2027; una
  nota di credito cita il riferimento della propria data, quindi una nota di
  credito datata 2027 per una fattura del 2026 cita il Testo Unico IVA;
  un'autofattura cita il riferimento della propria data contabile, quella
  stampata nella fattura elettronica;
- i totali aggregano i documenti dell'intero periodo stampato e citano il
  riferimento dell'ultimo giorno del periodo;
- il registro acquisti segue la stessa regola sui documenti ricevuti, anche se
  il riferimento non è richiesto nella loro fattura elettronica;
- un'imposta senza riferimento normativo (ad es. l'aliquota ordinaria del 22%)
  mantiene il proprio nome, quindi il registro continua a indicare a quale
  imposta si riferiscono gli importi; fino al 2026 un'imposta aggiornata da
  `l10n_it_edi_tu_iva`, o con il campo *Law Reference until 2026* compilato,
  stampa quel campo (solo il nome dell'imposta se è vuoto), mentre ogni altra
  imposta usa il proprio *Law Reference* corrente.

Vengono aggiornate le righe del registro PDF e di quello XLSX, e i totali di
quello PDF. Il modulo cambia solo la dicitura stampata: importi, imposte e
fattura elettronica non vengono toccati.

`l10n_it_edi_tu_iva` non aggiorna le imposte con `N2.1`, `N2.2`, `N3.6`,
`N6.5`, `N6.6`, `N6.8` o `N7`, né le imposte create dopo la sua installazione
(a meno che il piano dei conti non venga ricaricato). Per queste imposte,
copiare prima la dicitura usata fino al 2026 nel campo *Law Reference until
2026*, poi impostare il riferimento del Testo Unico IVA nel campo *Law
Reference*.
