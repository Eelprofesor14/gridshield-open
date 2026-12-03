# GridShield-Open

**Open-Source Neighborhood Anti-Blackout LFP BESS, IEEE Std C57.91 Transformer Thermal Protection, and Selective ESP32 Load Shedding**

- 📄 **[Technical Dossier — English (5-page PDF)](docs/GridShield_Open_Dossier_EN_Santiago_Zazo.pdf)**
- 📄 **[Dossier Técnico — Español (PDF 5 páginas)](docs/GridShield_Open_Dossier_ES_Santiago_Zazo.pdf)**

---

## Overview

During severe summer heatwaves (40 °C+), urban `315 kVA` (`~280 kW` useful, IRAM 2250) distribution transformers serving 100–150 homes overheat past 90–115 °C and trip offline. Neighboring transformers are simultaneously near 95–100% load, so traditional IEEE C37.2 #83 *main-tie-main* transfer triggers cascading overcurrent blackouts.

**GridShield-Open** replaces proprietary black-box BESS appliances with a 100% patent-free, phased open-source architecture built around:
- **Patent-free LFP ($\text{LiFePO}_4$) chemistry** (core patents expired late 2022)
- **Open-source BMS:** **foxBMS 2** (Fraunhofer IISB, OSHWA `DE000128`) & **Libre Solar BMS C1** (Zephyr/ThingSet/CAN)
- **Open-source EMS & Grid Standard:** **OpenEMS** (EPL-2.0) + **IEEE 1547-2018** anti-islanding interconnection
- **Phase 1 Low-Cost Thermal & Demand Relief:** Ventilated radiative transformer sunshade + voluntary **ESP32-C3 / MQTT** selective load-shedding relays (`~USD 18/home`)
- **"Modo Esencial" BESS (`60 kW / 296.3 kWh`):** Cuts neighborhood backup CAPEX by **75.0%** (`USD 94,074` vs `USD 376,296` for full-AC `240 kW / 1,185.2 kWh`)

![24h Summer Heatwave Dispatch](figures_en/fig1_heatwave_dispatch.png)

![IEEE C57.91 Transformer Thermal Relief](figures_en/fig2_transformer_thermal.png)

---

## Reproducing Locally

```bash
pip install -r requirements.txt
python gridshield_sim.py
python test_gridshield.py
```

All verified simulation outputs are written to `gridshield_metrics.json`.

---

## Author & License

**Santiago Zazo** — Software Engineer, Systems/Network Specialist & Electronics/CS Educator (Junín, Buenos Aires, Argentina)
- GitHub: https://github.com/Eelprofesor14
- LinkedIn: https://www.linkedin.com/in/santiago-zazo
- Email: `szazo39@gmail.com`

Released under the [MIT License](LICENSE).
