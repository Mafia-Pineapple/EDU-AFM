# Iteration 10: 3D topology study

![Iteration 10: 3D topology study](preview.png)

*Model render. Grey and pink are printed parts; the rest are bought parts or stand-ins.*

The column of iteration 4 optimised in three dimensions instead of on its side profile, with the same loads and the same plastic budget, to see what a full 3D method would add.

## Bought parts

Not applicable.

## Analysis

| Column | Front-to-back | Sideways | Vertical |
|---|---|---|---|
| Iteration 2 (no bracing) | 0.11 N/µm | 0.71 N/µm | 6.3 N/µm |
| Iteration 4 (2D optimised, extruded) | 1.98 N/µm | 1.47 N/µm | 9.5 N/µm |
| Iteration 10 (3D optimised) | 1.96 N/µm | 2.13 N/µm | 10.3 N/µm |

All three evaluated on the same 3 mm voxel grid, so they compare with each other but not with the tables in other folders.

## Notes and limits

- **There is no STEP file for this iteration.** The result is a triangle mesh, not a solid model, and it is a study, not a part to print.
- It matches the 2D result front-to-back and is stiffer sideways, which the 2D method cannot address.
- It did not produce a lattice: it wrapped the column in thin closed walls, making a hollow box. That is a known outcome, since closed plates are stiffer than open trusses.
- The closed cavity cannot be reached to remove supports, so the shape is not practical to print as it stands.

<!-- pictures:start -->
## More pictures

Model renders from every saved view. Nothing shown has been printed or built.

|   |   |
|---|---|
| ![Front left](pictures/front_left.jpg)<br>*Front left* | ![Rear left](pictures/rear_left.jpg)<br>*Rear left* |
| ![Rear right](pictures/rear_right.jpg)<br>*Rear right* | ![Side](pictures/side.jpg)<br>*Side* |

![3D topology optimisation: the density field it converged to](pictures/topopt3d.png)

*3D topology optimisation: the density field it converged to. The analysis is a comparison between designs, not a prediction.*
<!-- pictures:end -->

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
