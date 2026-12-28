**English**

This module exchanges electronic invoices with SdI (Sistema di Interscambio)
through your own [GovWay](https://govway.org) instance, which implements the
SdICoop channel, instead of the Odoo proxy.

It extends the standard `l10n_it_edi` flow: customer invoices are sent with *Send
to Tax Agency*, while vendor bills and SdI notifications are delivered to Odoo by
GovWay as soon as they arrive.

**Italiano**

Questo modulo scambia le fatture elettroniche con lo SdI tramite la propria istanza
di [GovWay](https://govway.org), che implementa il canale SdICoop, al posto del
proxy di Odoo.

Estende il flusso standard di `l10n_it_edi`: le fatture cliente si inviano con
*Invia all'Agenzia delle Entrate*, mentre le fatture fornitore e le notifiche SdI
vengono consegnate a Odoo da GovWay appena arrivano.
