# Metric definitions and literature anchor

Let `P` be the binary 3-D pore mask, `N` the number of voxels, and `L` the connected-component labels using 6-connectivity unless stated otherwise.

- **Total porosity** = pore voxels / `N`.
- **Surface-connected porosity** = voxels in components touching any face of the analysed volume / `N`. The boundary is user-defined; report the ROI.
- **Isolated porosity** = total porosity minus surface-connected porosity.
- **Connected/isolated ratio (C/I)** = surface-connected pore volume / isolated pore volume. Yu et al. (2018) highlight C/I as a treatment-sensitive indicator; total porosity and C/I jointly describe a balanced pore environment.
- **Connection probability (CP)** = `sum(V_i^2) / (sum V_i)^2`, where `V_i` is each pore-component volume. A dominant connected cluster raises CP; many equally sized disconnected pores lower it. This follows the connection-probability metric described by Ding et al. (2025).
- **Mean pore diameter (distance-transform proxy)** = mean of `2 * EDT(pore voxel) * spacing`. This is a robust 3-D morphological size summary, not a substitute for calibrated throat diameters from max-ball PNM software.
- **Surface-area density** = face transitions between pore and non-pore × voxel face area / analysed volume.
- **Skeleton graph** = 26-neighbour adjacency of the skeleton of the surface-connected mask; voxels with degree not equal to 2 are retained as nodes and degree-2 chains are contracted into weighted throats. **Cycle rank** = `E - V + C`, the number of independent loops.

## Published anchors

- **Ding et al. (2025)**, *Communications Earth & Environment* 6, 648, `doi:10.1038/s43247-025-02648-9`: five long-term fertilization experiments; CT macropore porosity, pore-size classes, distance to pores, surface-area density, and connection probability. This project reproduces Figure 1 and Table 1 summaries without claiming access to the original replicate spreadsheet.
- **Yu et al. (2018)**, *European Journal of Soil Science* 69, 290–302, `doi:10.1111/ejss.12513`: paddy-soil macroaggregates under CK, NPK, straw, manure, and combinations; synchrotron CT plus pore-network model. Reported pattern: NPK reduced C/I and network complexity; manure/straw amendments improved connectivity. The deterministic phantoms encode this qualitative pattern for workflow validation only.

Use production PNM tools when physical radii, coordination-number distributions, capillary pressure, permeability, or flow simulation are required. The compact graph here is intended for transparent, auditable treatment screening and teaching.
