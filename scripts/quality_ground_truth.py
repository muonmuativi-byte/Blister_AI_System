"""Validate and store one operator-reviewed REAL per-UID ground-truth record."""
import argparse
import json
from pathlib import Path

from vision.quality_ground_truth import save_ground_truth_record


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',required=True,type=Path,help='Operator-completed JSON record')
    parser.add_argument('--output',required=True,type=Path,help='New immutable reviewed JSON path')
    args=parser.parse_args(argv)
    value=json.loads(args.input.read_text(encoding='utf-8-sig'))
    result=save_ground_truth_record(args.output,value)
    print(json.dumps(dict(status='ACCEPTED_REAL_GROUND_TRUTH_RECORD',object_uid=result['object_uid'],
                          disposition=result['review_disposition'],quality_label=result['quality_label'])))
    return 0


if __name__=='__main__': raise SystemExit(main())
