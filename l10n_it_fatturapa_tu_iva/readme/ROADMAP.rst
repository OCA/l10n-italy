**English**

- The summary entries that other modules append after the tax lines keep the
  law reference of their own tax: on a document dated up to 31/12/2026 such an
  entry cites the Testo Unico IVA. This happens, for example, to the cassa
  previdenziale entry of ``l10n_it_fatturapa_out_wt`` when its tax has no summary
  entry of its own. The reference has to be resolved by the module that appends
  the entry; 12.0 has no hook for it (14.0 uses ``getAllTaxes``).
- ``l10n_it_fatturapa_out_oss`` overwrites the reference of the first summary
  entry with the law reference of the tax: the result depends on the order in
  which the two modules are loaded, and the reference has to be resolved by the
  module that writes it.

**Italiano**

- Le righe di riepilogo aggiunte da altri moduli dopo le righe delle imposte
  mantengono il riferimento normativo della propria imposta: su un documento
  datato fino al 31/12/2026 una di queste righe cita il Testo Unico IVA. Accade,
  ad esempio, alla riga della cassa previdenziale di
  ``l10n_it_fatturapa_out_wt`` quando la sua imposta non ha una riga di riepilogo
  propria. Il riferimento va risolto dal modulo che aggiunge la riga; la 12.0
  non ha un hook per farlo (la 14.0 usa ``getAllTaxes``).
- ``l10n_it_fatturapa_out_oss`` sovrascrive il riferimento della prima riga di
  riepilogo con il riferimento normativo dell'imposta: il risultato dipende
  dall'ordine di caricamento dei due moduli e il riferimento va risolto dal
  modulo che lo scrive.
