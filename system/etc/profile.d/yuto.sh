# shellcheck shell=sh
# claude sa spúšťa cez obal, aby ho Pauza vedela celý zastaviť
case ":$PATH:" in *:/usr/libexec/yuto/bin:*) ;; *) PATH="/usr/libexec/yuto/bin:$PATH" ;; esac
# krátky fialový riadok s priečinkom; cez ssh ostane aj meno počítača
if [ -n "${BASH_VERSION:-}" ] && [ -z "${SSH_CONNECTION:-}" ] && [ "$(id -u)" != 0 ]; then PROMPT_USERHOST=''; PROMPT_COLOR=35; PROMPT_HIGHLIGHT=1; fi
