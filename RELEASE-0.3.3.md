# Habix Insights 0.3.3

- Elemento pannello versionato e definito dal JS con lo stesso nome esatto: in sessione SPA Companion il tag stabile restava legato alla classe vecchia, quindi il bundle nuovo non veniva mai usato (Caricamento persistente). Backend e JS ora coincidono a ogni versione, alias precedenti conservati.
