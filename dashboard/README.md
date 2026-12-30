# Antarctic Greening – dashboard

Dashboard Streamlit del progetto sull'Antarctic Greening (Fildes, Robert, Ryder; periodi 2005-2015 e 2016-2025).
Legge solo file statici nella cartella `data/`: non serve una connessione a Google Earth Engine.

## Avvio in locale

```bash
pip install -r requirements.txt
streamlit run app.py
```

Si apre nel browser all'indirizzo http://localhost:8501.

## Contenuto

| Percorso | Cosa contiene |
| --- | --- |
| `app.py` | la dashboard |
| `data/change_stats.csv` | verde sull'area comune per periodo, nuovo, stabile, perso (da `06_export_csv` in GEE) |
| `data/period_stats.csv` | copertura delle osservazioni e statistiche per periodo |
| `data/annual_stats.csv` | serie annuale di contesto |
| `data/maps/<sito>_base/stabile/perso/nuovo.png` | strati delle mappe dei siti, disegnati dai raster `CAMBIO_<sito>_2005-2025.tif` |
| `data/maps/penisola.png`, `penisola_pos.json` | sfondo della mappa a bolle (affioramenti ADD v7.11) e posizione dei siti |
| `tools/render_sites.py` | rigenera gli strati dei siti dai raster CAMBIO e dallo shapefile degli affioramenti |
| `tools/render_penisola.py` | rigenera lo sfondo della mappa a bolle |
| `.streamlit/config.toml` | colori e tema |

## Aggiornare i dati

1. Rilanciare in GEE gli script `05_export_raster` (raster CAMBIO) e `06_export_csv` (CSV).
2. Sostituire i CSV in `data/`.
3. Rigenerare le mappe dei siti:
   ```bash
   pip install geopandas rasterio scipy matplotlib
   python tools/render_sites.py <shapefile affioramenti 4326> <cartella con CAMBIO_Fildes.tif, CAMBIO_Robert.tif, CAMBIO_Ryder.tif> data/maps
   ```
4. Aggiornare `EXPORT_DATE` in `app.py`.

## Pubblicazione (link pubblico)

1. Caricare questa cartella in un repository GitHub (pubblico).
2. Su https://share.streamlit.io scegliere "Create app", il repository e `app.py` come file principale.
3. Il link `https://<nome>.streamlit.app` è apribile da chiunque, senza account.
