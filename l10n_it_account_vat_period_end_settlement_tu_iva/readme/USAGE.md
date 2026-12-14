**English**

Install the module and print the VAT settlement (*Print Vat Period End
Settlement*) as usual: the *Description* column of the sale and purchase
sections cites the law reference of the tax when the tax has one.

The reference is resolved by `l10n_it_edi_tu_iva` for the last day of the
period. Up to 2026 it is the previous reference stored on the tax; for a tax
moved by the module with an empty previous reference the tax name is kept. From
2027 it is the law reference set on the tax.

`l10n_it_edi_tu_iva` does not update the taxes with `N2.1`, `N2.2`, `N3.6`,
`N6.5`, `N6.6`, `N6.8` or `N7`, nor the taxes created after its installation
(unless the chart of accounts is loaded again). For these taxes, first copy the
wording used up to 2026 into *Law Reference until 2026*, then set the Testo
Unico IVA reference in *Law Reference*.

**Italiano**

Installare il modulo e stampare la liquidazione IVA (*Print Vat Period End
Settlement*) come al solito: la colonna *Description* delle sezioni vendite e
acquisti cita il riferimento normativo dell'imposta quando l'imposta ne ha uno.

Il riferimento viene risolto da `l10n_it_edi_tu_iva` alla data dell'ultimo
giorno del periodo. Fino al 2026 è il riferimento precedente conservato
sull'imposta; per un'imposta spostata dal modulo con riferimento precedente
vuoto viene mantenuto il nome dell'imposta. Dal 2027 è il riferimento normativo
impostato sull'imposta.

`l10n_it_edi_tu_iva` non aggiorna le imposte con `N2.1`, `N2.2`, `N3.6`,
`N6.5`, `N6.6`, `N6.8` o `N7`, né le imposte create dopo la sua installazione
(a meno che il piano dei conti non venga ricaricato). Per queste imposte,
copiare prima la dicitura usata fino al 2026 nel campo *Law Reference until
2026*, poi impostare il riferimento del Testo Unico IVA nel campo *Law
Reference*.
