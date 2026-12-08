import argparse
import json
import sys
from . import __version__


def _model(args):
    if args.model_dir:
        from .gpt2 import PinnedGPT2
        return PinnedGPT2(args.model_dir)
    from .reference import TinyTransformer
    return TinyTransformer(args.seed)


class ArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        if not any(name in self.prog.split() or sys.argv[1:2] == [name] for name in ('artifact-verify', 'verify', 'report')):
            return super().error(message)
        self.print_usage(sys.stderr)
        self.exit(4, f'{self.prog}: error: {message}\n')


def main():
    parser = ArgumentParser(prog='stateabi', description='Experimental StateABI starter')
    parser.add_argument('--version', action='version', version=__version__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('demo', help='Run synthetic in-memory numerical experiment')
    schema_parser = sub.add_parser('schema', help='Export versioned metadata JSON Schemas')
    schema_parser.add_argument('--out', required=True, help='Destination directory')
    artifact_parser = sub.add_parser('artifact-inspect', help='Validate and inspect a local state artifact')
    artifact_parser.add_argument('--path', required=True, help='Artifact directory')
    identity_parser = sub.add_parser('fingerprint', help='Measure the local reference producer identity')
    identity_parser.add_argument('--seed', type=int, default=42)
    identity_parser.add_argument('--lock', help='Native hash-pinned dependency lock')
    identity_parser.add_argument('--model-dir', help='Verified local pinned GPT-2 directory')
    verify_parser = sub.add_parser('artifact-verify', help='Run identity-gated synthetic numerical diagnostics')
    verify_parser.add_argument('--path', required=True)
    verify_parser.add_argument('--prefix', type=int, nargs='+', required=True)
    verify_parser.add_argument('--continuation', type=int, nargs='+', required=True)
    verify_parser.add_argument('--tolerance', type=float, required=True)
    verify_parser.add_argument('--kl-limit', type=float, required=True)
    verify_parser.add_argument('--clean-repeat-count', type=int, default=2)
    verify_parser.add_argument('--protocol', choices=['continuation', 'first-token-boundary'], default='continuation')
    verify_parser.add_argument('--seed', type=int, default=42)
    verify_parser.add_argument('--threads', type=int, help='Must match capture execution settings')
    verify_parser.add_argument('--lock', help='Native hash-pinned dependency lock')
    verify_parser.add_argument('--model-dir', help='Verified local pinned GPT-2 directory')
    policy_parser = sub.add_parser('verify', help='Execute one policy-bound case and commit an immutable report')
    policy_parser.add_argument('--state', required=True)
    policy_parser.add_argument('--case', required=True)
    policy_parser.add_argument('--policy', required=True)
    policy_parser.add_argument('--out', required=True, help='New report directory (never overwritten)')
    policy_parser.add_argument('--seed', type=int, default=42)
    policy_parser.add_argument('--threads', type=int)
    policy_parser.add_argument('--lock')
    policy_parser.add_argument('--model-dir', help='Verified local pinned GPT-2 directory')
    report_parser = sub.add_parser('report', help='Validate and read a historical immutable report')
    report_parser.add_argument('--input', required=True)
    report_parser.add_argument('--format', choices=['json'], default='json')
    args = parser.parse_args()
    if args.command == 'report':
        from .reports import load_report
        try:
            bundle = load_report(args.input)
        except (ValueError, OSError, TypeError, KeyError):
            print(json.dumps({'valid': False, 'reason': 'E_EVIDENCE'}))
            return 3
        print(bundle.report.model_dump_json(indent=2))
        return 0  # Successful historical inspection, not current qualification.
    if args.command == 'verify':
        import torch
        from pathlib import Path
        from .fingerprint import IdentityError
        from .policy import load_policy, load_case
        from .qualification import run_suite
        from .reference import TinyTransformer
        from .reports import ReportBundle, write_report
        previous_threads = torch.get_num_threads()
        try:
            policy, case = load_policy(args.policy), load_case(args.case)
            if args.threads is not None:
                if not 1 <= args.threads <= 256:
                    raise ValueError('Invalid thread count')
                torch.set_num_threads(args.threads)
            if Path(args.out).exists() or Path(args.out).is_symlink():
                raise FileExistsError('Report already exists')
            context, observations, report = run_suite(_model(args), [case],
                {case.test_id: args.state}, policy, dependency_lock=args.lock)
            write_report(args.out, ReportBundle(policy, context, observations, report))
        except IdentityError as error:
            print(json.dumps({'verdict': error.verdict, 'reason': error.code, 'committed': False}))
            return 3 if error.verdict == 'inconclusive' else 2
        except OSError:
            print(json.dumps({'verdict': 'inconclusive', 'reason': 'E_IO', 'committed': False}))
            return 3
        except ValueError:
            print(json.dumps({'verdict': 'inconclusive', 'reason': 'E_CONFIG', 'committed': False}))
            return 4
        except Exception:
            print(json.dumps({'verdict': 'inconclusive', 'reason': 'E_INTERNAL', 'committed': False}))
            return 5
        finally:
            if torch.get_num_threads() != previous_threads:
                torch.set_num_threads(previous_threads)
        print(report.model_dump_json(indent=2))
        return {'qualified': 0, 'rejected': 2, 'inconclusive': 3}[report.verdict]
    if args.command == 'artifact-verify':
        import torch
        from .harness import verify_artifact
        from .reference import TinyTransformer
        previous_threads = torch.get_num_threads()
        try:
            if args.threads is not None:
                if not 1 <= args.threads <= 256:
                    raise ValueError('Expected 1–256 threads')
                torch.set_num_threads(args.threads)
            result = verify_artifact(_model(args), args.path, args.prefix,
                                     args.continuation, tolerance=args.tolerance, kl_limit=args.kl_limit,
                                     clean_repeat_count=args.clean_repeat_count, protocol=args.protocol,
                                     dependency_lock=args.lock)
        except ValueError:
            print(json.dumps({'verdict': 'inconclusive', 'reason': 'E_CONFIG'}))
            return 4
        except Exception:
            print(json.dumps({'verdict': 'inconclusive', 'reason': 'E_INTERNAL'}))
            return 5
        finally:
            if torch.get_num_threads() != previous_threads:
                torch.set_num_threads(previous_threads)
        print(json.dumps(result, indent=2, allow_nan=False))
        return {'qualified': 0, 'rejected': 2, 'inconclusive': 3}[result['verdict']]
    if args.command == 'fingerprint':
        from .fingerprint import IdentityError, fingerprint_producer
        from .reference import TinyTransformer
        try:
            fingerprint = fingerprint_producer(_model(args), dependency_lock=args.lock)
        except IdentityError as error:
            print(json.dumps({'verdict': error.verdict, 'reason': error.code, 'error': str(error)}))
            return 3 if error.verdict == 'inconclusive' else 2
        except (ValueError, OSError, ImportError):
            print(json.dumps({'verdict': 'inconclusive', 'reason': 'E_CONFIG'}))
            return 4
        print(fingerprint.model_dump_json(indent=2))
        return 0
    if args.command == 'demo':
        from .demo import run_demo
        result = run_demo()
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0 if result['expected_outcomes_met'] else 1
    if args.command == 'schema':
        from .schemas import SCHEMA_VERSION, export_schemas
        paths = export_schemas(args.out)
        print(json.dumps({'schema_version': SCHEMA_VERSION,
                          'exported': [str(path) for path in paths]}, indent=2))
        return 0
    if args.command == 'artifact-inspect':
        from .artifacts import load_artifact
        try:
            artifact = load_artifact(args.path)
        except (OSError, ValueError) as error:
            print(json.dumps({'valid': False, 'error': str(error)}, indent=2))
            return 1
        manifest = artifact.manifest
        print(json.dumps({
            'valid': True,
            'schema_version': manifest.schema_version,
            'manifest_id': manifest.manifest_id,
            'state_type': manifest.state_type,
            'prefix_length': manifest.prefix_length,
            'layer_count': manifest.layer_count,
            'kv_heads': manifest.kv_heads,
            'head_dim': manifest.head_dim,
            'payload_bytes': manifest.payload_bytes,
            'producer_identity_available': artifact.producer is not None,
        }, indent=2, allow_nan=False))
        return 0
