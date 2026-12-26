# Visual diagnostics

The color review compares the visible color of related parts within each frame. It answers a question such as whether one part is closer to its trim or to a surrounding surface. It works with different cameras because the comparison takes place inside each frame.

## Run a color review

Use Ruby and ImageMagick 7. Export the frame and binary PNG masks. Mark the reference masks in the authoring view. For renders, use the visible geometry masks from the Blender camera. Leave seams, reflections and partially covered pixels out of a mask when they would distort the comparison.

```sh
ruby tools/visual/color_regions.rb --manifest COLOR_REVIEW_INPUT.json --out COLOR_REVIEW_REPORT.json
ruby tools/visual/color_regions/test_color_regions.rb
```

The version 1 input has `frames`, `relationships` and `nearest`. Frame names and region IDs come from the job. A frame's `image` and each entry in `masks` have a path relative to the manifest and the SHA-256 of that file. A relationship names two regions. The nearest check names a subject and at least two candidates. Each mask uses the dimensions of its own frame. Regions in the same frame are exclusive.

Read `delta_e76` as a difference between the median CIE Lab colors of two visible regions. The nearest result says which region is closer within this frame. Set `nearest.reference_frame` to flag frames with a different closest region. A tie yields an indeterminate comparison. Light and wear can change apparent color. Check the overlays and the editable material assignments before accepting a result.

## Find the code

| File | Responsibility |
| --- | --- |
| `color_regions.rb` | Read CLI options, run the review and write the JSON report. |
| `color_regions/inputs.rb` | Check and decode the manifest, frame and mask inputs. |
| `color_regions/analysis.rb` | Calculate color statistics and rank regions using decoded inputs. |
| `color_regions/test_color_regions.rb` | Exercise color calculations, invalid inputs and the CLI. |

Add or change a region through the input manifest. Keep image decoding in the input layer and color comparisons in the analysis layer. Include the frame, region and file in input errors when available. Run the synthetic tests and repeat the real fixture when changing the analysis.

## Extract a reference part for material measurements

Select the visible shape on the original image, then inspect the contour against the original pixels. A box can initialize selection. Use a foreground/background prompt or anchor points to propose a mask, then correct weak edges, seams and holes. The local `image-mask` editor supports GrabCut, contour edits and overlay review. In the review, identify any ambiguously visible boundary before using its colors.

Export the verified contour as a binary PNG mask in the original image coordinates. The export accepts a version 1 JSON manifest with an `image` and a `mask`, each specified by `path` and `sha256`. Provide an 8-bit PNG source and a mask with identical dimensions.

```sh
ruby tools/visual/reference_cutout.rb --manifest CUTOUT_INPUT.json --out NEW_DIR
ruby tools/visual/reference_cutout/test_reference_cutout.rb
```

The output contains the lossless RGBA cutout, a matching binary mask and a receipt with the source rectangle and hashes. The tool checks the output alpha and preserves selected source RGB pixels. Use the cropped mask for sampling. Use the rectangle in the receipt to return cell coordinates to the original image. Save the original, review overlay, approved mask and receipt together.

### Залутать материалы!

Пакетная вырезка, проекция, запекание и сравнение карты на меше собраны в [одном процессе](reference_materials/README.md).

### Propose a mask with SAM 2.1 on a Mac

Use this optional path to start a contour on macOS with Apple silicon. One shared local service per macOS user runs the Core ML model. Model files stay in the working directory outside the checkout. The fetch command verifies the pinned revision and file hashes before installing or reusing the files.

```sh
mkdir -p "$SAM_WORK/bin"
ruby tools/visual/reference_segmentation/fetch_models.rb "$SAM_WORK/models"
swiftc -O tools/visual/reference_segmentation/coreml/*.swift -o "$SAM_WORK/bin/sam21_mask"
sh tools/visual/reference_segmentation/coreml/test_cli.sh "$SAM_WORK/bin/sam21_mask"
ruby tools/visual/reference_segmentation/sam21.rb configure \
  --worker "$SAM_WORK/bin/sam21_mask" --models "$SAM_WORK/models"
```

Run the setup once for this Mac user. Every pipeline submits jobs to the same service through its private Unix socket.

```sh
ruby tools/visual/reference_segmentation/sam21.rb mask \
  --image "$SOURCE_PNG" --prompts "$POINTS_JSON" --out "$REVIEW_DIR/proposal"
```

The service loads one worker on demand, serves requests sequentially and caches the encoding of one image. After two minutes without a mask request it unloads the model and exits. Request `status` to see the active worker PID and `stop` to shut it down when needed. Those commands can run without loading the model.

Use a source PNG with its intended orientation. Points use pixel coordinates from the top left of that image. Set label 1 inside the part and label 0 on surrounding surfaces to exclude. A job may use a lossless reference crop. Record its origin so the approved mask can be mapped to the original.

```json
{"schema":1,"points":[{"x":59,"y":21,"label":1},{"x":43,"y":24,"label":0}]}
```

Review `mask.png` against the input image. The receipt pins the model files, prompt and source and reports the model score, worker PID, cache use and timings. Treat the score as a property of the proposal. Import the PNG mask in the local mask editor, fix weak edges and pass the reviewed mask to the cutout command above. Sampling starts after contour review.

Save confirmed contours for [SAM 2.1 fine-tuning](reference_segmentation/FINETUNING.md). Use its rules to prepare a dataset and review a new checkpoint.

## Character Studio

Use the [Character Studio](character_studio/README.md) to check movement and object contact in the existing Godot project. The rig, actions and reference come from the character profile.
