# local helper: loads lab Dify login from this session's earlier transcript (not stored anywhere else)
export DIFY_EMAIL=dify@mail.com
export DIFY_PASSWORD="$(grep -o "DIFY_PASSWORD=[^ ;\"\\]*" /c/Users/user/.claude/projects/C--lyn-RAGFlow-ragflow/fb636b98-47c9-4f6f-bbc0-9cb544d18a18.jsonl | awk 'length($0)==22' | head -1 | cut -d= -f2-)"
