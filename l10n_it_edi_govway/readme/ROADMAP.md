- Invoices to the Public Administration cannot be sent: they must be digitally signed,
  and GovWay does not sign them.
- *Notifica di Esito Committente* cannot be sent and *Notifica di Decorrenza Termini*
  is not handled for received invoices.
- *Attestazione di trasmissione con impossibilità di recapito* does not change the
  state of the invoice, as `l10n_it_edi` has no state for it.
