task_dir="/rtl-self-improve-d1-pseudocode"


harbor run -p "$task_dir" -a oracle -n 1

harbor run -p "$task_dir" \
  -a codex \
  -m openai/gpt-6.1-sol \
  -n 1 \
  --allow-agent-host api.openai.com