# Main paper with recorded episode storyboard

This revision keeps the proposal-aligned title and adds the user's selected actual-episode storyboard as Figure1 near the introduction. Four figures remain in the main paper. The previous search/design figure is retained unchanged as Supplementary FigureS1; it is not discarded. All aggregate numbers, tables, statistical scope and the three other main figures are unchanged.

The first registered host-failure core world and first GPR-ME cohort provide the example. Locations are schematic; failure/acquisition/transmission/delivery times, physical identities, credit states and the complete 16-task outcome are checked from retained records. No new experiment, simulation or training ran. The case shows continued service after failure and does not establish restored throughput, replication, role reassignment or comparative superiority.

Build with the existing audited-data builder, a new output path, `--source-dir manuscript/compact_storyboard_v3`, and `--figures figures/compact_storyboard_v4`; the aggregate results and detailed resource-census arguments remain unchanged from the previous paper. `supplement.tex` compiles with `OriginalFigureDir` pointing to `figures/compact_publication_v3` and the retained LNCS2.25 class. Portable sources include relative-path wrappers for both documents.

The figure can be regenerated from `data/manifests/episode_storyboard_v1.json` using `analysis/render_episode_storyboard_v1.py --evidence ... --evidence-sha256 ... --out NEW-DIRECTORY`, with its exact recorded SHA-256. This mode checks derived-data integrity and does not claim a fresh raw-data audit. Omitting `--evidence` rechecks the retained local raw service, message and ledger records before rendering. Every output directory is new; earlier attempts are preserved.

The final review/completion receipt binds the revised PDF, supplementary PDF, figure and portable source package. Original reviewed paper versions remain under `manuscript/compact/` and `manuscript/compact_title_v2/`. Nothing is submitted or pushed.
