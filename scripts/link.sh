#!/usr/bin/env bash
# 极简幂等软链脚本：
# 1. 把本仓 skills/* 软链进公共技能池 ~/.agents/skills/（自动刷新旧路径软链，不删真实目录）
# 2. 把 ~/.agents/skills/* 补齐软链到本机已存在的客户端技能目录（~/.claude/skills、~/.codex/skills、~/.cursor/skills）
# 3. 传 --prompts 时，将各端全局提示词软链指向本仓 prompts/core.md（原文件自动备份）

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
POOL_DIR="${HOME}/.agents/skills"
CORE_PROMPT="${REPO_ROOT}/prompts/core.md"

DRY_RUN=0
SYNC_PROMPTS=0

for arg in "$@"; do
  case "$arg" in
    --dry-run|-n) DRY_RUN=1 ;;
    --prompts)    SYNC_PROMPTS=1 ;;
    -h|--help)
      sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'
      echo "用法: bash scripts/link.sh [--dry-run] [--prompts]"
      exit 0
      ;;
    *)
      echo "未知参数: $arg (支持 --dry-run, --prompts)" >&2
      exit 2
      ;;
  esac
done

linked=0
updated=0
ok_count=0
skipped=0

run_cmd() {
  if [[ "$DRY_RUN" -eq 1 ]]; then
    printf '[dry-run] %s\n' "$*"
  else
    "$@"
  fi
}

ensure_dir() {
  local dir="$1"
  if [[ ! -d "$dir" ]]; then
    run_cmd mkdir -p "$dir"
  fi
}

# 将本仓自研技能挂入 ~/.agents/skills/
sync_self_skills() {
  ensure_dir "$POOL_DIR"
  for src in "${REPO_ROOT}/skills"/*; do
    [[ -d "$src" && -f "$src/SKILL.md" ]] || continue
    local name dst cur
    name="$(basename "$src")"
    dst="${POOL_DIR}/${name}"

    if [[ -L "$dst" ]]; then
      cur="$(readlink "$dst")"
      if [[ "$cur" == "$src" ]]; then
        ok_count=$((ok_count + 1))
      else
        echo "update  ${dst} -> ${src} (原: ${cur})"
        run_cmd ln -sfn "$src" "$dst"
        updated=$((updated + 1))
      fi
    elif [[ -e "$dst" ]]; then
      echo "skip    ${dst}（已是真实目录，不覆盖）"
      skipped=$((skipped + 1))
    else
      echo "link    ${dst} -> ${src}"
      run_cmd ln -s "$src" "$dst"
      linked=$((linked + 1))
    fi
  done
}

# 将 ~/.agents/skills/* 补齐到已存在的客户端技能目录（仅补缺与修断链，不动已有项）
sync_pool_to_clients() {
  local client_dirs=(
    "${HOME}/.claude/skills"
    "${HOME}/.codex/skills"
    "${HOME}/.cursor/skills"
  )
  for cdir in "${client_dirs[@]}"; do
    [[ -d "$cdir" ]] || continue
    for pool_item in "${POOL_DIR}"/*; do
      [[ -e "$pool_item" ]] || continue
      local name dst
      name="$(basename "$pool_item")"
      [[ "$name" == .* ]] && continue
      dst="${cdir}/${name}"

      if [[ -L "$dst" ]]; then
        local cur
        cur="$(readlink "$dst")"
        if [[ ! -e "$dst" || "$cur" == *"/.local/share/bmdy6-skills/"* || "$cur" == *"/bmdy6/skill-"* ]]; then
          echo "repair  ${dst} -> ${pool_item} (原: ${cur})"
          run_cmd ln -sfn "$pool_item" "$dst"
          updated=$((updated + 1))
        else
          ok_count=$((ok_count + 1))
        fi
      elif [[ -e "$dst" ]]; then
        ok_count=$((ok_count + 1))
      else
        echo "link    ${dst} -> ${pool_item}"
        run_cmd ln -s "$pool_item" "$dst"
        linked=$((linked + 1))
      fi
    done
  done
}

# 可选：切换各客户端全局提示词软链到 prompts/core.md
sync_global_prompts() {
  local ts targets target cur bak
  ts="$(date +%Y%m%d-%H%M%S)"
  targets=(
    "${HOME}/.claude/CLAUDE.md"
    "${HOME}/.codex/AGENTS.md"
    "${HOME}/.gemini/GEMINI.md"
  )
  for target in "${targets[@]}"; do
    local parent
    parent="$(dirname "$target")"
    [[ -d "$parent" ]] || continue

    if [[ -L "$target" ]]; then
      cur="$(readlink "$target")"
      if [[ "$cur" == "$CORE_PROMPT" ]]; then
        echo "ok      ${target} -> ${CORE_PROMPT}"
        ok_count=$((ok_count + 1))
      else
        echo "prompt  ${target} -> ${CORE_PROMPT} (原软链: ${cur})"
        run_cmd ln -sfn "$CORE_PROMPT" "$target"
        updated=$((updated + 1))
      fi
    elif [[ -e "$target" ]]; then
      bak="${target}.bak.${ts}"
      echo "prompt  备份 ${target} -> ${bak}，并软链 -> ${CORE_PROMPT}"
      run_cmd mv "$target" "$bak"
      run_cmd ln -s "$CORE_PROMPT" "$target"
      updated=$((updated + 1))
    else
      echo "prompt  ${target} -> ${CORE_PROMPT}"
      run_cmd ln -s "$CORE_PROMPT" "$target"
      linked=$((linked + 1))
    fi
  done
}

sync_self_skills
sync_pool_to_clients
if [[ "$SYNC_PROMPTS" -eq 1 ]]; then
  sync_global_prompts
fi

echo "---"
echo "完成 (dry-run=${DRY_RUN}): 新增 ${linked}，更新 ${updated}，已对齐 ${ok_count}，跳过 ${skipped}"
