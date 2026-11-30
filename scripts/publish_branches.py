#!/usr/bin/env python3
"""将构建好的各客户端规则目录同步并推送到对应的 GitHub 产物分支。

特性：
- 每个客户端使用独立分支（surge / quanx / egern / sing-box / mihomo），首次发布自动创建 orphan 分支。
- 仅当规则文件内容发生实质变更（或分支首次创建）时才生成新提交，避免无意义的空提交。
- 在推送前执行文件完整性检查。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional


DEFAULT_BRANCHES = ("surge", "quanx", "egern", "sing-box", "mihomo")


def run_git(args: List[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    """在指定目录运行 git 命令。"""
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} 执行失败 ({proc.returncode}):\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def hash_rule_tree(root: Path) -> Dict[str, str]:
    """计算目录下所有规则文件（domain/ 与 ip/，排除 .git 与 README.md）的 SHA256 映射。"""
    hashes: Dict[str, str] = {}
    for sub in ("domain", "ip"):
        sub_dir = root / sub
        if not sub_dir.is_dir():
            continue
        for file_path in sorted(sub_dir.rglob("*")):
            if not file_path.is_file():
                continue
            rel = file_path.relative_to(root).as_posix()
            hashes[rel] = hashlib.sha256(file_path.read_bytes()).hexdigest()
    return hashes


def copy_dist_to_worktree(src_dir: Path, work_dir: Path) -> None:
    """清空工作区（保留 .git）并拷贝构建产物。"""
    for item in list(work_dir.iterdir()):
        if item.name == ".git":
            continue
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()

    for item in src_dir.iterdir():
        target = work_dir / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)


def publish_branch(
    branch: str,
    dist_branch_dir: Path,
    remote_url: str,
    upstream_sha: str,
    author_name: str,
    author_email: str,
    dry_run: bool,
) -> bool:
    """同步单个产物分支，返回是否产生了新的推送提交。"""
    if not dist_branch_dir.is_dir():
        raise FileNotFoundError(f"产物目录不存在: {dist_branch_dir}")

    new_hashes = hash_rule_tree(dist_branch_dir)
    if not new_hashes:
        raise ValueError(f"分支 {branch} 的产物目录中没有任何规则文件: {dist_branch_dir}")

    with tempfile.TemporaryDirectory(prefix=f"publish-{branch}-") as tmp:
        work_dir = Path(tmp)
        run_git(["init"], cwd=work_dir)
        run_git(["config", "user.name", author_name], cwd=work_dir)
        run_git(["config", "user.email", author_email], cwd=work_dir)
        run_git(["remote", "add", "origin", remote_url], cwd=work_dir)

        ls_remote = run_git(["ls-remote", "--heads", "origin", branch], cwd=work_dir)
        branch_exists = bool(ls_remote.stdout.strip())

        old_hashes: Dict[str, str] = {}
        if branch_exists:
            run_git(["fetch", "--depth", "1", "origin", branch], cwd=work_dir)
            run_git(["checkout", "-B", branch, "FETCH_HEAD"], cwd=work_dir)
            old_hashes = hash_rule_tree(work_dir)
        else:
            run_git(["checkout", "--orphan", branch], cwd=work_dir)

        if branch_exists and old_hashes == new_hashes:
            print(f"[{branch}] 规则文件内容无变化，跳过推送。")
            return False

        copy_dist_to_worktree(dist_branch_dir, work_dir)
        run_git(["add", "--all"], cwd=work_dir)

        status = run_git(["status", "--porcelain"], cwd=work_dir).stdout.strip()
        if not status:
            print(f"[{branch}] 工作区无变更，跳过推送。")
            return False

        short_sha = upstream_sha[:12] if upstream_sha else "manual"
        commit_msg = f"chore({branch}): sync rules from v2fly/domain-list-community@{short_sha}"
        run_git(["commit", "-m", commit_msg], cwd=work_dir)

        if dry_run:
            print(f"[{branch}] dry-run 模式，已生成提交但未推送: {commit_msg}")
            return True

        run_git(["push", "origin", f"HEAD:refs/heads/{branch}"], cwd=work_dir)
        print(f"[{branch}] 已成功推送更新: {commit_msg}")
        return True


def resolve_remote_url(explicit_url: Optional[str]) -> str:
    """构造带认证信息（若提供了 GITHUB_TOKEN）的远端推送地址。"""
    if explicit_url:
        return explicit_url
    repo = os.environ.get("GITHUB_REPOSITORY")
    token = os.environ.get("GITHUB_TOKEN")
    if repo and token:
        return f"https://x-access-token:{token}@github.com/{repo}.git"
    if repo:
        return f"https://github.com/{repo}.git"
    raise ValueError("必须通过 --remote-url 或环境变量 GITHUB_REPOSITORY 指定目标仓库。")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="推送各客户端产物到对应分支")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(".output"),
        help="build_rules.py 的输出目录",
    )
    parser.add_argument(
        "--branches",
        type=str,
        default=",".join(DEFAULT_BRANCHES),
        help="逗号分隔的目标分支列表",
    )
    parser.add_argument(
        "--remote-url",
        type=str,
        default=None,
        help="显式指定 Git 远端地址",
    )
    parser.add_argument(
        "--author-name",
        type=str,
        default=os.environ.get("GIT_AUTHOR_NAME", "github-actions[bot]"),
        help="提交者名称",
    )
    parser.add_argument(
        "--author-email",
        type=str,
        default=os.environ.get(
            "GIT_AUTHOR_EMAIL", "41898282+github-actions[bot]@users.noreply.github.com"
        ),
        help="提交者邮箱",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅验证提交流程，不实际执行 git push",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    manifest_path = args.output / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    upstream_sha = manifest.get("upstream_sha", "")
    remote_url = resolve_remote_url(args.remote_url)

    branches = [b.strip() for b in args.branches.split(",") if b.strip()]
    updated: List[str] = []
    for branch in branches:
        changed = publish_branch(
            branch=branch,
            dist_branch_dir=args.output / "dist" / branch,
            remote_url=remote_url,
            upstream_sha=upstream_sha,
            author_name=args.author_name,
            author_email=args.author_email,
            dry_run=args.dry_run,
        )
        if changed:
            updated.append(branch)

    print(f"发布完成，本次更新分支: {updated if updated else '无变更'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
