"""What FigForge hands to HardMouse: one gel image and the label rows that belong to it.

Sending is one image at a time. Label rows of other images, text hidden under merged
cells, and text that belongs to a different row are never included, and the exact
lanes are shown to the person before anything is sent.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from figforge.models import CanvasState, LabelRowState


@dataclass(frozen=True)
class HandOff:
    image_id: str
    rows: list[dict]          # [{"rowId", "name", "cells": [str, ...]}]
    lanes: int
    notes: list[str]          # things the person should know before confirming


def single_image_state(state: CanvasState, image_id: str) -> CanvasState:
    """The canvas reduced to one image with its own lane grid and label rows."""
    image = next((i for i in state.images if i.image_id == image_id), None)
    if image is None:
        raise ValueError("That image is no longer on the canvas.")
    return replace(
        state,
        images=(image,),
        template_frame=None,
        lane_grids=tuple(g for g in state.lane_grids if g.image_id == image_id),
        label_rows=tuple(r for r in state.label_rows if r.image_id == image_id),
    )


def label_rows_for_image(state: CanvasState, image_id: str) -> HandOff:
    rows_here: dict[str, LabelRowState] = {r.row_id: r for r in state.label_rows if r.image_id == image_id}
    out: list[dict] = []
    notes: list[str] = []
    for row in rows_here.values():
        cells: list[str] = []
        for index, cell in enumerate(row.cells):
            if cell.merged_into is None:
                cells.append(cell.text or "")
                continue
            # A cell covered by a merge shows its anchor's label; its own text is hidden and is never sent.
            anchor_row = rows_here.get(cell.merged_into_row or row.row_id)
            if anchor_row is row and 0 <= cell.merged_into < len(row.cells):
                cells.append(row.cells[cell.merged_into].text or "")
                notes.append(f'"{row.name}": lane {index + 1} is covered by a merged label and gets its text.')
            else:
                # covered from another row: the text belongs to that row's field, not this one
                cells.append("")
                notes.append(f'"{row.name}": lane {index + 1} is covered by a label from another row, so it is left empty.')
        out.append({"rowId": row.row_id, "name": row.name, "cells": cells})
    lanes = max((len(r["cells"]) for r in out), default=0)
    return HandOff(image_id=image_id, rows=out, lanes=lanes, notes=list(dict.fromkeys(notes)))
