# Plant data sources: Argentine extension (demo-v3)

Nineteen species common in home gardens of Cuyo and the NOA (Mendoza,
San Juan, La Rioja), added by migration `0004_seed_argentina`. The data
lives in `apps/catalog/seed_data_ar.py`. Each plant stores its source URLs
in `Plant.sources["catalog"]`. Root ranges are approximate, as for the rest
of the catalog (`sources["roots"]`).

Sowing months follow the Southern Hemisphere calendar used in Mendoza.
Days to harvest are counted from sowing, as the sources give them. Where a
source gives a range of sizes, the catalog stores a typical garden adult
rather than a record wild specimen.

## Sources

| Key | Source | Used for |
|---|---|---|
| `junin` | Municipalidad de Junín (Mendoza), *La huerta orgánica: manos a la tierra*. Sowing calendar with spacing, companions and days to harvest. [PDF](https://www.juninmendoza.gov.ar/wp-content/uploads/La-Huerta-Organica-Manos-a-la-Tierra-Junin.pdf) | ají (as pimiento), berenjena, zapallo, acelga, perejil, companion pairs |
| `inta_plan` | INTA ProHuerta, *Planificador ProHuerta* (frost tolerance, spacing, sowing dates, days to harvest). [PDF](https://argentina.gob.ar/sites/default/files/2023/09/02inta_planifica_tu_huerta.pdf) | ají, berenjena, zapallo, acelga, perejil, ciboulette (by analogy with cebolla de verdeo) |
| `uncuyo_nativas` | E. Videla (2018), FCA UNCuyo, *Algunas nativas de Mendoza con valor ornamental* (height, spread, sun, drought and frost tolerance). [PDF](https://aulaabierta.ingenieria.uncuyo.edu.ar/pluginfile.php/242693/mod_page/content/22/Especies%20Nativas%20-%20Fac.%20Cs.%20Agrarias.pdf) | jarilla, algarrobo, chañar, zampa, verbena (*Glandularia perakii*) |
| `mza_ancestrales` | Gobierno de Mendoza (DIGAM–IIDGM, 2025), report on ancestral species, including jarillas and *Salvia gilliesii*. [PDF](https://www.mendoza.gov.ar/wp-content/uploads/sites/20/2025/06/Informe-Final-Proyectos-DIGAM-iIIDGM-Especies-Ancestrales-Junio-2025.pdf) | jarilla, algarrobo, salvia nativa |
| `conicet_zampa` | CONICET Mendoza, *Atriplex lampa* fact sheet. [PDF](https://www.mendoza.conicet.gov.ar/wp-content/uploads/2024/07/Atriplex-lampa_Ficha-alumnos.pdf) | zampa |
| `multequina_retamo` | *Multequina* (IADIZA–CONICET Mendoza), description of *Bulnesia retama* (shrub to about 2 m, yellow flowers). [PDF](https://www.mendoza.conicet.gov.ar/portal/multequina/indice/pdf/05/5_5.pdf) | retamo |
| `pow_retamo` | Kew, Plants of the World Online: *Bulnesia retama*. [Link](https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:873135-1) | retamo (name, range) |
| `mma_chanar` | Ministerio del Medio Ambiente de Chile, *Geoffroea decorticans* classification sheet. [PDF](https://clasificacionespecies.mma.gob.cl/wp-content/uploads/2020/12/Geoffroea_decorticans_17RCE_PAC.pdf) | chañar |
| `caba_aguaribay` | Gobierno de la Ciudad de Buenos Aires, *Schinus areira* (10–15 m, globose crown, hanging branches). [Link](https://buenosaires.gob.ar/noticias/schinus-areira) | aguaribay |
| `nacion_aguaribay` | Presidencia de la Nación, Centro Cultural de la Ciencia: the trees of the Parque de las Ciencias. [Link](https://www.argentina.gob.ar/centro-cultural-de-la-ciencia/arboles-y-juegos-del-parque-de-las-ciencias/arboles) | aguaribay |
| `dc_palo_borracho` | Diario de Cuyo, *El árbol algodonero* (tolerates light frost down to about −4 °C). [Link](https://www.diariodecuyo.com.ar/noticias/el-arbol-algodonero-308168.html) | palo borracho |
| `ufl_ceiba` | University of Florida IFAS, *Ceiba speciosa* fact sheet ST162. [Link](https://ask.ifas.ufl.edu/publication/ST162) | palo borracho |
| `ua_cardon` | University of Arizona Campus Arboretum, *Echinopsis terscheckii* (syn. *Leucostele terscheckii*). [Link](https://apps.cals.arizona.edu/arboretum/taxon.aspx?id=831) | cardón |
| `wfo_cardon` | World Flora Online, *Leucostele terscheckii*. [Link](https://list.worldfloraonline.org/wfo-0000597742) | cardón (name) |
| `fao_tuna` | FAO, *Agroecología, cultivo y usos del nopal* (planting from pads, management, harvest). [PDF](https://www.fao.org/docrep/pdf/009/a0534s/a0534s01.pdf) | tuna |
| `unca_tuna` | FCA UNCA (Catamarca), *Revalorización de la tuna forrajera*. [PDF](https://agrarias.unca.edu.ar/wp-content/uploads/2018/Revista%20de%20Divulgaci%C3%B3n%20T%C3%A9cnica%20Agr%C3%ADcola%20y%20Agroindustrial/Revista-35-Revalorizaci%C3%B3n-de-la-tuna-forrajera.pdf) | tuna |
| `inta_aji` | INTA Cerrillos (Salta) on local ají seed (via Diario de Cuyo). [Link](https://diariodecuyo.com.ar/suplementos/Argentina-busca-su-semilla-de-aji-20180622-0148.html) | ají |
| `magyp_oregano` | Ministerio de Agricultura, IG de orégano summary (Mendoza produces about half of the national crop, harvested under irrigation). [PDF](https://alimentosargentinos.magyp.gob.ar/HomeAlimentos/igdo/resumenes/Resumen_Oregano.pdf) | orégano |
| `uncuyo_oregano` | E. Rouquaud, UNCuyo, *Orégano de Mendoza, Argentina*. [PDF](https://bdigital.uncu.edu.ar/objetos_digitales/11064/4-organo-de-mendoza-argentina-elena-rouquaud.pdf) | orégano |
| `mapa_tomillo` | Ministerio de Agricultura de España, aromatic crops guide (about 0.40 m between small-species plants). [PDF](https://www.mapa.gob.es/ministerio/pags/Biblioteca/Revistas/pdf_DT/DT_2006_13_9_13.pdf) | tomillo |

## Per-plant notes

| Plant | Scientific name | Notes |
|---|---|---|
| Jarilla | *Larrea divaricata* | Native shrub of the Monte. Resists frost and drought and tolerates somewhat saline soils (UNCuyo). |
| Retamo | *Bulnesia retama* | San Juan is its main range. Reported as a shrub of about 2 m. |
| Algarrobo | *Prosopis flexuosa* | 8 m tall × 7 m wide. "Algo sensible a heladas", phreatophyte (UNCuyo); marked `frostTender`. |
| Chañar | *Geoffroea decorticans* | 3–5 m. Root suckers form small thickets, so it is marked `invasive` (spreads), not `invasive_ar`. |
| Aguaribay | *Schinus areira* | 10–15 m. Stored as 10 m tall × 8 m wide for gardens. |
| Palo borracho | *Ceiba speciosa* | Native to the NOA/NEA, very common in Cuyo streets. Young plants are frost-tender. |
| Cardón | *Leucostele terscheckii* | NOA, including La Rioja and San Juan. Grows over 7 m in the wild; stored as 5 m for a garden adult. |
| Zampa | *Atriplex lampa* | Native from Salta to Santa Cruz and very common in Mendoza. Tolerates saline soils. |
| Verbena | *Glandularia perakii* | Mendoza native. 0.5 × 0.5 m, lilac flowers, tolerates cold and drought (UNCuyo). |
| Salvia nativa | *Salvia gilliesii* | Cuyo native subshrub. Size is approximate; the source covers identity and uses. |
| Tuna | *Opuntia ficus-indica* | Naturalized, not native. Planted from pads in late winter or spring. |
| Ají | *Capsicum baccatum* | The pepper species of the NOA. Calendar and spacing taken from pimiento (INTA, Junín). |
| Berenjena | *Solanum melongena* | 40–50 cm apart (INTA), 50 × 70 cm (Junín). Seedbed in August, 150–180 days. |
| Zapallo | *Cucurbita maxima* | 1–1.5 m apart, very frost-sensitive, 120–180 days. Pairs with maíz and poroto. |
| Acelga | *Beta vulgaris* var. *cicla* | Frost-resistant, 60–80 days, sown in most months. Pairs with lechuga (Junín). |
| Perejil | *Petroselinum crispum* | Sown Feb–Mar and Sep–Oct, 60–90 days. Pairs with tomate (Junín). |
| Orégano | *Origanum vulgare* | Perennial grown under irrigation in Mendoza (two cuts a year). Spacing taken from field trials (30 cm). |
| Tomillo | *Thymus vulgaris* | About 40 cm between plants. Values are general horticultural ones, not local. |
| Ciboulette | *Allium schoenoprasum* | No Argentine fact sheet found. Calendar by analogy with cebolla de verdeo (INTA); treat as approximate. |

## Companion pairs added

| Pair | Kind | Source |
|---|---|---|
| Zapallo + maíz | good | Junín |
| Zapallo + chaucha (poroto) | good | Junín |
| Zapallo + frutilla | bad | same reason as zapallito (shading) |
| Acelga + lechuga | good | Junín |
| Perejil + tomate | good | Junín |
| Ají + zanahoria | good | Junín (pimiento) |
| Ciboulette + zanahoria | good | traditional (like cebolla) |
| Ciboulette + chaucha | bad | traditional (like cebolla) |

# demo-v4: trees, sun hours, toxicity and root effects

Migration `0006_v4_plant_data` fills new fields for the 42 species above;
`0007_seed_v4` adds 23 species (13 common Mendoza trees, 10 crops). The data
lives in `apps/catalog/seed_data_v4.py` and comes from the v4 research notes.
Only data the research rates **alta** or **media** is stated as fact. Weaker
or missing values use a conservative stand-in, and the plant's `sources`
entry starts with "Aproximado", like the root ranges.

| Field | Meaning | Source and confidence |
|---|---|---|
| `sun_hours_min` / `sun_hours_ideal` | Hours of direct sun to survive / to grow and produce well | Vegetables: [UC Placer MG](https://ucanr.edu/site/uc-master-gardeners-placer-county/article/growing-vegetables-less-6-hours-sun), [Iowa State](https://yardandgarden.extension.iastate.edu/how-to/growing-edible-plants-shady-areas) (alta). Ornamentals and trees: category default 6–8 h, marked approximate |
| `afternoon_shade_helps` | Gains from shade after midday in a Cuyo summer | Lettuce, spinach, arugula, chard, parsley, strawberry, hydrangea, azalea (media) |
| `toxic_people` / `toxic_pets` / `toxicity_note` | Plain-language warning | Paraíso fruit: [ASPCA](https://www.aspca.org/pet-care/animal-poison-control/toxic-and-non-toxic-plants/chinaberry-tree), [NC State](https://plants.ces.ncsu.edu/plants/all/melia-azedarach/) (alta). Azalea, hydrangea, solanaceous leaves: media, to confirm against ASPCA. Ceibo seeds (migration 0011): [USDA Phytochemical DB](https://phytochem.nal.usda.gov/node/5434), [PFAF](https://temperate.theferns.info/plant/Erythrina+crista-galli) (media) |
| `allelopathy_radius_cm` | Reach of root chemicals from the trunk | Walnut only: canopy radius + ~5 m = 9.5 m (media). Juglone: [UW Madison](https://hort.extension.wisc.edu/articles/black-walnut-toxicity/) (alta for black walnut), [MDPI 2021](https://www.mdpi.com/2077-0472/11/8/784) (media for *Juglans regia*) |
| `allelopathy_sensitive` | Held back by juglone | Tomato, pepper, ají, eggplant, potato, strawberry, blueberry, azalea (same sources). Tolerant crops (carrot, corn, onion, squash, bean) stay unflagged |
| `keep_from_walls_cm` | Distance from walls and pipes | Morera 4 m, fresno 3 m, plátano 5 m, jacarandá 4 m, higuera 3 m, aguaribay 5 m. **Approximate** (baja); roots seek water and enter leaking pipes ([RHS](https://www.rhs.org.uk/plants/types/trees/near-buildings), alta) |
| `local_fit` / `local_tips` | "Posible con condiciones" and the steps | Strawberry: [Los Andes](https://www.losandes.com.ar/fincas/frutillas-avanzan-inversiones-para-la-produccion-hidroponica), [SAGyP](https://www.argentina.gob.ar/sites/default/files/sagyp-informe-produccion-frutilla-enero-2023.pdf), [FAO salt tolerance](https://www.fao.org/4/Y4263E/y4263e0e.htm), [UMass](https://www.umass.edu/agriculture-food-environment/fruit/ne-small-fruit-management-guide/strawberries) (alta). Acid lovers (azalea, hydrangea, blueberry): [OSU EC1560](https://extension.oregonstate.edu/catalog/pub/ec1560), [UConn](https://homegarden-cahnr.media.uconn.edu/wp-content/uploads/sites/3479/2023/09/Some-like-it-acidic-9-11-23-HT.pdf) (alta) |

Acid-loving plants reuse the existing pH range: `Plant.needs_acid_soil` is
true when `ph_max` is under 6.6, the same threshold the sandbox's
alkaline-soil rule uses.

**Trees added:** nogal, morera, fresno, plátano, olivo, jacarandá, paraíso,
higuera, granado, damasco, durazno, ciruelo, membrillo. Most frequent street
trees in Gran Mendoza: [Plan de Forestación](https://www.mendoza.gov.ar/wp-content/uploads/sites/32/2018/06/Plan-de-Forestaci%C3%B3n-y-Reforestaci%C3%B3n-Urbana.pdf) (alta). Sizes: [San Diego street-tree guide](https://www.sandiego.gov/sites/default/files/street-tree-selection-guide.pdf), UF/IFAS fact sheets (media). Paraíso, fig, pomegranate and stone-fruit sizes have no verified primary sheet: they are approximate. Stone fruits and quince are marked `frostTender` because they flower early and late frosts burn the bloom.

**Crops added:** papa, espinaca, rúcula, rabanito, remolacha, arveja, ajo,
pepino, arándano, vid. Sun hours are alta (sources above). Spacing and root
depth are approximate: the INTA ProHuerta planner could not be read
reliably. Sowing months are left empty unless sourced (garlic: autumn).

**Not added:** sauce, álamo, eucalipto (time). Aguaribay, eucalipto and paraíso leaf-litter allelopathy is lab-only evidence (media-baja), so no rule warns about it.

# Common pests on the plant sheet

`apps/catalog/pests.py` holds the "Qué la puede atacar" copy: signs, then
steps from the gentlest up. `PLANT_PESTS` stores the UC IPM page that names
each pest for that plant (`https://ipm.ucanr.edu/home-and-landscape/<page>/`),
and each pest carries its own source. Local sources: grapevine moth from
[Mendoza / ISCAMEN](https://www.mendoza.gov.ar/prensa/recomendaciones-sobre-polilla-de-la-vid/),
walnut codling moth from
[INTA](https://www.argentina.gob.ar/noticias/control-sustentable-de-carpocapsa-en-nogales).

- Host lists come from California (similar dry summers), so how common each
  pest is in Mendoza is still to be confirmed with local nurseries or INTA.
- No entry means no source was found, not that the plant has no pests
  (natives, salvias, parsley, fennel, arugula, radish, chives, blueberry).
- Never add brands, doses or home-made nicotine recipes.

# Nursery ornamentals

`apps/catalog/seed_data_nursery.py` holds the seven plants photographed with
their shelf labels in a Mendoza garden centre (December 2026) and the
cyclamen. Each entry links its own sources.

- Light, watering and growth follow the label, except the hibiscus: the label
  says little water, NC State says to keep it moist, so it is medium.
- "Crataegus vanhedeni" is sold in Argentina for *Pyracantha crenatoserrata*;
  the plant keeps the name on the label.
- "Oliveta Aurea" has no published match. It was identified from the photo as
  golden privet (*Ligustrum ovalifolium* 'Aureum'): to be confirmed.
- Cyclamen: the genus page at NC State lists the root as the poisonous part;
  ASPCA ties the serious cases to eating tubers.
- Approximate, not sourced per species: root depth and reach, sun hours, soil
  pH, and the clipped size of the box.

# Second nursery round

`apps/catalog/seed_data_vivero.py` holds 66 plants from 91 photos taken in a
Mendoza garden centre (December 2026). Sizes, watering, pH and toxicity come
mostly from the NC State Extension Plant Toolbox and the ASPCA lists; each
entry links its own pages. Their pests come from the same Toolbox pages.

- Plants sold for indoors carry the size they reach at home, not in the wild.
- "Zone 9a or warmer" at the source became `frostTender` here.
- Identified by leaf, to be confirmed: Hypericum (*H. calycinum*), Tiki tiki
  (*Phyla nodiflora*), Buddleia amarilla (*Buddleja madagascariensis*),
  Euforbia (*Euphorbia grandicornis*) and Zephyranthes (*Z. candida*).
- Seven labels were identified later, also to be confirmed with the nursery:
  - As de basto: *Curio articulatus*. The photo shows only the label; the match
    comes from a gardening forum and from its club-shaped stems.
  - Palmera fénix ("Fénix 20 l"): *Phoenix roebelenii*, from the thin fronds.
  - Manto de la Virgen: *Drosanthemum floribundum*, the name Argentine
    nurseries give it.
  - Licopodio: *Selaginella kraussiana*, from its mossy bright green mat.
  - Oxalis: *O. triangularis*, the one Argentine sellers list under that name.
  - Sedum: *Phedimus spurius*, from the round leaves rimmed in red.
  - Senecio: *Jacobaea maritima* (formerly *Senecio cineraria*), by name: the
    most grown garden senecio. The owner thinks it is the silver-leaved one seen
    at the nursery; no Argentine listing could be read to confirm it.
- Left out: the generic labels Suculenta, Aromáticas and Cactus.
- Approximate, not sourced per species: root depth and reach, sun hours, the
  exact pH limits when the source only says "neutral" or "acid", and the years
  a tree takes to reach its drawn size.
