"""One gel image at a time, with only its own, visible label text (audit F1)."""

from figforge.hardmouse import label_rows_for_image, single_image_state
from figforge.models import CanvasState


def image(image_id):
    return {"image_id": image_id, "asset_id": "a" + image_id, "filename": f"{image_id}.png", "source_url": "/s", "display_url": "/d",
            "original_width": 100, "original_height": 50, "x": 0, "y": 0, "width": 100, "height": 50}


def row(row_id, image_id, name, cells):
    return {"row_id": row_id, "image_id": image_id, "name": name, "position": "below", "height": 30, "cells": cells}


def state(images, grids, rows):
    return CanvasState.from_mapping({"schema_version": 10, "canvas": {"width": 400, "height": 200}, "images": images, "lane_grids": grids, "label_rows": rows})


def test_each_image_sends_only_its_own_rows():
    s = state([image("i1"), image("i2")], [],
              [row("r1", "i1", "Mouse", [{"text": "Rm"}, {"text": "Lf"}]), row("r2", "i2", "Mouse", [{"text": "Zz"}, {"text": "Yy"}])])
    one, two = label_rows_for_image(s, "i1"), label_rows_for_image(s, "i2")
    assert [r["cells"] for r in one.rows] == [["Rm", "Lf"]] and [r["cells"] for r in two.rows] == [["Zz", "Yy"]]
    assert [i.image_id for i in single_image_state(s, "i2").images] == ["i2"]
    assert [r.image_id for r in single_image_state(s, "i2").label_rows] == ["i2"]


def test_covered_cells_never_send_their_hidden_text():
    cells = [{"text": "Het", "colspan": 2}, {"text": "HIDDEN", "merged_into": 0}, {"text": "WT"}]
    s = state([image("i1")], [], [row("g", "i1", "Genotype", cells)])
    h = label_rows_for_image(s, "i1")
    assert h.rows[0]["cells"] == ["Het", "Het", "WT"] and "HIDDEN" not in str(h.rows)
    assert any("merged" in n for n in h.notes)


def test_a_cell_covered_from_another_row_is_left_empty():
    top = [{"text": "Rm", "rowspan": 2}, {"text": "Lf"}]
    low = [{"text": "STALE", "merged_into": 0, "merged_into_row": "m"}, {"text": "het"}]
    s = state([image("i1")], [], [row("m", "i1", "Mouse", top), row("g", "i1", "Genotype", low)])
    h = label_rows_for_image(s, "i1")
    geno = next(r for r in h.rows if r["name"] == "Genotype")
    assert geno["cells"] == ["", "het"]


def test_a_single_image_state_can_be_exported(tmp_path):
    from test_export import export_fixture
    from figforge.export import render_figure

    store, asset, state = export_fixture(tmp_path)
    only = single_image_state(state, state.images[0].image_id)
    assert render_figure(only, (asset,), store, dpi=300, trim_to_content=True).size[0] > 0
