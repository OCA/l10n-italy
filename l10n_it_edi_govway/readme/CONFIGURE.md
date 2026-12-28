**English**

You need an SdICoop channel accredited with SdI and a GovWay instance where the
*Fatturazione Attiva* and *Fatturazione Passiva* govlets have been run.

1.  In Odoo go to *Invoicing \> Configuration \> Settings \> Italian Electronic
    Invoicing*, enable *Use GovWay for e-invoicing* and enter the GovWay URL, the SDI
    subject and the credentials chosen in GovWay for *SdIRiceviFile*.
2.  Choose a long random *GovWay Delivery Password*.
3.  In GovWay, set the *Invoice Endpoint* shown in the settings as connector for
    *RicezioneFatture*, and the *Notification Endpoint* as connector for
    *TrasmissioneFatture*. Use HTTP Basic authentication with any user and the
    delivery password.

Your vendors must use the recipient code of your own channel: invoices addressed to
the Odoo code (K95IV18) are delivered to the Odoo proxy, not to GovWay.

If the server hosts several databases, `dbfilter` must select one from the host name.

**Italiano**

Servono un canale SdICoop accreditato presso lo SdI e un'istanza GovWay in cui siano
stati eseguiti i govlet *Fatturazione Attiva* e *Fatturazione Passiva*.

1.  In Odoo andare in *Fatturazione \> Configurazione \> Impostazioni \> Fatturazione
    elettronica italiana*, abilitare GovWay e inserire URL, soggetto SDI e credenziali
    scelte in GovWay per *SdIRiceviFile*.
2.  Scegliere una password di consegna lunga e casuale.
3.  In GovWay impostare l'endpoint delle fatture mostrato nelle impostazioni come
    connettore di *RicezioneFatture*, e quello delle notifiche come connettore di
    *TrasmissioneFatture*. Usare l'autenticazione HTTP Basic con un utente qualsiasi e
    la password di consegna.

I fornitori devono usare il codice destinatario del proprio canale: le fatture
indirizzate al codice di Odoo (K95IV18) arrivano al proxy di Odoo, non a GovWay.

Se il server ospita più database, `dbfilter` deve sceglierne uno dal nome host.
