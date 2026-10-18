# Reference basis and adaptations

## Materials: robotic mechanical testing

Source: Gongora et al. (2020), [BEAR](https://pmc.ncbi.nlm.nih.gov/articles/PMC7148087/), DOI 10.1126/sciadv.aaz1708. The published cell combines printing, UR5e handling, weighing and compression, and stores mass and force–displacement results. Our first episode begins with prepared specimens and preserves weighing before testing and sample/result association. Printing and optimisation are future workflow nodes. The source's complex material deformation is not reproduced by rigid-body simulation.

Geometry reference: [Instron 5960 support manual](https://www.instron.com/-/media/literature-library/manuals/5960-dual-column-table-frames-system-support.pdf?la=en), table 2-5: envelope 779 × 725 × 1634 mm. Original unbranded twin-column geometry follows this envelope. Platen dimensions, control panel, small specimen dimensions, balance envelope and fixtures are our design assumptions. Crossed-column specimens are simplified solid columns, not faithful hollow-column replicas. Mechanical energy must come from a sourced curve or explicitly marked synthetic debug data; collision forces are not a toughness measurement.

## Biology: cell-free expression assay logistics

Source: [Large scale active-learning-guided exploration for in vitro protein production optimization](https://www.nature.com/articles/s41467-020-15798-5), DOI 10.1038/s41467-020-15798-5. Methods specify 384-well plates, 10.5 μL reactions at 30°C, and top fluorescence readings without a lid. They name an Infinite MF500 reader and Echo550 liquid handler. Our prepared-plate episode omits reagent production/dispensing. The separate automated incubator and carrier are adaptations. The 5-hour duration in the config is provisional, not a verified paper parameter. Wavelength settings are transcribed as nm; the article prints “nM”. Replicate and control associations must survive transport.

Hardware references:
- [Tecan multimode-reader family](https://www.tecan.com/infinite-product-line): device category reference; our 480 × 480 × 355 mm reader is an assumed enclosure, not an MF500 dimensional replica.
- [Cytomat operating instructions](https://apps.thermofisher.com/apps/lahr/LA_Online_Help_Resource/en-us/Content/Resources/Third-Party/Storage/UG%20Cytomat2C.pdf), section 5.8: automated gate, transfer station and occupancy sensor. Our 460 × 490 × 820 mm single-position incubator simplifies this mechanism; no internal plate stacker is simulated yet.
- [Nunc optical-bottom plate drawing](https://documents.thermofisher.com/TFS-Assets/LCD/brochures/D10948.pdf): 14.4 mm plate height and well geometry reference. Standard-format footprint and 4.5 mm pitch are design inputs, to verify against the selected purchased plate before any real-robot use. The carrier adds a 45 mm grasp tab for Panda fingers and remains open above wells. Reader clearance and optical compatibility are unverified.

## Fidelity and redistribution

All lab geometry is generated here and contains no company labels. Reference documents are linked, not redistributed. Masses and friction are estimates; inertia is left for the physics engine to derive from collision shapes and mass. Render geometry and collision flags are separable. The current models are engineering prototypes, not photorealistic or calibrated digital twins. Vendor robot assets retain their own licences and are not copied into our asset library.

## Materials record adapter (2026-10-18)

The [authors' data page](https://www.kablab.org/data) links the Crossed Barrel Dataset. `scripts/recorded_materials.py` now reads its parameter table and raw curves directly from the locally downloaded archive. The selected record, units, hashes, handling-proxy limitation and reproducible commands are documented in [the materials episode guide](materials-episode.md). The balance geometry is now explicitly configured without a draft shield for robotic access; this is an automation design assumption, not a manufacturer's validated balance configuration.
