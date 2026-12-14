**English**

From 1 January 2027 the VAT provisions of the D.P.R. 633/1972 and of the other
decrees replaced by the Testo Unico IVA (D.Lgs. 19 January 2026, n. 10) change,
together with the law reference of the taxes (see `l10n_it_edi_tu_iva`).

The VAT registry prints the name of the tax in the *Tax description* column and
in the *Description* column of the totals. Install this module to print the law
reference of the tax instead:

- each row is a document, and cites the reference of that document, so a
  registry cannot mix two wordings in the same row: a document dated 2026 cites
  the D.P.R. 633/1972 even when it is registered in 2027, and a credit note
  created by reversing a document cites the reference of the document it
  corrects;
- the totals aggregate the documents of the whole printed period and cite the
  reference of the last day of the period;
- the purchase registry follows the same rule on the received documents, even
  if the reference is not required in their electronic invoice;
- a tax without a law reference (e.g. the ordinary 22% rate) keeps its name, so
  the registry still tells which tax the amounts belong to.

The rows of the PDF and of the XLSX registry are updated, and so are the
totals of the PDF one. The module changes only the printed wording: amounts,
taxes and the electronic invoice are not touched.

**Italiano**

Dal 1° gennaio 2027 cambiano le disposizioni IVA del D.P.R. 633/1972 e degli
altri decreti sostituiti dal Testo Unico IVA (D.Lgs. 19 gennaio 2026, n. 10),
insieme al riferimento normativo delle imposte (vedere `l10n_it_edi_tu_iva`).

Il registro IVA stampa il nome dell'imposta nella colonna *Tax description* e
nella colonna *Description* dei totali. Installare questo modulo per stampare
al suo posto il riferimento normativo dell'imposta:

- ogni riga è un documento e cita il riferimento di quel documento, quindi un
  registro non può mescolare due diciture nella stessa riga: un documento
  datato 2026 cita il D.P.R. 633/1972 anche se viene registrato nel 2027, e una
  nota di credito creata per storno cita il riferimento del documento che
  rettifica;
- i totali aggregano i documenti dell'intero periodo stampato e citano il
  riferimento dell'ultimo giorno del periodo;
- il registro acquisti segue la stessa regola sui documenti ricevuti, anche se
  il riferimento non è richiesto nella loro fattura elettronica;
- un'imposta senza riferimento normativo (ad es. l'aliquota ordinaria del 22%)
  mantiene il proprio nome, quindi il registro continua a indicare a quale
  imposta si riferiscono gli importi.

Vengono aggiornate le righe del registro PDF e di quello XLSX, e i totali di
quello PDF. Il modulo cambia solo la dicitura stampata: importi, imposte e
fattura elettronica non vengono toccati.
