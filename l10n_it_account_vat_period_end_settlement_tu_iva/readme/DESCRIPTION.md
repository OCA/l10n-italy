**English**

From 1 January 2027 the VAT provisions of the D.P.R. 633/1972 and of the other
decrees replaced by the Testo Unico IVA (D.Lgs. 19 January 2026, n. 10) change,
together with the law reference of the taxes (see `l10n_it_edi_tu_iva`).

The VAT period end settlement report prints the name of the tax in the
*Description* column of the sale and purchase sections. Install this module to
print the law reference of the tax instead, as of the last day of the period:
the settlement of December 2026 cites the D.P.R. 633/1972 even when it is issued
in 2027, and the settlements from 2027 cite the Testo Unico IVA.

A tax without a law reference (e.g. the ordinary 22% rate) keeps its name, so
the report still tells which tax the amounts belong to; the same applies to a
period up to 2026 for a tax updated by `l10n_it_edi_tu_iva` whose previous
reference is empty. The module changes only the printed wording: amounts, taxes
and the electronic invoice are not touched.

`l10n_it_edi_tu_iva` does not update the taxes with `N2.1`, `N2.2`, `N3.6`,
`N6.5`, `N6.6`, `N6.8` or `N7`, nor the taxes created after its installation
(unless the chart of accounts is loaded again). For these taxes, first copy the
wording used up to 2026 into *Law Reference until 2026*, then set the Testo
Unico IVA reference in *Law Reference*.

**Italiano**

Dal 1° gennaio 2027 cambiano le disposizioni IVA del D.P.R. 633/1972 e degli
altri decreti sostituiti dal Testo Unico IVA (D.Lgs. 19 gennaio 2026, n. 10),
insieme al riferimento normativo delle imposte (vedere `l10n_it_edi_tu_iva`).

La stampa della liquidazione IVA periodica riporta il nome dell'imposta nella
colonna *Description* delle sezioni vendite e acquisti. Installare questo modulo
per stampare al suo posto il riferimento normativo dell'imposta, alla data
dell'ultimo giorno del periodo: la liquidazione di dicembre 2026 cita il D.P.R.
633/1972 anche se viene emessa nel 2027, e le liquidazioni dal 2027 citano il
Testo Unico IVA.

Un'imposta senza riferimento normativo (ad es. l'aliquota ordinaria del 22%)
mantiene il proprio nome, quindi la stampa continua a indicare a quale imposta
si riferiscono gli importi; lo stesso vale, per un periodo fino al 2026, per
un'imposta aggiornata da `l10n_it_edi_tu_iva` con riferimento precedente vuoto.
Il modulo cambia solo la dicitura stampata: importi, imposte e fattura
elettronica non vengono toccati.

`l10n_it_edi_tu_iva` non aggiorna le imposte con `N2.1`, `N2.2`, `N3.6`,
`N6.5`, `N6.6`, `N6.8` o `N7`, né le imposte create dopo la sua installazione
(a meno che il piano dei conti non venga ricaricato). Per queste imposte,
copiare prima la dicitura usata fino al 2026 nel campo *Law Reference until
2026*, poi impostare il riferimento del Testo Unico IVA nel campo *Law
Reference*.
