# A3 8L — high detail asset

The game uses the original procedural body until a validated body.glb is installed. No third-party model is bundled yet.

## Candidates (license to confirm on original download)
- Merc_TV, Audi A3 8L MK1 1999-2006: https://sketchfab.com/3d-models/audi-a3-8l-mk1-1999-2006-92ad1307f3d045d181ee9d9d940d2814
- Merc_TV, audi A3/S3 8L: https://sketchfab.com/3d-models/audi-a3s3-8l-d797c53493854d6db4d4985f3ab0785e
- Catalog lists CC BY; confirm license and provenance before redistribution, preserve attribution. Trademark rights are separate.
- Official download requires user login. Use authorized downloadable GLB/GLTF, not viewer extraction.

## Blender preparation
- Confirm origin between axles, meters, front towards -Z in Godot, ground at Y=0, wheelbase 2.51 m.
- Remove wheels from the body export, including tires and rims; the simulation animates its own wheels.
- Assign explicit separate surface materials named TL_PAINT, TL_GLASS, TL_HEAD, TL_TAIL. Keep other materials as authored. Do not select parts by color.
- Preserve UVs and textures; paint and glass use shared override materials. Ensure named surfaces are homogeneous within each group. Export body.glb with embedded textures.
- Check scale, alignment, triangle count, mobile performance and appearance before release. Record author, source link, exact license and changes.
- Put body.glb here; Godot imports it and the loader automatically validates material groups. If missing or invalid the procedural car remains available.
