**English**

From 1 January 2027 the VAT provisions of the D.P.R. 633/1972, the D.L. 331/1993
and the D.L. 41/1995 are replaced by the Testo Unico IVA (D.Lgs. 19 January
2026, n. 10), so the normative reference of the electronic invoice changes
too.

This module moves the law reference of the Italian taxes to the Testo Unico IVA
(`RiferimentoNormativo` of the electronic invoice): the article is chosen by
exoneration code (`N1`, `N3.1`-`N3.5`, `N4`, `N5`, `N6.1`-`N6.4`, `N6.7`,
`N6.9`), and the reference used until 2026 is kept in a field of the tax, so
the documents dated up to 31/12/2026 keep citing the previous decree. The codes
covering more than one article (`N3.2`, `N3.4`, `N4`, `N5`) cite all the
articles of the code, because the operation determines the article among them.

`N2.1`, `N2.2`, `N3.6` and `N7` are left to the user: their Testo Unico IVA
article depends on the operation, so it cannot be chosen from the code. The
codes `N6.5`, `N6.6` and `N6.8` are still in the 1.10 specifications, so their
article has to be set on the tax too.

The tax data is updated once, when the module is installed and when the Italian
chart of accounts is loaded: the reference is not computed when the e-invoice is
generated, and from 2027 the law reference of the tax is the one written in the
electronic invoice. Once 2026 is closed the module is no longer needed for the
tax references of the documents from 2027, because the tax data is already the
standard one; keep it installed while documents dated up to 2026 can still be
generated, as their e-invoice cites the previous decree, and for the notes of
the fiscal positions, whose citations are rewritten when the PDF is printed.

The wording follows the date of the document, not the tax alone and not the
operation the document refers to: a document dated 2027 for a 2026 operation
cites the Testo Unico IVA, a credit note dated 2027 for a 2026 invoice included,
while a document dated 31/12/2026 keeps the previous decree.

The module does not change the aliquots, the `Natura` codes, the VAT reports or
the existing amounts: it rewrites the law reference of the taxes and keeps the
previous wording in the *Law Reference until 2026* field, unless that field
already holds one. Nothing has to be migrated and no tax has to be duplicated.

**Italiano**

Dal 1° gennaio 2027 le disposizioni IVA del D.P.R. 633/1972, del D.L. 331/1993 e
del D.L. 41/1995 sono sostituite dal Testo Unico IVA (D.Lgs. 19 gennaio 2026,
n. 10): cambia quindi anche il riferimento normativo riportato in fattura.

Questo modulo sposta il riferimento normativo delle imposte italiane sul Testo
Unico IVA (elemento `RiferimentoNormativo` della fattura elettronica):
l'articolo viene scelto in base al codice di esenzione (`N1`, `N3.1`-`N3.5`,
`N4`, `N5`, `N6.1`-`N6.4`, `N6.7`, `N6.9`) e il riferimento usato fino al 2026
viene conservato in un campo dell'imposta, così i documenti datati fino al
31/12/2026 continuano a citare il decreto precedente. I codici che coprono più
articoli (`N3.2`, `N3.4`, `N4`, `N5`) citano tutti gli articoli del codice,
perché è l'operazione a determinare l'articolo applicabile.

`N2.1`, `N2.2`, `N3.6` e `N7` sono lasciate all'utente: il loro articolo del
Testo Unico IVA dipende dall'operazione, quindi non può essere scelto dal
codice. I codici `N6.5`, `N6.6` e `N6.8` sono ancora nelle specifiche 1.10,
quindi anche il loro articolo va impostato sull'imposta.

I dati delle imposte vengono aggiornati una sola volta, all'installazione del
modulo e al caricamento del piano dei conti italiano: il riferimento non viene
calcolato al momento della generazione della fattura elettronica e dal 2027 il
riferimento normativo dell'imposta è quello scritto nel documento. Chiuso il
2026, il modulo non serve più per i riferimenti delle imposte dei documenti dal
2027, perché i dati delle imposte sono già quelli standard; va mantenuto
installato finché si possono rigenerare documenti datati fino al 2026, che
nell'XML citano il decreto precedente, e per le note delle posizioni fiscali, le
cui citazioni vengono riscritte al momento della stampa del PDF.

La dicitura segue la data del documento, non la sola imposta e non l'operazione
cui il documento si riferisce: un documento datato 2027 per un'operazione del
2026 cita il Testo Unico IVA, compresa una nota di credito datata 2027 per una
fattura del 2026, mentre un documento datato 31/12/2026 conserva il decreto
precedente.

Il modulo non modifica le aliquote, i codici `Natura`, le liquidazioni IVA o gli
importi esistenti: riscrive il riferimento normativo delle imposte e conserva
la dicitura precedente nel campo *Law Reference until 2026*, a meno che il campo
contenga già una dicitura. Non serve alcuna migrazione e non serve duplicare le
imposte.
