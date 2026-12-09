**English**

From 1 January 2027 the VAT provisions of the D.P.R. 633/1972, the D.L. 331/1993
and the D.L. 41/1995 are replaced by the Testo Unico IVA (D.Lgs. 19 January
2026, n. 10), so the normative reference printed on the invoices changes too.

This module moves the law reference of the Italian taxes to the Testo Unico IVA
(`RiferimentoNormativo` of the electronic invoice): the article is chosen by
exoneration kind (`N1`, `N3.x`, `N4`, `N5`, `N6.1`-`N6.4`, `N6.7`, `N6.9`), and
the reference used until 2026 is kept in a field of the tax, so the documents
dated up to 31/12/2026 keep citing the previous decree.

`N2.1`, `N2.2` and `N7` are left to the user: their Testo Unico IVA article
depends on the operation, so it cannot be chosen from the code.

The tax data is updated once, when the module is installed: the law reference of
the tax becomes the Testo Unico IVA one and the previous wording is kept in the
*Law reference until 2026* field. When the electronic invoice is exported,
`l10n_it_fatturapa_out` writes the reference of the document date in
`RiferimentoNormativo`: a document dated up to 31/12/2026 cites the kept
wording, a document dated from 2027 cites the law reference of the tax.

The Italian localization of this version does not ship law references on the
taxes: the references updated by the module are the ones present in the
database, entered by the user or by the install hook of another module (e.g.
`l10n_it_fatturapa_out_oss`). A tax created or imported after the installation
is not updated automatically.

The module extends the OCA electronic invoicing (`l10n_it_fatturapa_out`). It
does not depend on the e-invoicing of the Odoo core, which the OCA
`l10n_it_fatturapa` modules exclude.

Once 2026 is closed the module is no longer needed for the tax references of the
documents from 2027, because the tax data is already the standard one; keep it
installed while documents dated up to 2026 can still be regenerated or
reprinted, and for the notes of the fiscal positions, which are translated when
the PDF is printed.

The wording follows the document date and not the tax alone, because in the
first days of 2027 invoices dated 31/12/2026 can still be issued and received,
and a credit note issued in 2027 for a 2026 invoice must cite the previous
decree.

The module does not change the aliquots, the `Natura` codes, the VAT reports or
the existing amounts: it rewrites the law reference of the taxes and keeps the
previous wording in the *Law reference until 2026* field. Nothing has to be
migrated and no tax has to be duplicated.

**Italiano**

Dal 1° gennaio 2027 le disposizioni IVA del D.P.R. 633/1972, del D.L. 331/1993 e
del D.L. 41/1995 sono sostituite dal Testo Unico IVA (D.Lgs. 19 gennaio 2026,
n. 10): cambia quindi anche il riferimento normativo riportato in fattura.

Questo modulo sposta il riferimento normativo delle imposte italiane sul Testo
Unico IVA (elemento `RiferimentoNormativo` della fattura elettronica):
l'articolo viene scelto in base alla natura dell'esenzione (`N1`, `N3.x`,
`N4`, `N5`, `N6.1`-`N6.4`, `N6.7`, `N6.9`) e il riferimento usato fino al 2026
viene conservato in un campo dell'imposta, così i documenti datati fino al
31/12/2026 continuano a citare il decreto precedente.

`N2.1`, `N2.2` e `N7` sono lasciate all'utente: il loro articolo del Testo
Unico IVA dipende dall'operazione, quindi non può essere scelto dal codice.

I dati delle imposte vengono aggiornati una sola volta, all'installazione del
modulo: il riferimento normativo dell'imposta diventa quello del Testo Unico IVA
e la dicitura precedente viene conservata nel campo *Law reference until 2026*.
All'esportazione della fattura elettronica, `l10n_it_fatturapa_out` scrive in
`RiferimentoNormativo` il riferimento della data del documento: un documento
datato fino al 31/12/2026 cita la dicitura conservata, un documento datato dal
2027 cita il riferimento normativo dell'imposta.

La localizzazione italiana di questa versione non fornisce riferimenti normativi
sulle imposte: i riferimenti aggiornati dal modulo sono quelli presenti nella
base dati, inseriti dall'utente oppure dall'hook di installazione di un altro
modulo (ad es. `l10n_it_fatturapa_out_oss`). Un'imposta creata o importata dopo
l'installazione non viene aggiornata automaticamente.

Il modulo estende la fatturazione elettronica OCA (`l10n_it_fatturapa_out`). Non
dipende dalla fatturazione elettronica del core Odoo, che i moduli OCA
`l10n_it_fatturapa` escludono.

Chiuso il 2026, il modulo non serve più per i riferimenti delle imposte dei
documenti dal 2027, perché i dati delle imposte sono già quelli standard; va
mantenuto installato finché si possono rigenerare o ristampare documenti datati
fino al 2026, e per le note delle posizioni fiscali, che vengono tradotte al
momento della stampa del PDF.

La dicitura segue la data del documento e non la sola imposta, perché nei primi
giorni del 2027 si possono ancora emettere e ricevere fatture datate 31/12/2026
e una nota di credito emessa nel 2027 per una fattura del 2026 deve citare il
decreto precedente.

Il modulo non modifica le aliquote, i codici `Natura`, le liquidazioni IVA o gli
importi esistenti: riscrive il riferimento normativo delle imposte e conserva
la dicitura precedente nel campo *Law reference until 2026*. Non serve alcuna
migrazione e non serve duplicare le imposte.
