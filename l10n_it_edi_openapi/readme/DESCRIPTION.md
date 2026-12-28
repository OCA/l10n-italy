**English**

This module exchanges electronic invoices with SdI (Sistema di Interscambio)
through the [Openapi](https://console.openapi.com/apis/sdi/info) SDI service,
instead of the Odoo proxy.

It extends the standard `l10n_it_edi` flow: customer invoices are sent with *Send
to Tax Agency*, while vendor bills and SdI notifications are read by the scheduled
action *IT EDI: Receive invoices from the SdI*.

**Italiano**

Questo modulo scambia le fatture elettroniche con lo SdI tramite il servizio SDI di
[Openapi](https://console.openapi.com/apis/sdi/info), al posto del proxy di Odoo.

Estende il flusso standard di `l10n_it_edi`: le fatture cliente si inviano con
*Invia all'Agenzia delle Entrate*, mentre le fatture fornitore e le notifiche SdI
vengono lette dall'azione pianificata standard di ricezione dallo SdI.
