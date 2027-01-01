# Journey production profile

[Editable recipe](profile.json) · [Direction and judgment](../STYLE.md) · [West baseline](../style.json) · [Journey production notes](PLAYBOOK.md)

The [Journey film](../archive/STATUS-HISTORY.md#journey) uses this realistic 3D profile over the preserved East to West baseline. The 22 private design records use the same settings. Match the book’s `profile` field to `design_profile_id` in the production recipe. Its own `id` identifies the production settings. Keep the earlier profile intact when changing the style.

## Carry into another series

- Keep one recognizable petal as the visual lead when the scale and setting change.
- Pace movement through clear place beats, natural pauses and a quiet landing. Give each arrival an independent gait and intention.
- Keep a spoken landmark or on-screen phrase readable when its cue arrives. Avoid competing title layers and keep optional captions separate.
- Let light and atmosphere belong to each place. Choose colours and shot lengths for each story.

## Editable production style

| Element | Current Journey recipe | Main controls |
| --- | --- | --- |
| Surface | Modeled and surveyed sets with local materials. Harbor, Liberty, Strip and arrivals are separate components. | [Liberty shader](../../../film/heart/journey/liberty/liberty.hpp), [Harbor renderer](../../../film/heart/journey/harbor/render.py), [Strip set](../../../film/heart/journey/strip/model.py), [arrival performance](../../../film/heart/journey/arrivals/performance.py) |
| Look | Scene grade, surface response, low-frequency weather, reflected light and glass are tuned separately. | [optics](../../../film/heart/journey/optics.py), [petal lighting](../../../film/heart/journey/fold.py), [route grade](../../../film/heart/route.py) |
| Type | Journey adds a central Heartlight line in Inter Display Light at 79 px, tracking 0.005, centered at (960, 542), frames 3221 through 3312. | [Heartlight source](../../../film/heart/journey/heartlight.py), [type registry](../type.json) |
| Lens | City focus adds up to 79 px between frames 1686 and 1712, with the near glass contribution eased down by 58% between 1694 and 1718. Arrival iris stays 8.55 output px. | [city optics](../../../film/heart/journey/optics.py), [fold camera](../../../film/heart/journey/fold.py), [fixed arrival lens](../../../film/heart/west/ending.py) |
| Effects | Petal pollen uses seed 60821, 109 scheduled emissions and at most nine simultaneous grains. Strip spray enters and leaves on its own frame gates. | [pollen](../../../film/heart/journey/pollen.py), [spray](../../../film/heart/journey/strip/spray.py) |
| Motion | Preserve subject-led camera continuity. The Strip curve is editable, and the 13 arrival figures have independently timed motion. | [Strip camera](../../../film/heart/journey/strip/camera.py), [arrival exposure](../../../film/heart/journey/arrivals/expose.py) |
| References | Use checked scene handoffs and the preserved West picture as a comparison. Keep private inputs and raw reference media out of this public record. | [Harbor](../../../film/heart/journey/harbor/HANDOFF.md), [Liberty](../../../film/heart/journey/liberty/HANDOFF.md), [Strip](../../../film/heart/journey/strip/HANDOFF.md), [arrivals](../../../film/heart/journey/arrivals/HANDOFF.md), [West](../../../film/heart/west/README.md) |

The exact controls are in `profile.json` and renderer source. In particular, `optics.FOCUS` and `optics.THROUGH` use frame numbers. Check the Heartlight line in context as well as on a single image.

## Turn off or compare one change

`strip.spray.apply(..., amount=0)` bypasses the spray and returns the input plate. For a zero-pollen comparison, skip the `pollen.expose` call. Here `amount=0` removes particle emission but still runs its image conversion. The weather and torch functions have no public amount argument, so bypass their calls in a separate comparison branch. To compare Heartlight off, return the matched West picture at the same film frame. Do not edit the baseline token values to make an A/B.

For a distinct visual language, start with [the blank style template](../templates/style.json), assign a new id and choose the continuity anchors you want to keep. Set surface, look, type, lens, effects and motion values in that new project. Compare an establishing image, a readable middle, a quiet close and one full motion range before applying the new direction more widely.

## Verification and reuse

Start with [the component playbook](PLAYBOOK.md) and [the Journey handoffs](../../../film/heart/journey/README.md). Review the [finished results](../archive/STATUS-HISTORY.md#journey). For a revision, run the same checks on its actual master and exported viewing files. Retain the old results with their matching edition.
