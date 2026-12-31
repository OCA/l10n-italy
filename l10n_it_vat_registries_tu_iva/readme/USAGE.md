**English**

Install the module and print the VAT registry as usual from the *Taxes* menu
of the invoicing reports: the *Tax description* column and the totals cite the
law reference of the tax when the tax has one.

The reference is resolved by `l10n_it_edi_tu_iva` on the date of the document
for each row, or on the last day of the period for the totals. Up to 2026, a
tax updated by `l10n_it_edi_tu_iva`, or with *Law Reference until 2026* filled,
prints that field (only the tax name if it is empty). Any other tax uses its
current *Law Reference*. From 2027 it is the law reference set on the tax.

`l10n_it_edi_tu_iva` does not update the taxes with `N2.1`, `N2.2`, `N3.6`,
`N6.5`, `N6.6`, `N6.8` or `N7`, nor the taxes created after its installation
(unless the chart of accounts is loaded again). For these taxes, first copy the
wording used up to 2026 into *Law Reference until 2026*, then set the Testo
Unico IVA reference in *Law Reference*.

**Italiano**

Installare il modulo e stampare il registro IVA come al solito dal menu
*Imposte* delle stampe di fatturazione: la colonna *Tax description* e i
totali citano il riferimento normativo dell'imposta quando l'imposta ne ha uno.

Il riferimento viene risolto da `l10n_it_edi_tu_iva` alla data del documento
per ogni riga, oppure all'ultimo giorno del periodo per i totali. Fino al 2026,
un'imposta aggiornata da `l10n_it_edi_tu_iva`, o con il campo *Law Reference
until 2026* compilato, stampa quel campo (solo il nome dell'imposta se è
vuoto). Ogni altra imposta usa il proprio *Law Reference* corrente. Dal 2027 è
il riferimento normativo impostato sull'imposta.

`l10n_it_edi_tu_iva` non aggiorna le imposte con `N2.1`, `N2.2`, `N3.6`,
`N6.5`, `N6.6`, `N6.8` o `N7`, né le imposte create dopo la sua installazione
(a meno che il piano dei conti non venga ricaricato). Per queste imposte,
copiare prima la dicitura usata fino al 2026 nel campo *Law Reference until
2026*, poi impostare il riferimento del Testo Unico IVA nel campo *Law
Reference*.
