**English**

1.  In the Openapi console, create the business registry configuration of the company
    and a token enabled for the SDI service. Digital signature and legal storage are
    chosen in that configuration.
    To enable the reception of vendor bills, Openapi also requires an API configuration
    with a callback for the *supplier-invoice* event. Odoo does not use the callback.
2.  To receive vendor bills, register the recipient code of Openapi (JKKZDGR) on the
    Italian Revenue Agency website. Invoices addressed to the Odoo code (K95IV18) are
    delivered to the Odoo proxy, not to Openapi.
3.  In Odoo go to *Invoicing \> Configuration \> Settings \> Italian Electronic
    Invoicing*, enable *Use Openapi for e-invoicing*, choose the environment and enter
    its token.
4.  Set *Receive Vendor Bills From* to also receive the bills that reached Openapi
    before today.

**Italiano**

1.  Nella console di Openapi creare la configurazione dell'azienda (business registry
    configuration) e un token abilitato al servizio SDI. Firma digitale e conservazione
    si scelgono in quella configurazione.
    Per abilitare la ricezione delle fatture fornitore, Openapi richiede anche una API
    configuration con un callback per l'evento *supplier-invoice*. Odoo non usa il
    callback.
2.  Per ricevere le fatture fornitore, registrare il codice destinatario di Openapi
    (JKKZDGR) sul sito dell'Agenzia delle Entrate. Le fatture indirizzate al codice di
    Odoo (K95IV18) arrivano al proxy di Odoo, non a Openapi.
3.  In Odoo andare in *Fatturazione \> Configurazione \> Impostazioni \> Fatturazione
    elettronica italiana*, abilitare Openapi, scegliere l'ambiente e inserire il suo
    token.
4.  Impostare la data di inizio ricezione per ricevere anche le fatture arrivate a
    Openapi prima di oggi.
