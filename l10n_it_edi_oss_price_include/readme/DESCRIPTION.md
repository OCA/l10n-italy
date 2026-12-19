**Italiano**

Correzione temporanea per l'esportazione FatturaPA delle righe con imposte OSS **incluse nel prezzo**.

Nel modulo standard `l10n_it_edi` ogni riga con imposta OSS viene divisa in una riga N7 (imponibile) e una riga N2.2 (IVA OSS), ma il prezzo unitario viene sempre considerato al netto dell'imposta. Con imposte OSS incluse nel prezzo, la riga N7 riporta il prezzo lordo e la riga N2.2 calcola l'IVA sul prezzo lordo, quindi il totale del documento XML non corrisponde al totale della fattura.

Esempio: riga a 122,00 € con IVA DE 19% inclusa

- fattura in Odoo: imponibile 102,52, IVA 19,48, totale 122,00;
- XML senza questo modulo: N7 122,00, N2.2 23,18, totale 145,18;
- XML con questo modulo: N7 102,52, N2.2 19,48, totale 122,00.

Il modulo scorpora l'IVA dal prezzo unitario prima della divisione della riga. Le imposte OSS escluse dal prezzo non vengono modificate.

**English**

Temporary fix for the FatturaPA export of lines with OSS taxes **included in price**: the VAT is removed from the unit price before the line is split into a N7 line and a N2.2 line, so that the XML amounts match the invoice.
