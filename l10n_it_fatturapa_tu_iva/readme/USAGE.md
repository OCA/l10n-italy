**English**

Install the module and issue the invoices as usual: the reference written in the
`RiferimentoNormativo` element of the electronic invoice is chosen by the date
of the document.

- an invoice dated up to 31/12/2026 cites the reference kept in the *Law
  reference until 2026* field of the tax, so the D.P.R. 633/1972, even when it
  is issued in 2027;
- an invoice dated from 01/01/2027 cites the law reference of the tax, which now
  cites the Testo Unico IVA; the note of the fiscal position printed on the PDF
  of the invoice is translated too (e.g. art. 64, comma 2, instead of art. 17,
  comma 2, of the D.P.R. 633/1972). The PDF does not print the law reference of
  the taxes in this version: the reference is written in the electronic invoice
  only;
- a credit note cites the reference of the invoice it corrects: a credit note
  dated 2027 for a 2026 invoice still cites the D.P.R. 633/1972. A credit note
  created without the link to the corrected invoice cannot know it, and uses its
  own date;
- a tax created by the user cites the law reference set on it from 2027: fill
  the *Law reference until 2026* field too if the tax is used on documents dated
  up to 2026.

The `Natura` codes, the aliquots and the amounts are not changed, so the SdI
accepts the documents in the same way; only the wording of the
`RiferimentoNormativo` element and of the printed legal notes changes.

**Italiano**

Installare il modulo ed emettere le fatture come sempre: il riferimento scritto
nell'elemento `RiferimentoNormativo` della fattura elettronica viene scelto in
base alla data del documento.

- una fattura datata fino al 31/12/2026 cita il riferimento conservato nel campo
  *Law reference until 2026* dell'imposta, quindi il D.P.R. 633/1972, anche se
  emessa nel 2027;
- una fattura datata dal 01/01/2027 cita il riferimento normativo dell'imposta,
  che ora cita il Testo Unico IVA; anche la nota della posizione fiscale
  stampata sul PDF della fattura viene tradotta (ad es. art. 64, comma 2,
  invece di art. 17, comma 2, del D.P.R. 633/1972). In questa versione il PDF non
  stampa il riferimento normativo delle imposte: il riferimento è scritto solo
  nella fattura elettronica;
- una nota di credito cita il riferimento della fattura che rettifica: una nota
  di credito datata 2027 per una fattura del 2026 cita ancora il D.P.R.
  633/1972. Una nota di credito creata senza il collegamento alla fattura
  rettificata non può saperlo, e usa la propria data;
- un'imposta creata dall'utente cita dal 2027 il riferimento normativo impostato
  su di essa: compilare anche il campo *Law reference until 2026* se l'imposta
  viene usata su documenti datati fino al 2026.

I codici `Natura`, le aliquote e gli importi non cambiano, quindi il SdI accetta
i documenti allo stesso modo: cambia solo la dicitura dell'elemento
`RiferimentoNormativo` e delle note legali stampate.
