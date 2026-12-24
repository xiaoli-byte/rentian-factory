"""Restore the static website ZIP from a checkout using only Python's standard library."""

import argparse
import hashlib
import json
import re
import tempfile
from pathlib import Path
from zipfile import BadZipFile, ZipFile

HERE = Path(__file__).resolve().parent
ASSET = re.compile(r"www/(?:(?:(?:en|zh)/)?index\.html|data/[a-zA-Z0-9_.-]+\.(?:bin|jpg)|(?:img|layout2)/[a-zA-Z0-9_.-]+\.jpg)")


def restore(folder, output, release):
    archive = release["archive"]
    if not re.fullmatch(r"rentian-site-[0-9-]+\.zip", archive):
        raise ValueError("部署包文件名错误")
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"目录已存在，请指定新目录，原文件已保留：{output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "release"
        stage.mkdir()
        digest = hashlib.sha256()
        with (stage / archive).open("xb") as out:
            for number in range(1, release["parts"] + 1):
                part = folder / f"{archive}.{number:03d}"
                data = part.read_bytes()
                digest.update(data)
                out.write(data)
        if digest.hexdigest() != release["sha256"]:
            raise ValueError("ZIP 的 SHA-256 不匹配，请检查分卷是否完整")

        with ZipFile(stage / archive) as package:
            names = package.namelist()
            if len(names) != release["files"] + 1 or len(names) != len(set(names)):
                raise ValueError("静态文件数量不符或存在重名文件")
            checksums = package.read("SHA256SUMS")
            expected = {}
            for line in checksums.decode("utf-8").splitlines():
                checksum, name = line.split("  ", 1)
                if not ASSET.fullmatch(name) or name in expected:
                    raise ValueError(f"校验清单包含重复或不允许的路径：{name}")
                expected[name] = checksum
            if set(names) != set(expected) | {"SHA256SUMS"} or "www/index.html" not in expected:
                raise ValueError("文件列表与校验清单不符")
            for name, checksum in expected.items():
                data = package.read(name)
                if hashlib.sha256(data).hexdigest() != checksum:
                    raise ValueError(f"文件校验失败：{name}")
                target = stage / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            (stage / "SHA256SUMS").write_bytes(checksums)
        marker = f'name="rentian-revision" content="{release["revision"]}"'
        if marker not in (stage / "www/index.html").read_text(encoding="utf-8"):
            raise ValueError("首页版本与发布记录不符")
        stage.rename(output)


def main():
    parser = argparse.ArgumentParser(description="还原三维静态包，核对 SHA-256 和首页版本后解压至新目录")
    parser.add_argument("output", type=Path, nargs="?", help="可选，指定一个尚不存在的输出目录")
    args = parser.parse_args()
    try:
        release = json.loads((HERE / "release.json").read_text(encoding="utf-8"))
        dest = args.output or HERE.parent / ".local" / Path(release["archive"]).stem
        restore(HERE, dest, release)
    except (OSError, ValueError, BadZipFile, KeyError) as exc:
        parser.exit(1, f"还原失败：{exc}\n")
    print(f'{release["revision"]} 已核对 ZIP 和 {release["files"]} 个静态文件')
    print(f'完整压缩包：{dest / release["archive"]}')
    print(f'仅发布此目录的内容：{dest / "www"}')


if __name__ == "__main__":
    main()
