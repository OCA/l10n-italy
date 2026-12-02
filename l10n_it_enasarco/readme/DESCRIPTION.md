**Italiano**

Questo modulo gestisce l'Enasarco degli agenti:

- la ritenuta Enasarco sulle fatture degli agenti, con le imposte di
  `l10n_it_edi_withholding`;
- i contributi trimestrali, divisi tra agente e azienda, calcolati dalle
  liquidazioni delle provvigioni;
- il FIRR annuale (*Fondo Indennità Risoluzione Rapporto*), a carico
  dell'azienda.

Le regole Enasarco stanno sulle imposte con tipo ritenuta RT04:
l'importo dell'imposta è la quota dell'agente, trattenuta in fattura, e
l'**Aliquota azienda Enasarco** è la quota dell'azienda. Per le ditte
individuali e le società di persone l'imposta riporta anche i massimali
e i minimali di ogni anno, per monomandatari e plurimandatari. Per le
società di capitali si usa un'imposta per scaglione, senza massimale né
minimale.

La registrazione di una fattura dell'agente è bloccata se l'imposta
Enasarco non è quella dell'agente, o se con questa fattura le
provvigioni dell'anno superano il massimale o escono dallo scaglione.
Una riga di fattura generata da una liquidazione conta nell'anno in cui
termina la liquidazione; una riga senza liquidazione, per esempio di una
fattura inserita a mano, conta nell'anno della data fattura.

I contributi di un trimestre si calcolano sulle liquidazioni che
terminano nel trimestre, qualunque sia la data della fattura
dell'agente. Se i contributi dell'anno non arrivano al minimale,
l'azienda versa la differenza e la recupera quando lo superano; senza
provvigioni nell'anno non è dovuto nulla. Confermando un contributo si
crea, in bozza, la registrazione della quota azienda.

Il FIRR applica alle provvigioni dell'anno gli scaglioni progressivi del
mandato, ridotti in proporzione ai mesi quando il mandato inizia o
finisce durante l'anno.

**English**

This module handles Enasarco for the agents:

- the Enasarco withholding on the agent bills, with the taxes of
  `l10n_it_edi_withholding`;
- the quarterly contributions, split between agent and company,
  computed from the commission settlements;
- the yearly FIRR (*Fondo Indennità Risoluzione Rapporto*), borne by the
  company.

The Enasarco rules are on the taxes with withholding type RT04: the tax
amount is the agent share, withheld on the bill, and the **Enasarco
Company Rate** is the company share. For individuals and partnerships
the tax also holds the ceilings and minimums of each year, for
single-firm and multi-firm agents. Capital companies use one tax per
bracket, with no ceiling and no minimum.

Posting an agent bill is blocked when its Enasarco tax is not the one of
the agent, or when with this bill the commissions of the year exceed the
ceiling or go outside the bracket. A bill line generated from a
settlement counts in the year the settlement ends; a line without a
settlement, e.g. on a bill entered by hand, counts in the year of the
bill date.

The contributions of a quarter are computed on the settlements ending in
the quarter, whatever the date of the agent bill. When the contributions
of the year do not reach the minimum, the company pays the difference
and recovers it once they exceed it; nothing is due for a year without
commissions. Confirming a contribution creates the journal entry of the
company share, in draft.

The FIRR applies the progressive brackets of the mandate to the
commissions of the year, reduced in proportion to the months when the
mandate starts or ends during the year.
