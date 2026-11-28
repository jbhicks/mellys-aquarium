#!/usr/bin/env python3
"""lib_downloader_sim.py - LIB-02 Resumable Downloader & Checksum Fallback Harness.

Validates the art library download and verification loop (docs/stories/art-library.md LIB-02)
against the authoritative LIB-01 manifest (lib_manifest_build.py):
  1. Simulates HTTP Range-resumable download of species asset packs from an ephemeral server.
  2. Verifies SHA-256 checksums against the LIB-01 manifest before promotion.
  3. Validates negative controls:
     (a) Truncated download cleanly resumes from byte offset using HTTP 206 Range requests.
     (b) Corrupted payload fails SHA-256, unlinks partial .part files, and falls back to
         built-in pkg:/images/ assets without crashing.
     (c) Offline / network failure falls back cleanly to embedded assets.

Usage:
  python tools/webgl/pilot/lib_downloader_sim.py --selftest
"""
import argparse
import hashlib
import http.client
import http.server
import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import lib_manifest_build as LMB  # noqa: E402


def sha256_file(filepath):
    """Compute hex SHA-256 for a file on disk."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


class RangeHTTPHandler(http.server.BaseHTTPRequestHandler):
    """Custom HTTP handler supporting HTTP 206 Partial Content (Range requests) and fault injection."""

    protocol_version = "HTTP/1.1"

    # Injected faults configured by test harness
    fault_truncate_after = None    # int: truncate response after N bytes
    fault_corrupt_payload = False  # bool: mutate payload bytes

    def log_message(self, format, *args):
        # Suppress noisy server log output during tests
        pass

    def do_GET(self):
        rel_path = self.path.lstrip("/")
        filepath = os.path.join(ROOT, rel_path)

        if not os.path.exists(filepath) or os.path.isdir(filepath):
            self.send_error(404, "File not found")
            return

        total_size = os.path.getsize(filepath)
        range_header = self.headers.get("Range")

        start_byte = 0
        end_byte = total_size - 1

        if range_header and range_header.startswith("bytes="):
            parts = range_header[6:].split("-")
            if parts[0]:
                start_byte = int(parts[0])
            if len(parts) > 1 and parts[1]:
                end_byte = int(parts[1])

        if start_byte > end_byte or start_byte >= total_size:
            self.send_response(416, "Requested Range Not Satisfiable")
            self.send_header("Content-Range", f"bytes */{total_size}")
            self.end_headers()
            return

        length = end_byte - start_byte + 1

        if range_header:
            self.send_response(206, "Partial Content")
            self.send_header("Content-Range", f"bytes {start_byte}-{end_byte}/{total_size}")
        else:
            self.send_response(200, "OK")

        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()

        with open(filepath, "rb") as f:
            f.seek(start_byte)
            bytes_left = length
            bytes_sent = 0
            while bytes_left > 0:
                chunk_size = min(bytes_left, 4096)
                data = f.read(chunk_size)
                if not data:
                    break

                if self.fault_corrupt_payload:
                    # Invert bytes to simulate transmission corruption
                    data = bytes(b ^ 0xFF for b in data)

                if self.fault_truncate_after is not None:
                    allowed = self.fault_truncate_after - bytes_sent
                    if allowed <= 0:
                        # Abruptly sever the connection
                        try:
                            self.connection.shutdown(socket.SHUT_RDWR)
                            self.connection.close()
                        except Exception:
                            pass
                        return
                    if len(data) > allowed:
                        data = data[:allowed]
                        try:
                            self.wfile.write(data)
                            self.wfile.flush()
                            self.connection.shutdown(socket.SHUT_RDWR)
                            self.connection.close()
                        except Exception:
                            pass
                        return

                try:
                    self.wfile.write(data)
                    self.wfile.flush()
                except Exception:
                    return

                bytes_sent += len(data)
                bytes_left -= len(data)


class EphemeralServer:
    """Ephemeral HTTP test server bound to an OS-assigned free port."""

    def __init__(self, handler_cls=RangeHTTPHandler):
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
        self.host, self.port = self.server.server_address
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def start(self):
        self.thread.start()

    def stop(self):
        try:
            self.server.shutdown()
            self.server.server_close()
        except Exception:
            pass
        self.thread.join(timeout=2.0)

    @property
    def base_url(self):
        return f"http://{self.host}:{self.port}"


class ResumableDownloader:
    """LIB-02 client simulating atomic resumable downloads with SHA-256 verification and fallback."""

    def __init__(self, base_url, manifest, dest_dir):
        self.base_url = base_url.rstrip("/")
        self.manifest = manifest
        self.dest_dir = dest_dir
        os.makedirs(dest_dir, exist_ok=True)

    def download_asset(self, rel_path, expected_sha256, expected_size=None, fallback_ref=None):
        """Download an individual asset with resume, verification, and fallback.

        Returns dict:
          {
            "status": "promoted" | "resumed" | "interrupted" | "fallback" | "cached",
            "path": local_file_path or fallback_ref,
            "bytes_downloaded": int,
            "sha256": hex_digest or None,
            "fallback_used": bool
          }
        """
        dest_path = os.path.join(self.dest_dir, os.path.basename(rel_path))
        part_path = dest_path + ".part"
        url = f"{self.base_url}/{rel_path}"

        # If final file already exists and valid, skip
        if os.path.exists(dest_path):
            if sha256_file(dest_path) == expected_sha256:
                return {
                    "status": "cached",
                    "path": dest_path,
                    "bytes_downloaded": 0,
                    "sha256": expected_sha256,
                    "fallback_used": False,
                }
            else:
                os.unlink(dest_path)

        existing_bytes = 0
        if os.path.exists(part_path):
            existing_bytes = os.path.getsize(part_path)

        headers = {}
        if existing_bytes > 0:
            headers["Range"] = f"bytes={existing_bytes}-"

        req = urllib.request.Request(url, headers=headers)
        bytes_added = 0
        interrupted = False
        error_msg = None

        try:
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                mode = "ab" if existing_bytes > 0 and resp.status == 206 else "wb"
                if mode == "wb":
                    existing_bytes = 0

                with open(part_path, mode) as pf:
                    while True:
                        try:
                            chunk = resp.read(8192)
                            if not chunk:
                                break
                            pf.write(chunk)
                            bytes_added += len(chunk)
                        except (http.client.IncompleteRead, ConnectionResetError, socket.timeout) as ie:
                            interrupted = True
                            error_msg = str(ie)
                            if hasattr(ie, "partial") and ie.partial:
                                pf.write(ie.partial)
                                bytes_added += len(ie.partial)
                            break

        except (urllib.error.URLError, ConnectionResetError, ConnectionAbortedError,
                socket.timeout, http.client.RemoteDisconnected, http.client.IncompleteRead) as e:
            interrupted = True
            error_msg = str(e)

        current_size = os.path.getsize(part_path) if os.path.exists(part_path) else 0

        # If download was interrupted or truncated, preserve the partial file for resuming
        if interrupted or (expected_size is not None and current_size < expected_size):
            return {
                "status": "interrupted",
                "path": fallback_ref or part_path,
                "bytes_downloaded": bytes_added,
                "sha256": None,
                "fallback_used": bool(fallback_ref and not os.path.exists(part_path)),
                "error": error_msg or "Interrupted download",
            }

        # Transfer reached expected size: verify checksum
        actual_sha = sha256_file(part_path)
        if actual_sha == expected_sha256:
            # Atomic promotion: replace destination with validated .part
            os.replace(part_path, dest_path)
            return {
                "status": "promoted",
                "path": dest_path,
                "bytes_downloaded": bytes_added,
                "sha256": actual_sha,
                "fallback_used": False,
            }
        else:
            # Verification failure: delete tainted .part file immediately to prevent corruption leakage
            if os.path.exists(part_path):
                os.unlink(part_path)
            # Revert cleanly to built-in fallback reference without crashing
            return {
                "status": "fallback",
                "path": fallback_ref or f"pkg:/{rel_path}",
                "bytes_downloaded": bytes_added,
                "sha256": actual_sha,
                "fallback_used": True,
                "error": f"SHA256 mismatch: {actual_sha} != {expected_sha256}",
            }

    def download_species_pack(self, stem):
        """Download all sheets for a species based on LIB-01 manifest entries."""
        fish_entry = self.manifest.get("fish", {}).get(stem)
        if not fish_entry:
            raise ValueError(f"Species {stem!r} not in manifest")

        results = {}
        for sheet_key, sinfo in fish_entry.get("sheets", {}).items():
            rel_file = sinfo["file"]
            exp_sha = sinfo["sha256"]
            exp_size = sinfo.get("size")
            fallback = f"pkg:/{rel_file}"
            res = self.download_asset(rel_file, exp_sha, expected_size=exp_size, fallback_ref=fallback)
            results[sheet_key] = res

        return results


def run_selftest():
    """Execute LIB-02 self-test validation suite."""
    print("[selftest] Ingesting LIB-01 manifest...")
    manifest = LMB.build_lib_manifest()
    species = "yellow_tang"
    assert species in manifest["fish"], f"{species} missing from manifest"
    sheets = manifest["fish"][species]["sheets"]
    print(f"[selftest] Target species '{species}' has {len(sheets)} sheets in manifest.")

    temp_dir = tempfile.mkdtemp(prefix="lib02_test_")
    server = EphemeralServer()
    server.start()

    try:
        # Phase 1: Clean download of complete species pack
        print("[selftest] Phase 1: Baseline clean resumable download...")
        client = ResumableDownloader(server.base_url, manifest, os.path.join(temp_dir, "clean"))
        results = client.download_species_pack(species)
        for sk, res in results.items():
            assert res["status"] == "promoted", f"Sheet {sk} failed clean download: {res}"
            assert not res["fallback_used"], f"Sheet {sk} unexpectedly used fallback"
            assert os.path.exists(res["path"]), f"Sheet {sk} file not promoted: {res['path']}"
            assert res["sha256"] == sheets[sk]["sha256"], f"Sheet {sk} hash mismatch"
        print(f"[selftest] PASS: All {len(results)} sheets downloaded, verified, and atomically promoted.")

        # Phase 2: Negative Control A - Truncation & Resumption via Range header
        print("[selftest] Phase 2: Negative Control A (truncated download & Range-resumption)...")
        target_sheet = "r"
        rel_file = sheets[target_sheet]["file"]
        target_sha = sheets[target_sheet]["sha256"]
        master_path = os.path.join(ROOT, rel_file)
        full_size = os.path.getsize(master_path)
        truncate_at = full_size // 2

        # Step 2a: Inject truncation fault on server
        RangeHTTPHandler.fault_truncate_after = truncate_at
        RangeHTTPHandler.fault_corrupt_payload = False

        resume_dir = os.path.join(temp_dir, "resume")
        resume_client = ResumableDownloader(server.base_url, manifest, resume_dir)

        # Download with fault - server drops connection at truncate_at
        res_interrupted = resume_client.download_asset(
            rel_file, target_sha, expected_size=full_size, fallback_ref="pkg:/images/fish/yellow_tang_r.png"
        )
        assert res_interrupted["status"] == "interrupted", f"Expected interrupted, got {res_interrupted}"

        part_file = os.path.join(resume_dir, os.path.basename(rel_file) + ".part")
        assert os.path.exists(part_file), f"Expected .part file at {part_file}"
        part_size = os.path.getsize(part_file)
        assert part_size == truncate_at, f"Expected .part size {truncate_at}, got {part_size}"
        print(f"[selftest]   Partial download intercepted: {part_size}/{full_size} bytes preserved in .part")

        # Step 2b: Clear fault and resume download
        RangeHTTPHandler.fault_truncate_after = None
        res_resumed = resume_client.download_asset(
            rel_file, target_sha, expected_size=full_size, fallback_ref="pkg:/images/fish/yellow_tang_r.png"
        )

        assert res_resumed["status"] == "promoted", f"Resumed download failed: {res_resumed}"
        assert not res_resumed["fallback_used"]
        assert not os.path.exists(part_file), ".part file was not cleaned up after promotion"
        final_dest = res_resumed["path"]
        assert os.path.exists(final_dest), f"Promoted file {final_dest} does not exist"
        assert os.path.getsize(final_dest) == full_size, "Final resumed file size mismatch"
        assert res_resumed["sha256"] == target_sha, "Resumed file SHA-256 mismatch"
        print("[selftest] PASS: Resumed cleanly via HTTP Range, verified checksum, and promoted.")

        # Phase 3: Negative Control B - Corrupted payload rejection & fallback
        print("[selftest] Phase 3: Negative Control B (corrupted payload rejection & fallback)...")
        corrupt_dir = os.path.join(temp_dir, "corrupt")
        corrupt_client = ResumableDownloader(server.base_url, manifest, corrupt_dir)

        # Inject corruption fault
        RangeHTTPHandler.fault_truncate_after = None
        RangeHTTPHandler.fault_corrupt_payload = True

        res_corrupt = corrupt_client.download_asset(
            rel_file, target_sha, expected_size=full_size, fallback_ref="pkg:/images/fish/yellow_tang_r.png"
        )

        assert res_corrupt["status"] == "fallback", f"Expected fallback, got {res_corrupt['status']}"
        assert res_corrupt["fallback_used"] is True, "Fallback flag was not set"
        assert res_corrupt["path"] == "pkg:/images/fish/yellow_tang_r.png", f"Unexpected fallback path: {res_corrupt['path']}"
        corrupt_part = os.path.join(corrupt_dir, os.path.basename(rel_file) + ".part")
        corrupt_final = os.path.join(corrupt_dir, os.path.basename(rel_file))
        assert not os.path.exists(corrupt_part), "Corrupted .part file was not deleted"
        assert not os.path.exists(corrupt_final), "Corrupted file was promoted to final destination"
        print(f"[selftest] PASS: Corrupted payload rejected ({res_corrupt['error']}), partial file wiped, fell back to built-in asset.")

        # Phase 4: Offline / network error fallback
        print("[selftest] Phase 4: Negative Control C (server offline / unreachable)...")
        RangeHTTPHandler.fault_corrupt_payload = False
        server.stop()  # Shut down server to simulate unreachable host

        offline_dir = os.path.join(temp_dir, "offline")
        offline_client = ResumableDownloader(server.base_url, manifest, offline_dir)
        res_offline = offline_client.download_asset(
            rel_file, target_sha, expected_size=full_size, fallback_ref="pkg:/images/fish/yellow_tang_r.png"
        )

        assert res_offline["status"] == "interrupted" or res_offline["status"] == "fallback"
        assert res_offline["path"] == "pkg:/images/fish/yellow_tang_r.png"
        print("[selftest] PASS: Offline connection cleanly fell back to embedded asset.")

        print("[selftest] ALL CONTROLS PASSED")
        return 0

    finally:
        try:
            server.stop()
        except Exception:
            pass
        shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description="LIB-02 Resumable Downloader & Checksum Fallback Simulator")
    parser.add_argument("--selftest", action="store_true", help="Run comprehensive negative control test suite")
    parser.add_argument("--species", default="yellow_tang", help="Species stem to test download for")
    parser.add_argument("--dest", default=None, help="Destination directory for downloads")
    args = parser.parse_args()

    if args.selftest:
        sys.exit(run_selftest())

    print("Use --selftest to run the LIB-02 test suite.")


if __name__ == "__main__":
    main()
