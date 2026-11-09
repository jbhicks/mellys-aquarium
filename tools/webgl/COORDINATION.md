# WebGL coordination

last_commit: 77beb69 (webgl: fish shadows doubled)
server: serve.py :8081 (PID 14748), shot_server.py :8082 (PID 19640)
branch: feat/webgl-live (to be created from main)
current_focus: light shafts drawn in backdrop shader, replacing additive-blend plane
blocked_by: shaft-line bug — do NOT add plane edges to the frame; bright horizontal line where additive plane met sand
next: commit main.js shaft fix, push feat/webgl-live, verify no seam on sand via window.grab() + shot_server
agent_on_duty: kilo (started 2026-11-09T03:45Z)
