# Source after the existing claude function in an interactive zsh.
[[ -o interactive ]] || return 0
if (( ! ${+functions[_original_claude_entry]} )); then
  if (( ${+functions[claude]} )); then
    functions[_original_claude_entry]=$functions[claude]
  else
    _original_claude_entry() { command claude "$@" }
  fi
fi
function claude {
  local choice
  if [[ "$1" == --neon ]]; then
    shift
    "$HOME/.local/bin/claude-neon" "$@"
    return $?
  fi
  if (( $# == 0 )) && [[ -t 0 && -t 1 ]]; then
    print -u2 '1  Claude（原配置，默认）'
    print -u2 '2  Gemini Neon（Google API，发送对话和工具结果给 Google）'
    read -r 'choice?选择 [1/2，q 退出]：' || return 130
    case "$choice" in
      1|'') ;;
      2) "$HOME/.local/bin/claude-neon"; return $? ;;
      q|Q) return 0 ;;
      *) print -u2 '未选择，已取消'; return 2 ;;
    esac
  fi
  _original_claude_entry "$@"
}
