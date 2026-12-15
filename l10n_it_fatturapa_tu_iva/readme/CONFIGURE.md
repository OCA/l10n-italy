**English**

Install the module: the law reference of every Italian tax citing a decree
replaced by the Testo Unico IVA is updated, and the previous wording is copied
in the *Law reference until 2026* field of the tax.

The update runs when the module is installed. A tax created or imported after
the installation is not updated automatically: fill its *Law reference* and
*Law reference until 2026* fields by hand if it is used on documents of both
years.

The references are defined in `models/account_tax.py` (`TU_IVA_REFERENCES`).

A tax reference is updated only while it still cites a decree replaced by the
Testo Unico IVA (D.P.R. 633/1972, D.L. 331/1993, D.L. 41/1995): a reference
already updated by the user is kept, which also makes the update idempotent.

In this version the exoneration of a tax is declared by the *Exemption Kind*
field: a tax without it keeps its reference, because the module cannot choose an
article.

`N2.1`, `N2.2` and `N7` are not mapped, because the Testo Unico IVA article
depends on the specific operation: the technical specifications v1.10 cite
several articles (`N2.1`: art. 2, c. 1, art. 15, artt. 17-20, art. 22; `N7`:
art. 23 and artt. 149-151) or none (`N2.2`, "other non-subject cases"). Set the
article of each operation in the law reference of the tax. Copy the wording
used before 2027 into the *Law reference until 2026* field first, otherwise
the documents dated up to 2026 cite the new article too. The taxes created
by the user are configured the same way: the module never guesses an article
for a wording it does not know. `N6.5`, `N6.6` and `N6.8` are not mapped either,
because since art. 64, c. 8, D.Lgs. 10/2026 they no longer apply to operations
carried out from 2027: archive those taxes.

The law reference of the tax is written in the electronic invoice as latin-1 and
up to 100 characters: `l10n_it_fatturapa_out` replaces the other characters with
`?` and truncates the text, so keep the references short and use latin-1
characters only.

To move the date from which the new references apply, override
`_l10n_it_tu_iva_start_date`; to update other wordings, extend
`_l10n_it_tu_iva_get_tu_iva_reference`.

The citations of the notes of the Italian fiscal positions are translated too
(`TU_IVA_NOTE_REFERENCES`), when the PDF is printed: a note edited by the user,
or translated into a language whose wording this module does not ship, is
printed as it is. The note is replaced in `account.report_invoice_document`,
after the Italian localization when it is installed, so the module does not
depend on `l10n_it`. The notes are translated data shipped by the Italian
localization, so they are not updated in the database and this part of the
module is still needed after 2026.

**Italiano**

Installare il modulo: il riferimento normativo di ogni imposta italiana che cita
un decreto sostituito dal Testo Unico IVA viene aggiornato e la dicitura
precedente viene copiata nel campo *Law reference until 2026* dell'imposta.

L'aggiornamento viene eseguito all'installazione del modulo. Un'imposta creata o
importata dopo l'installazione non viene aggiornata automaticamente: compilare a
mano i campi *Law reference* e *Law reference until 2026* se l'imposta viene
usata su documenti di entrambi gli anni.

I riferimenti sono definiti in `models/account_tax.py` (`TU_IVA_REFERENCES`).

Il riferimento di un'imposta viene aggiornato solo finché cita un decreto
sostituito dal Testo Unico IVA (D.P.R. 633/1972, D.L. 331/1993, D.L. 41/1995):
un riferimento già aggiornato dall'utente viene mantenuto, quindi
l'aggiornamento è idempotente.

In questa versione l'esenzione di un'imposta è dichiarata dal campo *Exemption
Kind*: un'imposta che non lo compila mantiene il proprio riferimento, perché il
modulo non può scegliere un articolo.

`N2.1`, `N2.2` e `N7` non sono mappati, perché l'articolo del Testo Unico IVA
dipende dall'operazione specifica: le specifiche tecniche v1.10 citano più
articoli (`N2.1`: art. 2, c. 1, art. 15, artt. 17-20, art. 22; `N7`: art. 23 e
artt. 149-151) oppure nessuno (`N2.2`, "altri casi" di non soggezione).
L'articolo della singola operazione va impostato nel riferimento normativo
dell'imposta: copiare prima la dicitura usata fino al 2026 nel campo *Law
reference until 2026*, altrimenti anche i documenti datati fino al 2026 citano
il nuovo articolo. Le imposte create dall'utente si configurano allo stesso modo: il
modulo non indovina mai un articolo per una dicitura che non conosce. Anche
`N6.5`, `N6.6` e `N6.8` non sono mappati, perché per l'art. 64, c. 8,
D.Lgs. 10/2026 non si applicano più alle operazioni effettuate dal 2027: quelle
imposte vanno archiviate.

Il riferimento normativo dell'imposta viene scritto nella fattura elettronica in
latin-1 e per un massimo di 100 caratteri: `l10n_it_fatturapa_out` sostituisce
gli altri caratteri con `?` e tronca il testo, quindi conviene usare riferimenti
brevi e solo caratteri latin-1.

Per spostare la data a partire dalla quale si applicano i nuovi riferimenti
sovrascrivere `_l10n_it_tu_iva_start_date`; per aggiornare altre diciture
estendere `_l10n_it_tu_iva_get_tu_iva_reference`.

Vengono tradotti anche i riferimenti delle note delle posizioni fiscali
italiane (`TU_IVA_NOTE_REFERENCES`), al momento della stampa del PDF: una nota
modificata dall'utente, o tradotta in una lingua di cui il modulo non fornisce
la dicitura, viene stampata invariata. La nota viene sostituita in
`account.report_invoice_document`, dopo la localizzazione italiana quando è
installata, quindi il modulo non dipende da `l10n_it`. Le note sono dati
tradotti forniti dalla localizzazione italiana, quindi non vengono aggiornate
nel database e questa parte del modulo serve ancora dopo il 2026.
