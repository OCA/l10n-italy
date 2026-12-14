**Italiano**

Questo modulo aggiunge una vista per importare diversi file XML di fatture elettroniche passive tramite un unico file ZIP.

Per ogni file XML o P7M contenuto nello ZIP (anche in sottocartelle) viene creato un file e-fattura in ingresso (``fatturapa.attachment.in``) e vengono create le relative fatture fornitore in bozza (``account.invoice``).

Backport per la 12.0 del modulo 14.0 ``l10n_it_fatturapa_import_zip``. Differenze rispetto alla 14.0:

* vengono importate solo le fatture passive: i file emessi dall'azienda stessa (cedente = azienda) vengono saltati e segnalati nel log, perché il wizard di importazione della 12.0 non gestisce le fatture attive;
* ogni file viene importato in un savepoint separato: un file con errori non blocca l'import degli altri; se l'XML è valido ma la fattura non si può creare (es. ritenuta non configurata), il file e-fattura resta disponibile per l'import manuale;
* se nello ZIP c'è sia il file firmato (``X.xml.p7m``) sia quello in chiaro (``X.xml``) della stessa fattura, viene importato solo il file firmato;
* i file già presenti in Odoo vengono saltati, anche se erano stati caricati nell'altra forma (firmata o in chiaro);
* il risultato dell'importazione è riepilogato nella scheda "Log importazione" e nel chatter.

**English**

This module adds a view to import several incoming XML e-invoice files via a single ZIP file. It is a 12.0 backport of the 14.0 module; only vendor bills are imported.
