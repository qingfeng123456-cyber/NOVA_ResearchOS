"""NOVA ResearchOS command dispatcher; business logic lives under ``nova``."""

from __future__ import annotations

import argparse
from collections.abc import Sequence


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nova", description="NOVA ResearchOS")
    sub = parser.add_subparsers(dest="command", required=True)

    doctor = sub.add_parser("doctor", help="inspect Python, SDK, dependencies and credentials")
    doctor.add_argument("--sdk", action="store_true")
    doctor.add_argument("--model", action="store_true")
    doctor.add_argument("--team", action="store_true")

    serve = sub.add_parser("serve", help="start the Research Mission Control API and web UI")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", default=8000, type=int)

    demo = sub.add_parser("demo", help="run one reproducible research mission")
    demo.add_argument("--task", choices=("lit", "experiment", "idea"), default="lit")
    demo.add_argument("--case")
    demo.add_argument("--mode", choices=("fixture", "mock", "live"), default="fixture")
    demo.add_argument("--policy", default="production")
    demo.add_argument("--collaboration", choices=("auto", "static", "risk", "always", "never"), default="auto")
    demo.add_argument("--review-threshold", type=float, default=0.6)

    benchmark = sub.add_parser("benchmark", help="run a benchmark split")
    benchmark.add_argument("--split", choices=("train", "dev", "validation", "test"), default="test")
    benchmark.add_argument("--policy", default="baseline")
    benchmark.add_argument("--repeat", type=int, default=1)
    benchmark.add_argument("--output")
    benchmark.add_argument("--collaboration", choices=("auto", "static", "risk", "always", "never"), default="auto")
    benchmark.add_argument("--review-threshold", type=float, default=0.6)
    benchmark.add_argument("--task-kind", choices=("lit_audit", "exp_doctor", "idea_forge"))

    evolve = sub.add_parser("evolve", help="create and independently validate strategy candidates")
    evolve.add_argument("--epochs", type=int, default=1)
    evolve.add_argument("--train-split", default="train")
    evolve.add_argument("--dev-split", default="dev")
    evolve.add_argument("--validation-split", default="validation")

    collaboration = sub.add_parser("collaboration-study", help="train and gate an evidence-risk collaboration candidate")
    collaboration.add_argument("--parent", default="production")
    collaboration.add_argument("--epoch", type=int, default=1)

    compare = sub.add_parser("compare", help="paired baseline/evolved comparison")
    compare.add_argument("--baseline", default="v0")
    compare.add_argument("--candidate", default="production")
    compare.add_argument("--split", default="test")

    perf = sub.add_parser("perf", help="measure cold-start and warm mission performance")
    perf.add_argument("--repeat", type=int, default=2)

    sub.add_parser("export", help="export a reproducibility bundle")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "doctor":
        from nova.cli.doctor import run_doctor

        run_doctor(sdk=args.sdk, model=args.model, team=args.team)
        return 0
    if args.command == "serve":
        from nova.cli.run import serve

        return serve(args.host, args.port)
    if args.command == "demo":
        from nova.cli.run import demo

        return demo(args.task, args.case, args.mode, args.policy, args.collaboration, args.review_threshold)
    if args.command == "benchmark":
        from nova.cli.benchmark import run_benchmark

        return run_benchmark(
            args.split, args.policy, args.repeat, args.output, args.collaboration, args.review_threshold, args.task_kind
        )
    if args.command == "evolve":
        from nova.cli.evolve import run_evolution

        return run_evolution(args.epochs, args.train_split, args.dev_split, args.validation_split)
    if args.command == "collaboration-study":
        import json

        from nova.evolution.collaboration_study import CollaborationStudy

        print(json.dumps(CollaborationStudy().run(parent=args.parent, epoch=args.epoch), ensure_ascii=False, indent=2))
        return 0
    if args.command == "compare":
        from nova.cli.benchmark import compare

        return compare(args.baseline, args.candidate, args.split)
    if args.command == "perf":
        from nova.cli.performance import run_performance

        return run_performance(args.repeat)
    if args.command == "export":
        from nova.cli.export import export_bundle

        return export_bundle()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
