**English**

Install the module and issue the invoices as usual: the reference of the
electronic invoice is chosen by the date of the document.

- an invoice dated up to 31/12/2026 cites the reference kept in the *Law
  Reference until 2026* field of the tax, so the D.P.R. 633/1972, even when it
  is issued in 2027;
- an invoice dated from 01/01/2027 cites the law reference of the tax, which
  now cites the Testo Unico IVA, and the note of the fiscal position is printed
  on the PDF with the Testo Unico IVA citations too (e.g. art. 64, c. 6,
  lett. a) instead of art. 17, c. 6, lett. a) of the D.P.R. 633/1972);
- a credit note cites the reference of its own date: a credit note dated 2027
  for a 2026 invoice cites the Testo Unico IVA, because the new references are
  recommended in the documents issued from 1 January 2027, also when they refer
  to operations of 2026;
- a tax created by the user cites the law reference set on it from 2027: fill
  the *Law Reference until 2026* field too if the tax is used on documents
  dated up to 2026.

The new citations are recommended from 1 January 2027, while the technical
specifications 1.10 can be used from 11 January: the module does not depend on
the version of the tracciato. A document dated until 31/12/2026 keeps the
previous reference even when it is sent to the SdI in 2027: check those
documents with the accountant, as citing the previous article is a formal
irregularity, not a reason for the SdI to reject the document.

The module fills the *Law Reference until 2026* field when it moves the
reference and leaves a wording already there as it is, so fill it only when the
reference of a tax is not updated automatically (see *Configuration*): the new
reference is written anyway, so what you type becomes the wording used up to
2026.

The `Natura` codes, the aliquots and the amounts are not changed, so the SdI
accepts the documents in the same way; only the wording of the
`RiferimentoNormativo` element and of the note of the fiscal position printed on
the PDF changes.

**Italiano**

Installare il modulo ed emettere le fatture come sempre: il riferimento della
fattura elettronica viene scelto in base alla data del documento.

- una fattura datata fino al 31/12/2026 cita il riferimento conservato nel
  campo *Law Reference until 2026* dell'imposta, quindi il D.P.R. 633/1972,
  anche se emessa nel 2027;
- una fattura datata dal 01/01/2027 cita il riferimento normativo dell'imposta,
  che ora cita il Testo Unico IVA, e la nota della posizione fiscale viene
  stampata nel PDF con i riferimenti del Testo Unico IVA (ad es. art. 64, c. 6,
  lett. a) invece di art. 17, c. 6, lett. a) del D.P.R. 633/1972);
- una nota di credito cita il riferimento della propria data: una nota di
  credito datata 2027 per una fattura del 2026 cita il Testo Unico IVA, perché i
  nuovi riferimenti sono raccomandati nei documenti emessi dal 1° gennaio 2027,
  anche quando riguardano operazioni del 2026;
- un'imposta creata dall'utente cita dal 2027 il riferimento normativo
  impostato su di essa: compilare anche il campo *Law Reference until 2026* se
  l'imposta viene usata su documenti datati fino al 2026.

I nuovi riferimenti sono raccomandati dal 1° gennaio 2027, mentre le specifiche
tecniche 1.10 sono utilizzabili dall'11 gennaio: il modulo non dipende dalla
versione del tracciato. Un documento datato fino al 31/12/2026 conserva il
riferimento precedente anche se inviato al SdI nel 2027: verificare quei
documenti con il consulente, perché citare l'articolo precedente è
un'irregolarità formale, non un motivo di scarto del documento.

Il modulo compila il campo *Law Reference until 2026* quando sposta il
riferimento e lascia com'è una dicitura già presente, quindi va compilato solo
quando il riferimento dell'imposta non viene aggiornato automaticamente (vedi
*Configurazione*): il nuovo riferimento viene comunque scritto, quindi la
dicitura inserita è quella usata fino al 2026.

I codici `Natura`, le aliquote e gli importi non cambiano, quindi il SdI accetta
i documenti allo stesso modo: cambia solo la dicitura dell'elemento
`RiferimentoNormativo` e della nota della posizione fiscale stampata nel PDF.
