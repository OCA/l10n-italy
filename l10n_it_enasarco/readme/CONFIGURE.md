**Italiano**

Per impostare le imposte Enasarco:

1.  Andare in *Fatturazione \> Configurazione \> Imposte* e aprire
    un'imposta d'acquisto con tipo ritenuta "[RT04] Contributo
    ENASARCO". L'importo dell'imposta è la quota dell'agente, per
    esempio -8,5%.
2.  Nella scheda "Enasarco" impostare l'**Aliquota azienda Enasarco
    (%)**, negativa come l'importo dell'imposta, per esempio -8,5%.
3.  Per le ditte individuali e le società di persone, inserire i
    massimali e i minimali di ogni anno. Per gli agenti under 30 creare
    altre imposte, con le loro aliquote, massimali e minimali.
4.  Per le società di capitali, creare un'imposta per scaglione e
    impostare **Scaglione da** e **Scaglione a**, per esempio da 0 a
    13.000.000 e da 13.000.000 a 20.000.000. Lasciare vuoto **Scaglione
    a** nell'ultimo scaglione.
5.  Usare lo stesso conto di debito sulle imposte Enasarco e nelle
    impostazioni qui sotto, così le quote agente e le quote azienda si
    versano insieme, per esempio 2610 *Debiti per ritenute da versare
    (Enasarco)*.
6.  Nella scheda "Opzioni avanzate" impostare come **Conto di
    transizione per cassa** un conto di debito, per esempio 2603
    *Debiti per ritenute da versare (appoggio)* come le altre ritenute
    sugli acquisti: l'imposta ENASARCO del piano dei conti italiano usa
    il 1611, che è un credito.

Per impostare il FIRR:

1.  Andare in *Provvigioni \> Configurazione \> Parametri Enasarco*.
2.  Creare un record per anno e controllare gli scaglioni FIRR: vengono
    proposti i valori in vigore.

Per creare le registrazioni contabili:

1.  Andare in *Fatturazione \> Configurazione \> Impostazioni*, sezione
    *Enasarco*.
2.  Impostare il registro e i conti. Lasciare vuoto il registro per non
    creare registrazioni.

Per impostare gli agenti:

1.  Andare in *Provvigioni \> Agenti*.
2.  Modificare o creare un record.
3.  Nella scheda "Informazioni agente" impostare:
    - **Tipo Enasarco**: "Ditta individuale o società di persone" o
      "Società di capitali". Lasciarlo vuoto se l'agente non è soggetto
      a Enasarco.
    - **Causale ritenuta**: "[Q]" per i monomandatari, "[R]" per i
      plurimandatari, anche per le società di capitali. Determina il
      massimale, il minimale e gli scaglioni FIRR dell'agente. È lo
      stesso campo della scheda "Vendite e acquisti", da
      `l10n_it_withholding_partner`.
    - **Imposta Enasarco**, per le ditte individuali e le società di
      persone: l'imposta da usare sulle fatture dell'agente.
    - **FIRR**: selezionarlo per calcolare il FIRR annuale dell'agente.
    - **Inizio mandato** e **Fine mandato**, se il mandato non copre
      tutto l'anno: i trimestri e i mesi fuori dal mandato non contano
      né per il minimale né per gli scaglioni FIRR.

**English**

For setting the Enasarco taxes:

1.  Go to *Invoicing \> Configuration \> Taxes* and open a purchase tax
    with withholding type "[RT04] ENASARCO pension fund contribution".
    The tax amount is the agent share, e.g. -8.5%.
2.  On the "Enasarco" page, set the **Enasarco Company Rate (%)**,
    negative like the tax amount, e.g. -8.5%.
3.  For individuals and partnerships, fill the ceilings and minimums of
    each year. Create other taxes for the agents under 30, with their
    rates, ceilings and minimums.
4.  For capital companies, create one tax per bracket and set **Bracket
    From** and **Bracket To**, e.g. from 0 to 13,000,000 and from
    13,000,000 to 20,000,000. Leave **Bracket To** empty for the last
    bracket.
5.  Set the same payable account on the Enasarco taxes and in the
    settings below, so the agent shares and the company shares are paid
    together, e.g. 2610 *Debiti per ritenute da versare (Enasarco)*.
6.  On the "Advanced Options" page, set a payable account as **Cash
    Basis Transition Account**, e.g. 2603 *Debiti per ritenute da
    versare (appoggio)* like the other withholding taxes on purchases:
    the ENASARCO tax of the Italian chart of accounts uses 1611, a
    receivable.

For setting the FIRR:

1.  Go to *Commissions \> Configuration \> Enasarco Parameters*.
2.  Create one record per year and check the FIRR brackets: they default
    to the current values.

For creating the journal entries:

1.  Go to *Invoicing \> Configuration \> Settings*, section *Enasarco*.
2.  Set the journal and the accounts. Leave the journal empty for not
    creating journal entries.

For setting the agents:

1.  Go to *Commissions \> Agents*.
2.  Edit or create a new record.
3.  On the "Agent information" page, set:
    - **Enasarco Type**: "Individual or Partnership" or "Capital
      Company". Leave it empty when the agent is not subject to
      Enasarco.
    - **Withholding Reason**: "[Q]" for single-firm agents, "[R]" for
      multi-firm agents, also for capital companies. It sets the
      ceiling, the minimum and the FIRR brackets of the agent. It is the
      same field as on the "Sales & Purchase" page, from
      `l10n_it_withholding_partner`.
    - **Enasarco Tax**, for individuals and partnerships: the tax to use
      on the bills of the agent.
    - **FIRR**: check it for computing the yearly FIRR of the agent.
    - **Mandate Start** and **Mandate End**, when the mandate does not
      cover the whole year: the quarters and the months outside the
      mandate count neither for the minimum nor for the FIRR brackets.
