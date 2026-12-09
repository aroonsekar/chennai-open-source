"""Resume isolated southern-band acquisition/audits using a stable south-NN id.
Historical helper names retain their default south-02 behavior. No command here
installs candidate files in the accepted runtime or edits the master boundary.
"""
import argparse
import re
from pipeline_scope import ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['acquire', 'prepare', 'references', 'stage-checks', 'optional-overlaps'])
    parser.add_argument('identifier')
    args = parser.parse_args()
    if not re.fullmatch(r'south-[0-9]{2}', args.identifier):
        parser.error('Use a stable south-NN identifier')
    root = ROOT / 'data/chennai/expansion' / args.identifier
    if args.stage == 'acquire':
        from extract_boundary_halo import acquire
        acquire(root / 'proposal.json', root / 'source', expected_area_km2=None)
    elif args.stage == 'prepare':
        from prepare_boundary_halo import prepare
        from close_south02_render_scope import main as close
        prepare(args.identifier, root / 'proposal.json')
        close(args.identifier)
    elif args.stage == 'references':
        from audit_south02 import main as audit
        audit(args.identifier)
    elif args.stage == 'stage-checks':
        from stage_south02_checks import main as stage
        stage(args.identifier)
    elif args.stage == 'optional-overlaps':
        from audit_south02_optional_layer import main as overlaps
        (root / 'profiles').mkdir(exist_ok=True)
        overlaps(args.identifier)


if __name__ == '__main__':
    main()
