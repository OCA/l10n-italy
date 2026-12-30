**English**

Install the module: the law reference of every Italian tax citing a decree
replaced by the Testo Unico IVA is updated, and the previous wording is copied
in the *Law Reference until 2026* field of the tax.

The references are defined in `models/account_tax.py`
(`_l10n_it_tu_iva_get_tu_iva_reference`). The same update runs when the Italian
chart of accounts is loaded, so the taxes of a company whose chart is created
after the installation are updated too.

The article is taken from the exoneration code of the tax, so the update does
not depend on how the current wording is written; the sale and purchase taxes
are updated alike. A reference that already cites the Testo Unico IVA
(`D.Lgs. 10/2026`, `D.Lgs. 19 gennaio 2026, n. 10` or `Testo Unico IVA`) is
kept, so the update is idempotent and a reference refined by the user is not
replaced.

The wording used before 2027 is copied in the *Law Reference until 2026* field
once: the law reference of the tax or, when that field is empty, its name when
the name cites a decree replaced by the Testo Unico IVA (a tax created before
the current `l10n_it` check on the 0% taxes, or one whose amount was not zero
when it was created). If neither cites a previous wording, the field stays
empty and the documents dated up to 2026 keep no reference. The copy is not
written again when the field already holds a wording, so one entered by hand
(or imported) is kept, and a tax the module already updated is not processed
again, because from then on its law reference cites the Testo Unico IVA.
Reloading the chart of accounts leaves the taxes whose template did not change
untouched, and a tax whose template changed is created again, with an empty
field.

A reference narrowed to a sub-clause of an article is replaced by the article of
its exoneration code: the sub-clause is what the *Law Reference until 2026*
field keeps, and the new reference can be refined on the tax. The codes
covering more than one article (`N3.2`, `N3.4`, `N4`, `N5`) cite all the
articles of the code, because the operation determines the article among them.

`N2.1`, `N2.2`, `N3.6` and `N7` are not mapped, because the Testo Unico IVA
article depends on the specific operation: the technical specifications v1.10
cite several articles (`N2.1`: art. 2, c. 1, art. 15, artt. 17-20, art. 22;
`N3.6`: for example artt. 51 and 53; `N7`: art. 23 and artt. 149-151) or none
(`N2.2`, "other non-subject cases"). Set the article of each operation in the
law reference of the tax. Copy the wording used before 2027 into the *Law
Reference until 2026* field first, otherwise the documents dated up to 2026 cite
the new article too. The taxes created by the user are configured the same
way: the module never guesses an article for an unmapped code. The codes
`N6.5`, `N6.6` and `N6.8` are still in the 1.10 specifications, so a tax that
uses them has to be checked and given its reference: the module does not decide
whether the operation still applies. Until the article is set, such a tax keeps
citing the D.P.R. 633/1972 on the documents dated 2027. The articles of the
other codes are the general reference of each code: verify the comma or the
letter of the operation on the tax.

The law reference of the tax is written in the electronic invoice as latin-1 and
up to 100 characters: `l10n_it_edi` replaces the other characters with `?` and
truncates the text, so keep the references short and use latin-1 characters
only.

To move the date from which the new references apply, override
`_l10n_it_tu_iva_start_date`; to update other wordings, extend
`_l10n_it_tu_iva_get_tu_iva_reference`.

The reference is not added to the printed invoice: the standard report prints no
law reference for the Italian taxes, and the document that cites it is the
electronic invoice. `_l10n_it_tu_iva_reference_date` returns the date the wording
of a document follows (of the document itself, so a credit note dated 2027 for a
2026 invoice cites the Testo Unico IVA), for the modules that print the tax in a
legal report.

The reference to cite on a document is returned by
`_l10n_it_tu_iva_law_reference`, called on the tax with the date of the document
and on the document with the tax: the modules that print the tax in a legal
report use it instead of the name of the tax.

The citations of the notes of the Italian fiscal positions are translated too
(`models/account_move.py`), when the PDF is printed: a note edited by the user,
or translated into a language whose wording this module does not ship, is
printed as it is. The notes are translated data shipped by `l10n_it`, so they
are not updated in the database and this part of the module is still needed
after 2026.

**Italiano**

Installare il modulo: il riferimento normativo di ogni imposta italiana che cita
un decreto sostituito dal Testo Unico IVA viene aggiornato e la dicitura
precedente viene copiata nel campo *Law Reference until 2026* dell'imposta.

I riferimenti sono definiti in `models/account_tax.py`
(`_l10n_it_tu_iva_get_tu_iva_reference`). Lo stesso aggiornamento viene eseguito
al caricamento del piano dei conti italiano, quindi vengono aggiornate anche le
imposte di un'azienda il cui piano dei conti viene creato dopo l'installazione.

