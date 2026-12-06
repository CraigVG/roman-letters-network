# Wave 30 addendum — Six resolved English fields

The addendum imports the six held wave 29 passages for Fortunatus (L9496 and L9504), Cicero (L11999 and L12115), and Procopius of Gaza (L14641 and L14670). The resolution and payload were pinned to Discovery commit `dd6d1beb4837260717ef78f62bd1849baa256686`. All 18 guards for the references, originals and existing English matched the deployed initial wave 30 catalogue. Every exact span and every supplied field and sequential SHA-256 matched.

Starting from `7dca8d44ba58faa51443c5dcdb01da4cfa0d3fd9`, run:

```sh
p=data/source_maps/import_wave30/resolutions
python3 -B "$p/prepare.py" ~/discovery/directions/017-roman-letters-quality-audit/import-wave29/conflicts /path/to/initial-wave30/data/roman_letters.db
python3 -B data/source_maps/import_wave28/apply_wave28.py --packet "$p" --root /path/to/checkout
```

Adding `--rollback` to the second command restores initial wave 30, including its Hormisdas corrections. Rehearsal changed six records in each direction, and zero on each repeat. A stale field stopped replay. An injected error on the final write restored all six previous values. Full-table comparison found exactly six changed modern English fields. The validator returned zero errors, 4,390 warnings and 14 reviewed false positives before and after.

## Publication

Content commit `94f6acd4f3ee1ae827d575553722292a1a96f44f` passed the Node 22.23.5 build. All 18,153 previous route indexes remain and the export contains 18,153. Both initial wave 30 backups matched their 32,410-file manifest. After rsync every one of the 32,411 files in each root matched the new export. All 142 post-deployment HTTPS checks passed, including all six resolutions and all 65 reviewed Hormisdas letters on both domains. [Deployment evidence](deployment.json)
