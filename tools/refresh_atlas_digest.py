#!/usr/bin/env python3
"""Check the donor search inputs after an atlas update."""

from overlay_donor_scan import ATLAS, REPORT, atlas_metadata, load_json


if __name__ == "__main__":
    if load_json(REPORT).get("atlas") != atlas_metadata(load_json(ATLAS)):
        raise SystemExit("Donor search inputs changed. Run gmake overlay-donors-write.")
    print("Donor search inputs are current.")
