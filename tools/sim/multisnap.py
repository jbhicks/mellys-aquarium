import os, pty, sys, time, select, shutil
zipf, outdir, start, n, step = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
os.makedirs(outdir, exist_ok=True)
tmp = os.path.join(outdir, '_snap.png')
pid, fd = pty.fork()
if pid == 0:
    os.environ["PATH"] = "/workspace/node22/bin:" + os.environ["PATH"]
    os.execvp("npx", ["npx", "brs-node", zipf, "-a", "80", "-s", tmp])
t0 = time.time(); k = 0; nxt = start; last = None
log = open(os.path.join(outdir, 'log.txt'), 'wb')
while k < n and time.time() - t0 < start + n * step + 30:
    r,_,_ = select.select([fd],[],[],0.02)
    if r:
        try: log.write(os.read(fd, 65536))
        except OSError: break
    if time.time() - t0 >= nxt:
        os.write(fd, b"\x13"); nxt += step
    if os.path.exists(tmp):
        m = os.path.getmtime(tmp)
        if m != last:
            time.sleep(0.03); last = m
            shutil.copy(tmp, os.path.join(outdir, 'f%04d.png' % k)); k += 1
            stamp = time.time() - t0
            log.write(b'[snap %d at %.2f]\n' % (k, stamp))
os.kill(pid, 9)
print('frames', k)
