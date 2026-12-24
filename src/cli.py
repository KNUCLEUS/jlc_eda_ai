import argparse
import json
from pathlib import Path

from src.explain.explain import explain
from src.parser.eprj3 import parse_eprj3
from src.parser.parser import parse_netlist


def load_target(target):
    path = Path(target)
    if not path.exists():
        raise FileNotFoundError(f"路径不存在: {path}")
    if path.is_dir() or path.suffix.lower() == ".eprj3":
        return parse_eprj3(path)
    if path.suffix.lower() == ".net":
        return parse_netlist(path)
    raise ValueError(f"不支持的输入类型: {path}（需要 .eprj3 工程目录或 .net 网表）")


def write_json(payload, out_path=None):
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if out_path:
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)


def main(argv=None):
    parser = argparse.ArgumentParser(description="从仿真到实物的硬件全流程 Agent CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("parse", "explain"):
        cmd = sub.add_parser(name)
        cmd.add_argument("target", help=".eprj3 工程目录/文件或 .net 网表")
        cmd.add_argument("--out", help="输出 JSON 路径；省略则打印到终端")
    args = parser.parse_args(argv)

    data = load_target(args.target)
    if args.command == "parse":
        payload = data
    else:
        result, graph = explain(data["components"])
        payload = {
            "source": data.get("source", args.target),
            "result": result,
            "graph": graph,
        }
    write_json(payload, args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())