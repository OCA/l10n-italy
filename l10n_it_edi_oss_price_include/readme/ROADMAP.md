**Italiano**

Questo modulo è temporaneo: Odoo sta correggendo il problema con <https://github.com/odoo/odoo/pull/311430> (al momento solo per la 19.0).

Quando la correzione sarà disponibile anche in 18.0:

- il modulo smette di modificare le righe, quindi l'IVA non viene scorporata due volte;
- il modulo può essere disinstallato senza migrazioni di dati, perché non aggiunge campi né dati.

**English**

This module is temporary, waiting for <https://github.com/odoo/odoo/pull/311430> (19.0 only for now). When Odoo removes the VAT from the price itself, this module stops changing the lines.