L'articolo viene ricavato dal codice di esonero dell'imposta, quindi
l'aggiornamento non dipende da come è scritta la dicitura corrente; le imposte di
vendita e di acquisto vengono aggiornate allo stesso modo. Un riferimento che
cita già il Testo Unico IVA (`D.Lgs. 10/2026`, `D.Lgs. 19 gennaio 2026, n. 10` o
`Testo Unico IVA`) viene mantenuto, quindi l'aggiornamento è idempotente e un
riferimento precisato dall'utente non viene sostituito.

La dicitura usata fino al 2026 viene copiata una volta sola nel campo *Law
Reference until 2026*: è il riferimento normativo dell'imposta o, quando quel
campo è vuoto, il suo nome se cita un decreto sostituito dal Testo Unico IVA
(un'imposta creata prima dell'attuale controllo di `l10n_it` sulle imposte allo
0%, o quando l'aliquota non era zero alla creazione). Se nessuno dei due cita
una dicitura precedente, il campo resta vuoto e i documenti datati fino al 2026
non riportano alcun riferimento. La copia non viene riscritta quando il campo
contiene già una dicitura, quindi una dicitura inserita a mano (o importata)
viene mantenuta, e un'imposta già aggiornata dal modulo non viene rielaborata,
perché da quel momento il suo riferimento normativo cita il Testo Unico IVA. Il
ricaricamento del piano dei conti non tocca le imposte il cui modello non è
cambiato, mentre un'imposta il cui modello è cambiato viene creata di nuovo, con
il campo vuoto.

Un riferimento limitato a un comma o a una lettera di un articolo viene
sostituito dall'articolo del codice di esonero: la dicitura più stretta resta nel
campo *Law Reference until 2026* e il nuovo riferimento può essere precisato
sull'imposta. I codici che coprono più articoli (`N3.2`, `N3.4`, `N4`, `N5`)
citano tutti gli articoli del codice, perché è l'operazione a determinare
l'articolo applicabile.

`N2.1`, `N2.2`, `N3.6` e `N7` non sono mappati, perché l'articolo del Testo Unico
IVA dipende dall'operazione specifica: le specifiche tecniche v1.10 citano più
articoli (`N2.1`: art. 2, c. 1, art. 15, artt. 17-20, art. 22; `N3.6`: ad esempio
artt. 51 e 53; `N7`: art. 23 e artt. 149-151) oppure nessuno (`N2.2`, "altri
casi" di non soggezione). L'articolo della singola operazione va impostato nel
riferimento normativo dell'imposta: copiare prima la dicitura usata fino al 2026
nel campo *Law Reference until 2026*, altrimenti anche i documenti datati fino
al 2026 citano il nuovo articolo. Le imposte create dall'utente si configurano
allo stesso modo: il modulo non indovina mai un articolo per un codice non
mappato. I codici `N6.5`, `N6.6` e `N6.8` sono ancora nelle specifiche 1.10,
quindi un'imposta che li usa va verificata e le va assegnato il riferimento: il
modulo non decide se l'operazione si applica ancora. Finché l'articolo non viene
impostato, un'imposta di questo tipo continua a citare il D.P.R. 633/1972 nei
documenti datati 2027. Gli articoli degli altri codici sono il riferimento
generale di ogni codice: verificare sull'imposta il comma o la lettera
dell'operazione.

Il riferimento normativo dell'imposta viene scritto nella fattura elettronica in
latin-1 e per un massimo di 100 caratteri: `l10n_it_edi` sostituisce gli altri
caratteri con `?` e tronca il testo, quindi conviene usare riferimenti brevi e
solo caratteri latin-1.

Per spostare la data a partire dalla quale si applicano i nuovi riferimenti
sovrascrivere `_l10n_it_tu_iva_start_date`; per aggiornare altre diciture
estendere `_l10n_it_tu_iva_get_tu_iva_reference`.

Il riferimento non viene aggiunto alla fattura stampata: il report standard non
stampa alcun riferimento normativo per le imposte italiane e il documento che lo
cita è la fattura elettronica. `_l10n_it_tu_iva_reference_date` restituisce la
data a cui si riferisce la dicitura di un documento (quella del documento
stesso, quindi una nota di credito datata 2027 per una fattura del 2026 cita il
Testo Unico IVA), per i moduli che stampano l'imposta in un registro o in una
liquidazione.

Il riferimento da citare su un documento viene restituito da
`_l10n_it_tu_iva_law_reference`, chiamato sull'imposta con la data del documento
e sul documento con l'imposta: i moduli che stampano l'imposta in un registro o
in una liquidazione lo usano al posto del nome dell'imposta.

Vengono tradotti anche i riferimenti delle note delle posizioni fiscali
italiane (`models/account_move.py`), al momento della stampa del PDF: una nota
modificata dall'utente, o tradotta in una lingua di cui il modulo non fornisce
la dicitura, viene stampata invariata. Le note sono dati tradotti forniti da
`l10n_it`, quindi non vengono aggiornate nel database e questa parte del modulo
serve ancora dopo il 2026.
