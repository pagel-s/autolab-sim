# Semiconductor calibration: what is known

The current physical benchmark is a synthetic contact fixture. Source-code parameters are useful evidence, but are not a substitute for the measurement CSV's camera-to-robot registration.

The [authors' training script at revision 47e4fae](https://github.com/PV-Lab/SDCNN/blob/47e4fae4a4fc95e2f7dd84c16e896c3d17e99aba/training/training.py) specifies `px_to_mm = 0.117`, `probe_stroke_mm = 4.5` (commented as probe width), and `max_angle = 44.0`. The analysis utilities interpret predicted angles in degrees. These values describe the released training/visualization pipeline; their applicability to every row of `Photocurrent_gains_MAPbBrI.csv` has not been established.

The [paper's supplementary calibration procedure](https://arxiv.org/html/2411.09892v1) describes image-to-robot coordinate pairs, a correction mesh from 15 pairs, and a pivot-offset transformation requiring the measured arm length. The paper also specifies dark and illuminated voltage sweeps for electrical acquisition. The current importer has not recovered the corresponding calibration matrices, mesh, pivot length or raw sweeps for the selected CSV records.

Consequently, converting all CSV coordinates using 0.117 mm/pixel would be an unsupported assumption. Keep source coordinates intact in the provider. The physical backend deliberately maps each selected film into an 8 mm square on a synthetic circular disc; it uses an alternative, manufacturer-sourced soft-tip spacing of 1.27 mm. It is not a geometric reconstruction of the paper's robot or films.

To replace the proxy: establish the CSV coordinate frame and pixel crop offsets, obtain matching film masks, recover the registration/correction mesh and probe pivot geometry, then validate multiple known coordinate pairs and boundary contacts. Raw I/V traces are additionally required for an electrical-response benchmark. Do not infer any of these from successful rigid-body contacts.
