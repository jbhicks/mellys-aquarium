import os, pty, sys, time, select
zipf, out, secs = sys.argv[1], sys.argv[2], float(sys.argv[3])
pid, fd = pty.fork()
if pid == 0:
    os.environ["PATH"] = "/workspace/node22/bin:" + os.environ["PATH"]
    os.execvp("npx", ["npx", "brs-node", zipf, "-a", "80", "-s", out])
t0 = time.time(); sent = False
while time.time() - t0 < secs + 6:
    r,_,_ = select.select([fd],[],[],0.2)
    if r:
        try: os.read(fd, 65536)
        except OSError: break
    if not sent and time.time() - t0 > secs:
        os.write(fd, b"\x13"); sent = True
os.kill(pid, 9)
